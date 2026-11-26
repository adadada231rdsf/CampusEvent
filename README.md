# CampusEvent 校园活动报名系统（v2）

《软件工程》实验二 · 个人独立完成
学号：242806010116　姓名：宋逸轩　指导教师：陈明禄

> **当前版本：v2**（已完成教师发布的两个变更单 CR-01 年级限定报名、CR-02 邮件通知）
> 变更前的基线保留为 tag `baseline-v1`，变更完成点为 tag `change-v2`。

一个用 Flask + SQLite 实现的活动报名系统。核心不是页面，而是把**报名规则**与**通知机制**从业务代码里解耦：
报名方式用**策略模式**（Strategy），通知用**观察者模式**（Observer），两者都有可替换的实现和对应的单元测试。
v2 的两个变更正是通过这两个扩展点完成的——新增一种报名规则只是加一个策略类，新增一种通知渠道只是加一个观察者。

- 访问地址：http://47.106.192.221:8080　（云服务器部署，见第 6 节；80 端口仍为实验一 StudyTask）
- 源码仓库：https://github.com/adadada231rdsf/CampusEvent

---

## 1. 功能一览

| 需求编号 | 功能 | 实现位置 |
| --- | --- | --- |
| P2-F01 | 活动管理（管理员增 / 改 / 删） | `app/domain/activity_service.py` + `/admin/activity/*` |
| P2-F02 | 活动查看（列表 + 详情，按名称筛选） | `/`、`/activity/<id>` |
| P2-F03 | 报名 / 取消（同一活动禁止重复有效报名） | `RegistrationService.register / cancel` |
| P2-F04 | 报名策略（直接报名 / 需审核） | `app/domain/policy.py` |
| P2-F05 | 审批（批准 / 拒绝，批准时复查名额） | `RegistrationService.approve / reject` |
| P2-F06 | 状态管理（待审核 / 已通过 / 已拒绝 / 已取消） | `app/domain/constants.py` + `registration.status` |
| P2-F07 | 站内通知 | `app/domain/notification.py` + `/messages` |
| P2-F08 | 统计（已通过 / 待审核 / 剩余名额） | `RegistrationService.stats` |
| **P2-CR01-1** | **年级限定报名（仅大二/大三可直接报名）** | `GradeLimitedDirectPolicy` |
| **P2-CR01-2** | **学生年级与邮箱字段（grade 1—4）** | `student.grade` / `student.email` |
| **P2-CR02-1** | **报名通过 / 审核通过 / 审核拒绝同步发模拟邮件** | `EmailChannel` + `MockEmailSender` |
| **P2-CR02-2** | **邮件记录查询（收件人 / 主题 / 正文 / 状态 / 时间）** | `/admin/emails` + `email_log` 表 |

业务规则严格对照指导书附录 B.2 的 7 条，v2 增量见 `docs/01_需求分析_SRS_V2.md` 第 9 节。

## 2. 设计要点

- **策略模式**：`RegistrationPolicy` 抽象出 `decide(seats_left)` 与 `requires_approval()`；
  `DirectPolicy` 直接通过、`ApprovalPolicy` 进待审核。`RegistrationService` 只依赖接口，
  新增一类报名方式只需要加一个类并注册。
- **名额检查放在哪**：放在策略基类 `RegistrationPolicy.check()` 里，属于**公共规则**（所有策略都必须检查名额），
  而不是各个策略自己重复实现；策略只决定“通过还是待审核”。
- **v2 年级限定**：`GradeLimitedDirectPolicy` 继承 `DirectPolicy`（状态不变，仍是提交即通过），
  只覆盖 `check()`：先 `super().check()` 查名额，再校验 `grade ∈ {2,3}`，否则抛 `GRADE_NOT_ALLOWED`。
  `check()` 增加可选 `student` 参数由 Service 传入，策略保持无状态；`RegistrationService` 只改 1 行。
- **观察者模式**：`NotificationService.publish()` 是发布者，`INotificationChannel` 是观察者接口，
  站内信（InboxChannel）、审计（AuditChannel）、邮件（EmailChannel）是三个实现。业务侧不知道通知最终落在哪。
- **v2 邮件通道**：只处理报名通过、审核通过、审核拒绝三类事件；`event_key = sha1(学生|活动|事件|内容)`
  配唯一索引保证同一事件不重复发送；**先写 `email_log` 占位行再发送**，失败改 `FAILED` 并写原因，
  异常不外抛，因此不会回滚已提交的报名；`RegistrationService` 零改动。
- **通知失败不影响报名**：报名与状态变更在同一个事务里提交，通知是提交之后“尽力而为”；
  通道异常被 `publish()` 捕获并在审计表留一条 `NOTIFY_FAILED`，学生仍能在“我的报名”看到记录。
