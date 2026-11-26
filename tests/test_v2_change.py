"""v2 变更验收测试：CR-01 年级限定 + CR-02 邮件通知。

对应《实验二教师专用材料》的两张变更测试表：
    CR1-01 ~ CR1-05、CR2-01 ~ CR2-05
"""
from __future__ import annotations

import sqlite3

import pytest

from app.domain import repository as repo
from app.domain.constants import SealError
from app.domain.entities import Activity, Message
from app.domain.notification import (
    AuditChannel,
    EmailChannel,
    InboxChannel,
    MockEmailSender,
    NotificationService,
)
from app.domain.registration_service import RegistrationService

from conftest import FUTURE, PAST

GRADE_ACTIVITY = "GRADE_LIMITED"


# ============================ CR-01：年级限定报名 ============================
def test_cr1_01_sophomore_can_register(svc, make_activity, conn):
    """CR1-01 大二学生报名年级限定活动 —— 通过。"""
    aid = make_activity(capacity=5, policy=GRADE_ACTIVITY)
    out = svc.register(aid, "2024001")            # 2024001 张三 grade=2
    assert out["status"] == "已通过"
    assert repo.count_approved(conn, aid) == 1


def test_cr1_02_junior_can_register(svc, make_activity):
    """CR1-02 大三学生报名年级限定活动 —— 通过。"""
    aid = make_activity(capacity=5, policy=GRADE_ACTIVITY)
    assert svc.register(aid, "2024002")["status"] == "已通过"   # 李四 grade=3


@pytest.mark.parametrize(
    "student_id, grade_name",
    [("2024003", "大一"), ("2024004", "大四")],
)
def test_cr1_03_04_other_grades_rejected(svc, make_activity, student_id, grade_name):
    """CR1-03 / CR1-04 大一、大四学生报名 —— 拒绝并显示原因。"""
    aid = make_activity(capacity=5, policy=GRADE_ACTIVITY)
    with pytest.raises(SealError) as exc:
        svc.register(aid, student_id)
    assert exc.value.code == "GRADE_NOT_ALLOWED"
    assert "仅限大二、大三" in exc.value.message
    assert grade_name in exc.value.message          # 提示里说明学生当前年级


def test_cr1_grade_limited_still_obeys_capacity(svc, make_activity):
    """年级限定活动同样遵守名额上限（公共约束不能被新策略绕开）。"""
    aid = make_activity(capacity=1, policy=GRADE_ACTIVITY)
    svc.register(aid, "2024001")
    with pytest.raises(SealError) as exc:
        svc.register(aid, "2024002")
    assert exc.value.code == "CAPACITY_FULL"


def test_cr1_grade_limited_still_obeys_start_time(svc, make_activity):
    """年级限定活动同样遵守"活动开始后不能报名"。"""
    aid = make_activity(capacity=5, policy=GRADE_ACTIVITY, start_at=PAST)
    with pytest.raises(SealError) as exc:
        svc.register(aid, "2024001")
    assert exc.value.code == "ACTIVITY_STARTED"


def test_cr1_grade_limited_still_rejects_duplicate(svc, make_activity):
    """年级限定活动同样禁止重复有效报名。"""
    aid = make_activity(capacity=5, policy=GRADE_ACTIVITY)
    svc.register(aid, "2024001")
    with pytest.raises(SealError) as exc:
        svc.register(aid, "2024001")
    assert exc.value.code == "DUPLICATE_ACTIVE"


def test_cr1_direct_and_approval_unchanged(svc, make_activity):
    """CR1-05 的一部分：原有直接报名 / 审核报名行为不得改变。"""
    direct = make_activity(capacity=5, policy="DIRECT")
    approval = make_activity(capacity=5, policy="APPROVAL")
    assert svc.register(direct, "2024003")["status"] == "已通过"   # 大一也能报普通活动
    assert svc.register(approval, "2024004")["status"] == "待审核"  # 大四也能申请审核型


