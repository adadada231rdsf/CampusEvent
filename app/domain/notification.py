"""通知（Observer 模式）。

对照实验指导书 关键任务 C：
- NotificationService 是 Subject（发布者），RegistrationService 只调用 publish()，
  完全不知道通知落在站内信、邮件还是短信里；
- INotificationChannel 是 Observer 接口，站内消息、审计日志各是一个实现；
- 新增"发邮件"只需多注册一个 channel，报名业务代码不用改。

两个必须由学生回答的问题，我们的答案写在下面：
1. 通知失败影响报名吗？——不影响。报名状态已经在同一个事务里落库了，
   通知是"事后尽力而为"。失败时写一条 AUDIT 日志留痕（Fail-loud），
   学生仍可在"我的报名"里看到记录，不会"无声消失"。
2. 如何避免重复通知？——每个通道都用 content + 业务主键做幂等键：
   站内信通道查 (student_id, activity_id, content) 是否已有，有就不重复插；
   审计通道按 seq 去重。这样即使重试也不会给学生发两条一样的消息。
"""
from __future__ import annotations

import hashlib
import sqlite3
import threading
from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from . import repository as repo


class INotificationChannel(ABC):
    """通知通道接口（Observer）。"""

    name: str = ""

    @abstractmethod
    def deliver(self, conn: sqlite3.Connection, message) -> bool:
        """投递一条通知，成功返回 True。"""


class InboxChannel(INotificationChannel):
    """站内消息通道：写 message 表。"""

    name = "inbox"

    def deliver(self, conn: sqlite3.Connection, message) -> bool:
        dup = conn.execute(
            """SELECT 1 FROM message
                WHERE student_id = ? AND activity_id IS ? AND content = ? LIMIT 1""",
            (message.student_id, message.activity_id, message.content),
        ).fetchone()
        if dup:
            return False  # 幂等：同一条消息不重复写
        conn.execute(
            """INSERT INTO message(student_id, activity_id, kind, content, created_at, is_read)
               VALUES (?, ?, ?, ?, ?, 0)""",
            (message.student_id, message.activity_id, message.kind,
             message.content, message.created_at),
        )
        return True


class AuditChannel(INotificationChannel):
    """审计通道：把通知轨迹打到标准输出 / 审计表，用于"通知失败留痕"。"""

    name = "audit"

    def deliver(self, conn: sqlite3.Connection, message) -> bool:
        content = f"[{message.student_id}] {message.content}"
        dup = conn.execute(
            "SELECT 1 FROM message WHERE student_id = '__audit__' AND content = ? LIMIT 1",
            (content,),
        ).fetchone()
        if dup:
            return False  # 幂等：重试不重复记审计
        conn.execute(
            """INSERT INTO message(student_id, activity_id, kind, content, created_at, is_read)
               VALUES (?, ?, 'AUDIT', ?, ?, 1)""",
            ("__audit__", message.activity_id, content, message.created_at),
        )
        return True


# ======================= v2 / CR-02：模拟邮件通知 =======================

# 只有这三类业务事件需要额外发邮件（报名通过 / 审核通过 / 审核拒绝）
EMAIL_EVENTS = {
    "REGISTERED": ("报名成功通知", "你已成功报名活动「{title}」。"),
    "APPROVED": ("审核通过通知", "你报名的活动「{title}」已通过审核。"),
    "REJECTED": ("审核未通过通知", "你报名的活动「{title}」未通过审核：{reason}"),
}


class MockEmailSender:
    """模拟邮件发送器：不真正联网，只把"发送"这件事做成可观察、可注入故障的对象。

    - 正常情况：返回 True，由 EmailChannel 负责把记录写进 email_log 表；
    - 故障注入：构造时传 fail_to（收件人关键字）或 fail_all=True，
      调用 send() 时抛 MailSendError，用于验证"邮件失败不影响报名"。
    """

    def __init__(self, fail_all: bool = False, fail_to: Optional[str] = None):
        self.fail_all = fail_all
        self.fail_to = fail_to
        self.sent: List[dict] = []      # 内存里的"已发送"轨迹，方便测试断言

    def send(self, recipient: str, subject: str, body: str) -> bool:
        if self.fail_all or (self.fail_to and self.fail_to in recipient):
            raise MailSendError(f"模拟邮件服务拒绝投递：{recipient}")
        self.sent.append({"to": recipient, "subject": subject, "body": body})
        return True