- **删除策略**：选**软删除**（`activity.deleted_at`）。报名记录是参与凭证，硬删会毁掉历史；
  软删除后学生端自动看不到，已报名学生收到“活动已取消”通知。

详细设计文档（用例说明、UML 类图、时序图、设计模式决策报告、v2 增量设计）见 `docs/`。

## 3. 快速开始

环境：Python 3.10+（本机用 3.13 验证）。

```bash
cd CampusEvent
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python seed_demo.py               # 可选：生成演示数据（加 --reset 重建）
python run.py                     # http://127.0.0.1:5000

# v2 演示：三个活动（年级限定 / 直接报名 / 需审核）
python tools/run_v2_demo.py --port 5055 --reset

# v2 演示：强制邮件失败（报名仍成功，邮件记 FAILED）
#   PowerShell: $env:CAMPUSEVENT_MAIL_FAIL="1"
CAMPUSEVENT_MAIL_FAIL=1 python tools/run_v2_demo.py --port 5056 --reset
```

演示账号（登录页下拉选择，无需注册）：

| 账号 | 姓名 | 年级 | 年级限定活动 |
| --- | --- | --- | --- |
| 2024001 | 张三 | 大二 | 可报名 |
| 2024002 | 李四 | 大三 | 可报名 |
| 2024003 | 王五 | 大一 | 被拒绝（提示原因） |
| 2024004 | 赵六 | 大四 | 被拒绝（提示原因） |
| admin | 管理员 | — | 管理活动 / 审批 / 查看邮件记录 |

## 4. 测试

```bash
python -m pytest -q --junitxml=docs/test-report-v2.xml
```

**81 条用例，0 失败**（v1 的 65 条回归 + v2 新增 16 条）：

| 文件 | 数量 | 覆盖内容 |
| --- | --- | --- |
| `tests/test_registration.py` | 22 | 报名、审批、取消、统计、事务与通知失败、唯一索引 |
| `tests/test_activity.py` | 16 | 表单校验、增改查、软删除、删除后审批失败 |
| `tests/test_web.py` | 15 | 登录、权限、页面流程、404、通知已读 |
| `tests/test_policy.py` | 10 | 策略接口、名额公共检查、策略无状态、标签表（v2 改为 3 项） |
| `tests/test_persistence.py` | 2 | 重启（新连接 / 新应用实例）后数据一致（C10） |
| `tests/test_v2_change.py` | 16 | CR1-01~05、CR2-01~05、公共约束、v1→v2 数据库迁移 |

测试采用每条用例一个独立 SQLite 文件（`tests/conftest.py`），不依赖执行顺序。

## 5. 数据库 Schema（v2）

```sql
student(student_id PK, name, grade CHECK(1..4), email)
activity(activity_id PK, title, category, start_at, location,
         capacity CHECK(capacity > 0),
         policy_type CHECK(policy_type IN ('DIRECT','APPROVAL','GRADE_LIMITED')),
         deleted_at)
registration(registration_id PK, activity_id FK, student_id FK, status, note,
             created_at, updated_at)
-- 同一学生同一活动最多一条“待审核/已通过”
CREATE UNIQUE INDEX ux_reg_active ON registration(activity_id, student_id)
  WHERE status IN ('待审核', '已通过');
message(message_id PK, student_id, activity_id, kind, content, created_at, is_read)
-- v2 新增：模拟邮件记录，event_key 唯一保证幂等
email_log(email_id PK, student_id, recipient, subject, body,
          status CHECK(status IN ('SENT','FAILED')), error, event_key UNIQUE, created_at)
```

状态取值：待审核 / 已通过 / 已拒绝 / 已取消；报名方式取值：DIRECT / APPROVAL / GRADE_LIMITED。

**迁移**：`repository.migrate_v2()` 在 `connect()` 中自动执行、幂等——`student` 用 `ALTER TABLE` 补两列；
`activity` 因 SQLite 不能改 CHECK，采用「建新表 → 拷数据 → 换名」（事务内完成，期间关闭外键）；
`email_log` 由 `CREATE TABLE IF NOT EXISTS` 建立。旧库打开即升级，不删数据。

## 6. 部署（Ubuntu 24.04）

服务器上 80 端口已被实验一的 StudyTask 占用，CampusEvent 用 **8080** 端口共存。
已在 `47.106.192.221` 上线 **v2**：`campusevent.service`（systemd，`Restart=always`）托管 gunicorn，
防火墙放行 TCP 8080，公网访问 <http://47.106.192.221:8080>。

从零部署的命令（仓库已含 `tools/deploy.sh`，服务器上执行即可）：

