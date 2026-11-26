# -*- coding: utf-8 -*-
"""把仓库里的 v1 材料替换为 v2（只保留变更后的版本）。

- 01/02/04/08：追加 v2 增量章节后另存为 *_V2.md，删除旧文件
- 03/05/06/07：删除旧文件（_V2 已存在）
- 06_变更影响分析模板.md：删除（正式分析已出）
- AI_DEV_LOG.md：合并 v1 + v2 记录，删除 AI_DEV_LOG_V2.md
- README.md：重写为 v2 索引，删除 README_V2.md
- 报告 / PPT：删除 v1，保留 _V2
- 测试：删除 v1 的 test-report.xml / test-summary.json，保留 test-report-v2.xml
- 全仓库交叉引用改为 *_V2 文件名
"""
from __future__ import annotations

import re
from pathlib import Path

BASE = Path(r"C:\Users\alice\Desktop\web实验\CampusEvent")
DOCS = BASE / "docs"

# ---------------------------------------------------------------- 追加章节
SRS_V2 = """
## 9. v2 增量需求（CR-01 / CR-02）

教师于 2026-11-26 发布两个变更单，本节只记录**新增**的需求项；第 1—8 节的 v1 需求继续有效，除非下文明确说明。

### 9.1 CR-01 年级限定报名

| 编号 | 需求 | 验收标准 |
| --- | --- | --- |
| P2-CR01-1 | `Activity.policy_type` 新增取值 `GRADE_LIMITED`（年级限定直接报名） | 管理员可创建该类活动，列表/详情显示「年级限定（大二/大三）」 |
| P2-CR01-2 | `Student` 新增 `grade`，取值 1—4 | 数据库有 CHECK 约束；登录页显示年级 |
| P2-CR01-3 | 仅 `grade ∈ {2,3}` 的学生可报名该类活动 | 大二/大三成功；大一/大四被拒绝且提示包含当前年级 |
| P2-CR01-4 | 该类活动仍遵守名额上限、活动开始时间、禁止重复有效报名 | CR1 补充用例覆盖三条公共约束 |
| P2-CR01-5 | 原有 `DIRECT` / `APPROVAL` 行为不得改变 | 全量回归通过 |

### 9.2 CR-02 邮件通知

| 编号 | 需求 | 验收标准 |
| --- | --- | --- |
| P2-CR02-1 | 报名通过、审核通过、审核拒绝三类事件，在站内信之外同步发送模拟邮件 | 三类事件均产生 `email_log` 记录 |
| P2-CR02-2 | 邮件记录包含收件人、主题、正文、状态、时间 | `/admin/emails` 页面可查 |
| P2-CR02-3 | 邮件发送失败必须记录错误，但不得回滚已提交的报名 | 失败后报名状态仍正确，记录为 `FAILED` 并含原因 |
| P2-CR02-4 | 同一业务事件不得重复发送 | 重复发布同一事件只产生一条记录 |
| P2-CR02-5 | 邮件逻辑不得写进 `RegistrationService` | 以观察者通道实现，Service 零改动 |

### 9.3 数据约束增量

| 项 | 约束 |
| --- | --- |
| `student.grade` | `INTEGER NOT NULL DEFAULT 1 CHECK (grade BETWEEN 1 AND 4)` |
| `student.email` | `TEXT NOT NULL DEFAULT ''`，用于邮件收件人 |
| `activity.policy_type` | `CHECK (policy_type IN ('DIRECT','APPROVAL','GRADE_LIMITED'))` |
| `email_log` | 新增表；`status ∈ ('SENT','FAILED')`；`event_key` 唯一索引 |

### 9.4 交付物索引（v2 更新后）

| 交付物 | 位置 |
| --- | --- |
| 需求分析（含本增量） | `docs/01_需求分析_SRS_V2.md` |
| 用例说明（含新用例） | `docs/02_用例说明_V2.md` |
| 设计模式与 UML（含 v2 增量设计） | `docs/03_设计模式与UML说明_V2.md` |
| 设计评审表 | `docs/04_设计评审表_V2.md` |
| 测试与回归表 | `docs/05_测试用例与回归表_V2.md` |
| 变更影响分析 | `docs/06_变更影响分析_V2.md` |
| 项目总结（含可维护性对照） | `docs/07_项目总结_V2.md` |
| 验收记录 | `docs/08_验收记录_V2.md` |
| AI 协作记录（v1 + v2） | `AI_DEV_LOG.md` |
| 实验报告 / 演示 | `docs/实验二_实验报告_宋逸轩_V2.docx`、`docs/实验二_演示_宋逸轩_V2.pptx` |
"""