def test_cr1_grade_limited_activity_visible_and_filterable(conn):
    """年级限定活动可以正常创建、出现在列表里。"""
    aid = repo.insert_activity(
        conn,
        Activity(None, "仅限大二大三的讲座", "讲座", FUTURE, "报告厅", 10, GRADE_ACTIVITY),
    )
    conn.commit()
    titles = [a["title"] for a in repo.list_activities(conn)]
    assert "仅限大二大三的讲座" in titles
    assert repo.get_activity(conn, aid)["policy_type"] == GRADE_ACTIVITY


# ============================ CR-02：邮件通知 ============================
def _email_rows(conn):
    return [dict(r) for r in repo.emails(conn)]


def test_cr2_01_direct_registration_writes_message_and_email(conn, make_activity, notifier):
    """CR2-01 直接报名通过：站内消息和模拟邮件都有记录。"""
    aid = make_activity(capacity=5, policy="DIRECT")
    svc = RegistrationService(conn, notifier)
    svc.register(aid, "2024001")

    msgs = [m["content"] for m in repo.messages_of(conn, "2024001")]
    assert any("报名成功" in m for m in msgs)

    emails = _email_rows(conn)
    assert len(emails) == 1
    assert emails[0]["recipient"] == "2024001@campus.edu.cn"
    assert emails[0]["status"] == "SENT"
    assert "报名成功" in emails[0]["subject"] or "报名成功" in emails[0]["body"]


def test_cr2_02_approve_and_reject_write_emails(conn, make_activity, notifier):
    """CR2-02 审核批准或拒绝：两种渠道都记录对应结果。"""
    aid = make_activity(capacity=5, policy="APPROVAL")
    svc = RegistrationService(conn, notifier)
    ok_id = svc.register(aid, "2024001")["registration_id"]
    no_id = svc.register(aid, "2024002")["registration_id"]

    svc.approve(ok_id)
    svc.reject(no_id, "材料不全")

    emails = _email_rows(conn)
    subjects = " | ".join(e["subject"] for e in emails)
    assert "审核通过" in subjects
    assert "审核未通过" in subjects
    assert all(e["status"] == "SENT" for e in emails)

    # 站内信也在
    assert any("审核通过" in m["content"] for m in repo.messages_of(conn, "2024001"))
    assert any("材料不全" in m["content"] for m in repo.messages_of(conn, "2024002"))


def test_cr2_03_mail_failure_keeps_registration(conn, make_activity):
    """CR2-03 模拟邮件发送失败：报名状态正确，错误有记录。"""
    fail_notifier = NotificationService(
        [InboxChannel(), AuditChannel(), EmailChannel(MockEmailSender(fail_all=True))]
    )
    aid = make_activity(capacity=5, policy="DIRECT")
    svc = RegistrationService(conn, fail_notifier)
    out = svc.register(aid, "2024001")

    assert out["status"] == "已通过"                       # 报名没有被回滚
    assert repo.count_approved(conn, aid) == 1

    emails = _email_rows(conn)
    assert len(emails) == 1
    assert emails[0]["status"] == "FAILED"
    assert "模拟邮件服务拒绝投递" in emails[0]["error"]
    # 站内信照常写入
    assert any("报名成功" in m["content"] for m in repo.messages_of(conn, "2024001"))


def test_cr2_04_duplicate_event_not_sent_twice(conn, make_activity, notifier):
    """CR2-04 重复提交同一业务动作：不重复生成相同通知。"""
    aid = make_activity(capacity=5, policy="DIRECT")
    svc = RegistrationService(conn, notifier)
    svc.register(aid, "2024001")

    # 人为把同一条消息再发布一次（模拟重试 / 重放）
    msg = Message(None, "2024001", aid, "「测试活动」报名成功，当前剩余名额 4",
                  repo.now(), False, "REGISTERED", 0)
    notifier.publish(conn, msg)
    conn.commit()

    emails = _email_rows(conn)
    assert len(emails) == 1                                # 邮件没有重复
    msgs = [m for m in repo.messages_of(conn, "2024001") if m["kind"] == "REGISTERED"]
    assert len(msgs) == 1                                  # 站内信也没有重复