```bash
# 本地：导出当前提交并上传
git archive --format=tar.gz HEAD -o /tmp/campusevent.tar.gz
scp /tmp/campusevent.tar.gz root@47.106.192.221:/root/

# 服务器
cd /root/CampusEvent
tar -xzf /root/campusevent.tar.gz -C /root/CampusEvent
systemctl restart campusevent            # 代码更新后重启即可，数据库自动迁移
```

`tools/deploy.sh` 用于首次部署：建 venv、装依赖、写 `/etc/systemd/system/campusevent.service`
（含随机 `CAMPUSEVENT_SECRET`、`Restart=always`）、灌演示数据并 `systemctl enable --now`。
注意脚本必须保持 LF 换行（`.gitattributes` 已强制），否则 bash 报 `set: pipefail: invalid option name`。

持久化文件：`instance/campusevent.sqlite`（重启不丢数据；v1→v2 迁移前的备份放在服务器 `/root/campusevent-v1-backup.sqlite`）。
验证：`curl -I http://127.0.0.1:8080/login` 返回 200；外网访问 `http://47.106.192.221:8080`。

## 7. 文档索引

| 文件 | 内容 |
| --- | --- |
| `docs/01_需求分析_SRS_V2.md` | 需求分析、B.2 规则映射、v2 增量需求（第 9 节） |
| `docs/02_用例说明_V2.md` | UC-01 ~ UC-08、C1–C10，v2 新增 UC-CR1 / UC-CR2 |
| `docs/03_设计模式与UML说明_V2.md` | 设计模式决策报告、v2 增量设计说明 |
| `docs/04_设计评审表_V2.md` | 送审材料清单、评审签名表、v2 增量评审 |
| `docs/05_测试用例与回归表_V2.md` | 81 条用例明细、变更测试表、回归记录、缺陷表 |
| `docs/06_变更影响分析_V2.md` | CR-01 / CR-02 正式影响分析（方案对比、迁移风险、差异统计） |
| `docs/07_项目总结_V2.md` | 项目总结与可维护性对照（v1 vs v2 实测） |
| `docs/08_验收记录_V2.md` | C1–C10 与 CR 变更验收步骤、截图编号、线上验收 |
| `docs/diagrams/` | 用例图、v1 类图、报名/审批时序图、v2 增量类图 |
| `docs/screenshots/` | 25 张真实浏览器截图（20 张 v1 + 5 张 v2） |
| `docs/实验二_实验报告_宋逸轩_V2.docx` | 实验报告（含“七、需求变更实现”章节） |
| `docs/实验二_演示_宋逸轩_V2.pptx` | 演示文稿（17 页，含 CR-01 / CR-02 / 变更度量三页） |
| `docs/test-report-v2.xml` | 81 条用例的 JUnit 报告 |
| `AI_DEV_LOG.md` | AI 协作记录（v1 的 11 轮 + v2 的 5 轮） |

## 8. 目录结构

```
CampusEvent/
├── app/
│   ├── __init__.py            # 暴露 create_app
│   ├── web/__init__.py        # Flask 装配层：路由、会话、错误页、/admin/emails
│   ├── domain/
│   │   ├── constants.py       # 状态、策略编码、年级、SealError
│   │   ├── entities.py        # Student / Activity / Registration / Message
│   │   ├── policy.py          # 策略模式：直接 / 审核 / 年级限定
│   │   ├── notification.py    # 观察者模式：站内信 / 审计 / 邮件通道
│   │   ├── repository.py      # SQLite 访问 + Schema + migrate_v2
│   │   ├── registration_service.py  # 报名核心业务
│   │   └── activity_service.py      # 活动管理 + 表单校验
│   ├── templates/             # Jinja2 页面（11 个，含 admin_emails.html）
│   └── static/style.css
├── tests/                     # pytest：81 条（含 test_v2_change.py）
├── tools/                     # 演示服务、图表与报告生成脚本
├── docs/                      # 设计文档、UML、截图、报告、PPT
├── run.py                     # 开发服务器
├── seed_demo.py               # 演示数据
├── requirements.txt
└── AI_DEV_LOG.md              # 与 AI 的关键协作记录
```

## 9. 已知取舍

- 登录是“演示账号下拉选择”，没有密码与注册流程——实验关注报名业务规则，不关注认证。
- 名额并发用 `BEGIN IMMEDIATE` 串行化写入，单机 SQLite 足够；多实例部署需换成独立数据库。
- 邮件为**同步**发送，接真实 SMTP 时会阻塞请求（当前 Mock 无网络，未优化），后续应改后台任务。
- 通知去重目前两套实现（站内信按内容、邮件按 `event_key`），语义应统一为“业务事件 ID”。
- 策略 `check()` 通过加参数接收学生，规则继续增多会膨胀，后续应改为传 `RegistrationContext`。
- 年级取值硬编码 1—4，若学制变化（如五年制）需要迁移。