USECASE_V2 = """
## 5. v2 新增用例（CR-01 / CR-02）

### 5.1 UC-CR1　报名年级限定活动

| 项 | 内容 |
| --- | --- |
| 参与者 | 学生 |
| 前置条件 | 活动 `policy_type = GRADE_LIMITED`，未开始，名额未满，该生无有效报名 |
| 主流程 | 1. 学生打开活动详情，看到「年级限定（大二/大三）」<br>2. 点击「立即报名」<br>3. 系统校验名额 → 校验年级 ∈ {2,3} → 写入「已通过」<br>4. 发布 REGISTERED 事件（站内信 + 邮件） |
| 扩展流程 | 3a. 年级不符：提示「该活动仅限大二、大三学生报名，你当前是X学生」，不写库<br>3b. 名额已满：提示名额已满<br>3c. 活动已开始：提示已开始<br>3d. 已有有效报名：提示重复报名 |
| 后置条件 | 成功时该活动「已通过」+1、剩余名额 −1；失败时数据不变 |
| 验收用例 | CR1-01 ~ CR1-04、`test_cr1_grade_limited_still_obeys_*` |

### 5.2 UC-CR2　接收业务邮件通知

| 项 | 内容 |
| --- | --- |
| 参与者 | 学生（被动）、管理员（查看记录） |
| 触发事件 | 报名通过 / 审核通过 / 审核拒绝 |
| 主流程 | 1. 业务事务提交<br>2. `NotificationService.publish()` 依次投递站内信、审计、邮件<br>3. `EmailChannel` 生成 `event_key`，写 `email_log` 占位行<br>4. `MockEmailSender.send()` 成功 → 状态 `SENT` |
| 扩展流程 | 4a. 发送失败：状态改 `FAILED` 并记录原因，业务不回滚<br>4b. `event_key` 已存在：跳过，不重复发送<br>4c. 事件不属于三类：跳过发邮件 |
| 后置条件 | 报名状态不受影响；管理员可在 `/admin/emails` 查到记录 |
| 验收用例 | CR2-01 ~ CR2-04、`test_cr2_cancel_does_not_send_email` |

### 5.3 验收用例补表（C11—C13）

| 编号 | 用例 | 实现依据 | 证据 |
| --- | --- | --- | --- |
| C11 | 大一/大四报名年级限定活动被拒并给出原因 | `GradeLimitedDirectPolicy.check` | `v2_01_grade_rejected.png`；`test_cr1_03_04_*` |
| C12 | 大二/大三报名年级限定活动成功 | 同上 + 既有名额/时间校验 | `v2_02_grade_pass.png`；`test_cr1_01/02` |
| C13 | 报名后站内信与邮件同时留痕，失败可查 | `EmailChannel` + `email_log` | `v2_04_admin_emails.png`、`v2_05_mail_failed.png`；`test_cr2_01~03` |
"""