def test_cr2_cancel_does_not_send_email(conn, make_activity, notifier):
    """邮件只覆盖三类事件：取消不发电邮（站内信仍然有）。"""
    aid = make_activity(capacity=5, policy="DIRECT")
    svc = RegistrationService(conn, notifier)
    rid = svc.register(aid, "2024001")["registration_id"]
    before = repo.count_emails(conn)
    svc.cancel(rid, "2024001")

    cancelled = [e for e in _email_rows(conn) if "取消" in e["subject"]]
    assert cancelled == []
    assert any("取消" in m["content"] for m in repo.messages_of(conn, "2024001"))


def test_cr2_email_log_records_full_fields(conn, make_activity, notifier):
    """CR-02 要求记录收件人、主题、内容、状态与时间。"""
    aid = make_activity(capacity=5, policy="DIRECT")
    RegistrationService(conn, notifier).register(aid, "2024002")

    row = _email_rows(conn)[0]
    assert row["recipient"]
    assert row["subject"].startswith("【校园活动】")
    assert row["body"]
    assert row["status"] in ("SENT", "FAILED")
    assert row["created_at"]


# ====================== v2 数据迁移（baseline-v1 → v2） ======================
def test_v1_database_migrates_to_v2():
    """用 baseline-v1 的旧表结构建库，再交给 connect()，验证平滑升级。"""
    import os
    import uuid
    tmpdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tmpdb")
    os.makedirs(tmpdir, exist_ok=True)
    path = os.path.join(tmpdir, f"v1_{uuid.uuid4().hex}.sqlite")
    if os.path.exists(path):
        os.remove(path)
    raw = sqlite3.connect(path, isolation_level=None)
    raw.executescript(
        """
        CREATE TABLE student (student_id TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE activity (
            activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, category TEXT NOT NULL, start_at TEXT NOT NULL,
            location TEXT NOT NULL, capacity INTEGER NOT NULL CHECK (capacity > 0),
            policy_type TEXT NOT NULL CHECK (policy_type IN ('DIRECT','APPROVAL')),
            deleted_at TEXT);
        CREATE TABLE registration (
            registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
            activity_id INTEGER NOT NULL REFERENCES activity(activity_id),
            student_id TEXT NOT NULL REFERENCES student(student_id),
            status TEXT NOT NULL CHECK (status IN ('待审核','已通过','已拒绝','已取消')),
            note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE message (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT NOT NULL,
            activity_id INTEGER, kind TEXT NOT NULL DEFAULT 'INFO', content TEXT NOT NULL,
            created_at TEXT NOT NULL, is_read INTEGER NOT NULL DEFAULT 0);
        INSERT INTO student VALUES ('2024001','张三');
        INSERT INTO activity(title, category, start_at, location, capacity, policy_type)
            VALUES ('旧活动','讲座','2099-01-01 10:00','报告厅',2,'DIRECT');
        INSERT INTO registration(activity_id, student_id, status, note, created_at, updated_at)
            VALUES (1,'2024001','已通过','','2026-11-19 10:00:00','2026-11-19 10:00:00');
        """
    )
    raw.close()

    conn = repo.connect(str(path))
    try:
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(student)")}
        assert {"grade", "email"} <= cols
        # 旧数据仍在
        assert repo.get_activity(conn, 1)["title"] == "旧活动"
        assert conn.execute("SELECT COUNT(*) AS n FROM registration").fetchone()["n"] == 1
        # 新策略可以写入（CHECK 已放开）
        conn.execute(
            "INSERT INTO activity(title, category, start_at, location, capacity, policy_type)"
            " VALUES ('新活动','讲座','2099-01-01 10:00','报告厅',5,'GRADE_LIMITED')"
        )
        # 重复执行迁移不会报错（幂等）
        repo.migrate_v2(conn)
        assert conn.execute("SELECT COUNT(*) AS n FROM activity").fetchone()["n"] == 2
    finally:
        conn.close()