class MailSendError(Exception):
    """模拟邮件服务异常。"""


class EmailChannel(INotificationChannel):
    """邮件通道（观察者之一）：把业务事件转成邮件并写入 email_log。

    要点：
    1. 只处理 EMAIL_EVENTS 中的三类事件，其余（如取消、审计）跳过；
    2. 幂等：以 (学生, 活动, 事件类型, 内容) 生成 event_key，唯一索引保证同一事件只发一次；
    3. 先写记录再发送，发送失败把该记录标为 FAILED 并写入原因——
       这样"报名成功但邮件没发出去"可以被查到，而且不会回滚已经提交的报名。
    """

    name = "email"

    def __init__(self, sender: Optional[MockEmailSender] = None):
        self.sender = sender or MockEmailSender()

    @staticmethod
    def _event_key(message) -> str:
        raw = f"{message.student_id}|{message.activity_id}|{message.kind}|{message.content}"
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()

    def deliver(self, conn: sqlite3.Connection, message) -> bool:
        if message.kind not in EMAIL_EVENTS:
            return False  # 不是需要发邮件的事件，安静跳过

        student = repo.get_student(conn, message.student_id)
        if student is None or not student["email"]:
            return False  # 没有邮箱的学生只走站内信

        subject, _ = EMAIL_EVENTS[message.kind]
        subject = f"【校园活动】{subject}"
        body = message.content

        email_id = repo.begin_email(
            conn,
            student_id=message.student_id,
            recipient=student["email"],
            subject=subject,
            body=body,
            event_key=self._event_key(message),
        )
        if email_id is None:
            return False  # 该业务事件已经发过（或正在发），不重复发送

        try:
            self.sender.send(student["email"], subject, body)
        except Exception as exc:  # 邮件失败：只记录，不向上抛，避免回滚报名
            repo.mark_email_failed(conn, email_id, f"{type(exc).__name__}: {exc}")
            return False
        return True


class NotificationService:
    """发布者。业务侧只调 publish()，不关心有几个通道、每个通道怎么实现。"""

    def __init__(self, channels: Optional[List[INotificationChannel]] = None):
        # v2（CR-02）：默认通道里加上邮件通道；站内信与审计保持原样
        self._channels = channels or [InboxChannel(), AuditChannel(), EmailChannel()]
        self._lock = threading.Lock()
        self.failures: List[Dict[str, str]] = []  # 只用于排障与测试断言

    def register(self, channel: INotificationChannel) -> None:
        with self._lock:
            self._channels.append(channel)

    def publish(self, conn: sqlite3.Connection, message) -> Dict[str, bool]:
        """逐个通道投递。任一通道异常都不向调用方抛出。"""
        result: Dict[str, bool] = {}
        for ch in self._channels:
            try:
                result[ch.name] = bool(ch.deliver(conn, message))
            except Exception as exc:  # 通知失败绝不能把报名一起回滚
                result[ch.name] = False
                detail = {"channel": ch.name, "error": f"{type(exc).__name__}: {exc}",
                          "content": message.content}
                with self._lock:
                    self.failures.append(detail)
                # 留痕：即使通道炸了，也要在审计表里留下"这条通知没发出去"
                try:
                    repo.insert_message(
                        conn, "__audit__", message.activity_id,
                        f"通知失败[{ch.name}] {detail['error']}｜原文：{message.content}",
                        kind="NOTIFY_FAILED",
                    )
                except Exception:
                    pass
        return result


def remind_approved(conn: sqlite3.Connection, service: NotificationService,
                    activity_id: int, title: str) -> None:
    """名额余量变化后，提醒该活动所有"已通过"的学生（未来可关掉，不影响业务）。"""
    rows = conn.execute(
        "SELECT student_id FROM registration WHERE activity_id = ? AND status = '已通过'",
        (activity_id,),
    ).fetchall()
    for r in rows:
        repo.insert_message(
            conn, r["student_id"], activity_id,
            f"「{title}」名额余量已更新", kind="INFO",
        )