REVIEW_V2 = """
## 6. v2 增量设计评审（2026-11-26）

变更发布后对两个 CR 的设计做了自查评审，结论如下。

| 评审点 | 设计方案 | 评审意见 | 结论 |
| --- | --- | --- | --- |
| 年级规则放哪里 | 新增 `GradeLimitedDirectPolicy`，覆盖 `check()` | 复用直接报名的状态迁移；规则可单测；Service 仅 1 行改动 | 通过 |
| 策略如何拿到学生 | `check()` 增加可选 `student` 参数，由 Service 传入 | 保持策略无状态；旧调用兼容；缺点是签名会随规则增多而变宽 | 通过（记技术债） |
| 数据库 CHECK 如何放开 | 建新表→拷数据→换名，事务内完成，幂等 | 无数据丢失；迁移有专门用例；`PRAGMA foreign_keys` 期间关闭并恢复 | 通过 |
| 邮件放哪里 | 新增 `EmailChannel` 观察者 | 业务零改动；失败语义集中在通道内 | 通过 |
| 邮件失败如何处理 | 通道内捕获，写 `FAILED` + 原因，返回 False | 不回滚报名；有记录可查；但同步发送会阻塞请求 | 通过（记技术债） |
| 如何防止重复发送 | `event_key` 唯一索引 + `INSERT OR IGNORE` | 重放安全；与站内信的内容去重并存，语义需统一 | 通过（记技术债） |

评审人：宋逸轩（自评）　　日期：2026-11-26
"""

ACCEPT_V2 = """
## v2 变更验收（2026-11-26）

### 变更验收结果

| 用例 | 输入 | 期望 | 实际 | 结论 |
| --- | --- | --- | --- | --- |
| CR1-01 | 大二报名年级限定活动 | 通过 | 状态已通过、剩余名额 −1 | 通过 |
| CR1-02 | 大三报名年级限定活动 | 通过 | 状态已通过 | 通过 |
| CR1-03 | 大一报名年级限定活动 | 拒绝并显示原因 | 提示含「仅限大二、大三」「大一」 | 通过 |
| CR1-04 | 大四报名年级限定活动 | 拒绝并显示原因 | 提示含「大四」 | 通过 |
| CR1-05 | 重跑 C1—C10 | 全部通过 | 81 条中 v1 部分全通过 | 通过 |
| CR2-01 | 直接报名通过 | 站内信 + 邮件 | 两处均有记录 | 通过 |
| CR2-02 | 审核批准 / 拒绝 | 两渠道对应结果 | 主题区分通过/未通过 | 通过 |
| CR2-03 | 邮件发送失败 | 报名正确、错误有日志 | 仍已通过，见 `v2_05_mail_failed.png` | 通过 |
| CR2-04 | 重复提交同一动作 | 不重复通知 | 仅 1 条邮件 | 通过 |
| CR2-05 | 重跑 C1—C10 | 原有功能通过 | 通过 | 通过 |

### 变更后自动化测试

- 全量 81 条（v1 65 + v2 16），0 失败，报告 `docs/test-report-v2.xml`；
- 迁移用例 `test_v1_database_migrates_to_v2` 证明 v1 数据库可平滑升级；
- 唯一按需求更新的旧断言：`policy_labels()` 由 2 项变 3 项（见测试与回归表第 4 节）。

### 线上验收（http://47.106.192.221:8080）

| 步骤 | 结果 |
| --- | --- |
| 管理员创建「校运动会志愿者（仅限大二大三）」 | 创建成功，报名方式显示「年级限定（大二/大三）」 |
| 王五（大一）报名 | 提示「该活动仅限大二、大三学生报名，你当前是大一学生」 |
| 张三（大二）报名 | 报名成功，剩余名额 2 |
| 管理员打开「邮件记录」 | 张三 1 条 SENT 记录，含收件人、主题、正文、时间 |

### 验收结论

CR-01、CR-02 的 10 条变更验收用例全部通过，v1 功能未回归，可以交付。

验收人签名：　　　　　　　　　日期：　　　年　　月　　日
"""


