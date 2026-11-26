# CampusEvent 校园活动报名（v2）

> 《软件工程》实验二 · 变更版本 change-v2
> 学生：242806010116　宋逸轩　｜　指导教师：陈明禄

本文件是 **v2 变更说明**。v1 的完整 README（安装、运行、目录结构、部署）见 [`README.md`](README.md)，本文件只列 v2 相对 baseline-v1 的变化。

---

## 1. v2 改了什么

| 变更单 | 内容 | 用户可见效果 |
| --- | --- | --- |
| CR-01 | 新增「年级限定（大二/大三）」报名策略；`Student` 增加 `grade`（1—4） | 管理员可建「年级限定」活动；大一/大四点击报名会提示「该活动仅限大二、大三学生报名，你当前是大一学生」 |
| CR-02 | 新增模拟邮件通知（MockEmailSender + EmailChannel）；报名通过 / 审核通过 / 审核拒绝同时发邮件 | 管理员导航出现「邮件记录」，可看到收件人、主题、正文、状态（SENT / FAILED）、时间；邮件失败不影响报名 |

## 2. 快速开始

```bash
pip install -r requirements.txt

# 方式一：直接跑现有库（会自动迁移 v1 数据）
python app.py                      # http://127.0.0.1:5000

# 方式二：带演示数据跑（三个活动：年级限定 / 直接报名 / 需审核）
python tools/run_v2_demo.py --port 5055 --reset

# 演示「邮件发送失败」：邮件记 FAILED，报名仍成功
set CAMPUSEVENT_MAIL_FAIL=1        # PowerShell: $env:CAMPUSEVENT_MAIL_FAIL="1"
python tools/run_v2_demo.py --port 5056 --reset
```

演示账号：

| 账号 | 姓名 | 年级 | 能否报「年级限定」活动 |
| --- | --- | --- | --- |
| 2024001 | 张三 | 大二 | ✅ |
| 2024002 | 李四 | 大三 | ✅ |
| 2024003 | 王五 | 大一 | ❌（提示原因） |
| 2024004 | 赵六 | 大四 | ❌（提示原因） |
| admin | 管理员 | — | 管理活动 / 审批 / 查看邮件记录 |

## 3. v2 新增/修改文件

```
app/domain/constants.py             GRADE_LIMITED、GRADE_LABELS、grade_label()
app/domain/entities.py              Student.grade / Student.email
app/domain/policy.py                GradeLimitedDirectPolicy；check() 增加 student 参数
app/domain/notification.py          MockEmailSender、EmailChannel、EMAIL_EVENTS
app/domain/repository.py            email_log 表与 5 个函数；migrate_v2() 迁移
app/domain/registration_service.py  register() 传 student（1 行）
app/web/__init__.py                 /admin/emails、邮件失败注入开关
app/templates/admin_emails.html     新增：邮件记录页
tools/run_v2_demo.py                新增：v2 演示服务
tools/diagram_v2.py                 新增：v2 增量设计图
tests/test_v2_change.py             新增：16 条 v2 用例
docs/06_变更影响分析_V2.md           影响分析（正式版）
docs/05_测试用例与回归表_V2.md        变更测试 + 回归记录
docs/03_设计模式与UML说明_V2.md       设计增量说明
docs/07_项目总结_V2.md               可维护性对照
docs/AI_DEV_LOG_V2.md               AI 协作记录（v2）
docs/diagrams/class-diagram-v2-delta.png  v2 增量类图
docs/实验二_实验报告_宋逸轩_V2.docx    报告（含变更章节）
docs/实验二_演示_宋逸轩_V2.pptx        答辩演示（含 CR 页）
```

## 4. 数据迁移说明

v2 打开 v1 数据库时会自动执行 `migrate_v2()`，**不需要删库**：

1. `student` 表补 `grade`（默认 1）、`email`（默认空）两列；
2. `activity` 表的 `policy_type` CHECK 约束放开 `GRADE_LIMITED`：
   由于 SQLite 不支持修改 CHECK，采用「建 `activity_v2` → 拷数据 → 删旧表 → 重命名」，全程在事务内完成；
3. 新建 `email_log` 表与唯一索引。

迁移幂等，可重复执行；测试见 `tests/test_v2_change.py::test_v1_database_migrates_to_v2`。

## 5. 测试

```bash
python -m pytest -q --junitxml=docs/test-report-v2.xml
# 81 passed（65 条 v1 回归 + 16 条 v2 新增），0 失败
```

## 6. 已知限制

- 邮件为同步发送，接真实 SMTP 时会阻塞请求（当前 Mock 无网络，未优化）；
- 通知去重有两套实现（站内信按内容、邮件按 `event_key`），后续统一为事件 ID；
- 年级取值硬编码 1—4，五年制需迁移。

## 7. 分支与标签

| 分支 / 标签 | 说明 |
| --- | --- |
| `main` | v2 主线 |
| `baseline-v1`（tag） | 变更前基线（评分对照） |
| `change-v2`（tag） | 本次变更完成点 |

材料命名：凡 v2 新增或改动的文档，文件名统一加 `_V2` 后缀，与 v1 并存便于对比。