def append_and_rename(old_name: str, new_name: str, extra: str) -> None:
    old = DOCS / old_name
    text = old.read_text(encoding="utf-8").rstrip("\n")
    (DOCS / new_name).write_text(text + "\n\n" + extra.strip("\n") + "\n", encoding="utf-8")
    old.unlink()
    print("replaced", old_name, "->", new_name)


def main() -> None:
    append_and_rename("01_需求分析_SRS.md", "01_需求分析_SRS_V2.md", SRS_V2)
    append_and_rename("02_用例说明.md", "02_用例说明_V2.md", USECASE_V2)
    append_and_rename("04_设计评审表.md", "04_设计评审表_V2.md", REVIEW_V2)
    append_and_rename("08_验收记录.md", "08_验收记录_V2.md", ACCEPT_V2)

    for name in ["03_设计模式与UML说明.md", "05_测试用例与回归表.md",
                 "06_变更影响分析模板.md", "07_项目总结.md",
                 "实验二_实验报告_宋逸轩.docx", "实验二_演示_宋逸轩.pptx",
                 "test-report.xml", "test-summary.json"]:
        p = DOCS / name
        if p.exists():
            p.unlink()
            print("removed", name)

    # AI 日志合并
    log_v1 = (BASE / "AI_DEV_LOG.md").read_text(encoding="utf-8").rstrip("\n")
    log_v2 = (DOCS / "AI_DEV_LOG_V2.md").read_text(encoding="utf-8")
    merged = log_v1 + "\n\n---\n\n# 第二部分：v2 变更协作记录（CR-01 / CR-02）\n\n" + log_v2.split("\n", 1)[1]
    (BASE / "AI_DEV_LOG.md").write_text(merged, encoding="utf-8")
    (DOCS / "AI_DEV_LOG_V2.md").unlink()
    print("merged AI log")

    # 交叉引用：旧文件名 -> V2 文件名
    mapping = {
        "docs/01_需求分析_SRS.md": "docs/01_需求分析_SRS_V2.md",
        "docs/02_用例说明.md": "docs/02_用例说明_V2.md",
        "docs/03_设计模式与UML说明.md": "docs/03_设计模式与UML说明_V2.md",
        "docs/04_设计评审表.md": "docs/04_设计评审表_V2.md",
        "docs/05_测试用例与回归表.md": "docs/05_测试用例与回归表_V2.md",
        "docs/06_变更影响分析模板.md": "docs/06_变更影响分析_V2.md",
        "docs/07_项目总结.md": "docs/07_项目总结_V2.md",
        "docs/08_验收记录.md": "docs/08_验收记录_V2.md",
        "docs/AI_DEV_LOG_V2.md": "AI_DEV_LOG.md",
        "docs/实验二_实验报告_宋逸轩.docx": "docs/实验二_实验报告_宋逸轩_V2.docx",
        "docs/实验二_演示_宋逸轩.pptx": "docs/实验二_演示_宋逸轩_V2.pptx",
        "docs/test-report.xml": "docs/test-report-v2.xml",
        "03_设计模式与UML说明.md": "03_设计模式与UML说明_V2.md",
        "05_测试用例与回归表.md": "05_测试用例与回归表_V2.md",
        "07_项目总结.md": "07_项目总结_V2.md",
        "01_需求分析_SRS.md": "01_需求分析_SRS_V2.md",
        "02_用例说明.md": "02_用例说明_V2.md",
        "08_验收记录.md": "08_验收记录_V2.md",
        "06_变更影响分析模板.md": "06_变更影响分析_V2.md",
    }
    files = list(BASE.glob("*.md")) + list(DOCS.glob("*.md"))
    for f in files:
        text = f.read_text(encoding="utf-8")
        new = text
        for old, rep in mapping.items():
            new = new.replace(old, rep)
        if new != text:
            f.write_text(new, encoding="utf-8")
            print("refs updated:", f.name)


if __name__ == "__main__":
    main()
