# AI_DEV_LOG —— CampusEvent 关键协作记录

- 项目：CampusEvent 校园活动报名系统（《软件工程》实验二）
- 学生：242806010116 宋逸轩
- 说明：按指导书附录 D.2 记录 5–10 条**有代表性**的协作，重点不是“AI 写了什么”，
  而是“我给了什么指令、AI 产出有什么问题、我如何判断与验证”。
- 提交对应：baseline-v1 之前的记录都属于同一版本；`commit` 列填标签或提交主题，精确 hash 见 `git log --oneline`。

| # | 时间 / commit | 任务与给 AI 的关键指令 | AI 产出与问题 | 学生判断 / 验证 |
| --- | --- | --- | --- | --- |
| 1 | 2026-11-18 / `baseline-v1`（设计阶段） | “先按指导书 3.4-A/B/C 出设计材料：用例图、UML 类图、报名与审批两张时序图；说明名额检查属于公共规则还是策略责任，不要写实现代码。” | 给出 6 个类的职责表 + 策略/观察者两种方案；初稿把名额检查写进了 `DirectPolicy` 与 `ApprovalPolicy` 各一份 | **否决**：名额是活动约束，与报名方式无关，写两份会在新增策略时漏写。要求移到基类 `check()`，并让审批复查复用同一方法。修改后与 B.2-3/C8 一致 |
| 2 | 2026-11-18 / 设计评审前 | “把用例说明写成可验收的：每个用例要有前置条件、主流程、异常分支和错误码，C1–C10 要能对应到用例。” | 产出了 8 个用例，但 C8（批准时满员失败）只写了“提示失败”，没有说明状态保持待审核 | 补充为：`approve` 复查 `seats_left<=0` 抛 `CAPACITY_FULL`，**状态不变**；并把它写进时序图的 alt 分支。后续 `test_approve_when_capacity_full_fails` 就按这句断言 |
| 3 | 2026-11-18 / 设计评审前 | “类图要能看出依赖方向：Service 依赖策略抽象而不是具体策略；通知通道是接口。” | 第一版类图把 `RegistrationService` 直接连到 `DirectPolicy`、`ApprovalPolicy`，还漏了 `repository` | 按依赖倒置改为 `Service ..> RegistrationPolicy`，具体策略只与抽象类有继承关系；补 `<<module>> repository` 与 `constants`。评审同学据此确认“新增策略不改 Service” |
| 4 | 2026-11-19 / 实现阶段 | “按类图实现域层，`register()` 里不允许出现 `if policy_type`；通知在事务提交后发送，失败要留痕但不能影响报名。” | 实现基本符合；但 `publish()` 把异常只记在内存 `self.failures`，数据库无痕迹 | **要求返工**：增加 `NOTIFY_FAILED` 审计行（含通道名、异常、原文），并用 try/except 包住二次写入。补测试 `test_notification_failure_does_not_lose_registration` |
| 5 | 2026-11-19 / 实现阶段 | “把所有业务规则列成清单，逐条指出代码位置与测试名，找不到就标红。” | 清单里 B.2-5 的“活动开始后不允许新增报名”标红——代码只检查了名额 | **确认缺陷 D-01**：在 `register()` 加 `start_at <= now → ACTIVITY_STARTED`；同时明确取消不受限，补两条测试。这是“让 AI 自查清单”最有效的一次 |
| 6 | 2026-11-19 / 测试阶段 | “测试要能脱离 HTTP：直接构造 `RegistrationService(conn, notifier)`；每条用例独立 SQLite 文件；时间用固定 FUTURE/PAST，不要依赖当前时间。” | 生成了 65 条用例；最初用 `tempfile.mkdtemp()` 建库，在本机报 `sqlite3.OperationalError: unable to open database file` | 定位为临时目录不可写，改为在 `tests/_tmpdb/` 下用 uuid 命名并 teardown 清理。另抽查 5 条用例，确认断言的是状态与数据，而不只是返回码 |
| 7 | 2026-11-19 / 测试阶段 | “补三类边界：待审核不占名额、满员时批准不超上限、绕过服务层直接插两行看索引是否拦住。” | 前两类有；第三类 AI 认为“索引只是优化”，没写 | **坚持要写**：部分唯一索引 `ux_reg_active` 是规则 4 的最后一道防线，必须有测试证明它有效。结果 `test_database_index_blocks_two_active_rows` 通过，也让报告可以写“三层兜底” |
| 8 | 2026-11-19 / 验收取证 | “用真实浏览器把 C1–C10 走一遍并截图，图里不能有工具自己的浮层，失败分支（满员/重复报名）也要有证据。” | 截图里出现“DeepSeek · 页面标题”浮层遮挡 flash；AI 先猜是页面伪元素，改 CSS 无效 | 用 DOM 探针定位到浏览器注入的 `#ego-agent-cursor-overlay`，改为截图前 `display:none` + CDP 整页截图。19 张图重截，逐张检查无浮层 |
| 9 | 2026-11-19 / 验收取证 | “满员和重复报名时按钮是隐藏的，怎么取证？” | AI 建议直接改数据造状态，风险是绕过真实入口 | **否决**：改用 `fetch(url, {method:'POST', redirect:'manual'})` 直接打真实路由，再读 flash。这样既验证了后端拒绝，又不伪造数据 |
| 10 | 2026-11-19 / 文档阶段 | “把测试结果、缺陷记录、可维护性基线整理成报告素材；文案要以当前操作者视角复读一遍。” | 发现批准失败提示“请先联系管理员扩大名额”，而操作者就是管理员 | **缺陷 D-03**：改为“请先扩大名额或拒绝该申请”，重截 `12-approve-fail-full.png`。同时要求报告里的每个结论都能指到代码、测试或截图 |
| 11 | 2026-11-19 / 部署阶段 | “服务器是阿里云轻量应用服务器，80 端口跑着实验一，把 CampusEvent 部署到 8080 并 systemd 常驻，别动实验一。” | 第一版 `tools/deploy.sh` 在 Windows 上写盘是 CRLF，服务器执行报 `set: pipefail\n: invalid option name`；另外本机没有 sshpass/paramiko，密码登录只能靠 `SSH_ASKPASS` + 一个打印密码的小 exe | 先用 `sed -i 's/\r$//'` 在服务器修好脚本，回头在仓库加 `.gitattributes`（`*.sh eol=lf`）根治；部署后核对 `systemctl is-enabled/is-active`、`curl 127.0.0.1:8080/login`=200、admin 登录 302，确认实验一 `studytask.service` 仍在 80 端口正常 |

## 统计（v1）

- 协作轮次：11 轮（设计 3、实现 2、测试 2、验收 2、文档 1、部署 1）。
- 被否决/返工的 AI 产出：6 处（#1 名额归属、#4 通知留痕、#5 开始时间校验、#7 索引测试、#9 伪造数据、#11 CRLF 部署脚本）。
- 通过 AI 发现并修复的缺陷：D-01、D-02（自查清单）、D-03（文案复读）。
- 结论：AI 在“生成骨架与穷举清单”上效率最高；在“业务规则边界、事务语义、面向谁写文案”上必须人工复核。

---

# 第二部分：v2 变更协作记录（CR-01 / CR-02）

- 学生：242806010116　宋逸轩
- 协作工具：DeepSeek Harness（编码智能体）+ 人工验收
- 时间：2026-11-26
- 基线：`baseline-v1`；分支：`change-v2`

> 第一部分是 v1 的 11 轮协作（表格形式）；以下是 v2 变更的 5 轮协作记录。

---

## 第 1 轮　读 CR、做影响分析

**我的输入**：把教师材料里的 CR-01 / CR-02 原文贴给 AI，要求先不改代码，只输出影响分析：受影响文件、设计备选、数据迁移风险。

**AI 产出**：

- 受影响文件清单（域层 6 个 + 装配层 1 个 + 模板 5 个）；
- CR-01 的三个方案对比（新增策略 / Service 内 if / 规则责任链），建议新增策略；
- 指出 `activity.policy_type` 的 CHECK 约束是硬约束，SQLite 改不了，必须重建表；
- 提示旧测试里可能有断言「只有 2 种策略」的用例。

**我的判断**：方案 A 采纳；要求 AI 把「为什么继承 DirectPolicy」「为什么放 check()」写进文档，因为评分看设计理由。

**结果**：`docs/06_变更影响分析_V2.md` 定稿，之后才允许改代码。

---

## 第 2 轮　CR-01 实现

**我的输入**：「按分析实现 CR-01，策略不查库，Service 只传参」。

**AI 产出**：

- `GradeLimitedDirectPolicy`（8 行核心逻辑）；
- `check(*, seats_left, capacity, student=None)` 改造；
- `migrate_v2()`：student 加列 + activity 重建表 + 幂等；
- `registration_service.register()` 一行改动。

**AI 犯的错**：

1. 第一次把 `check()` 写成位置参数 `check(self, seats_left, capacity, student=None)`，导致旧测试 `TypeError`；
2. 用 PowerShell 写文件时带了 BOM，`SyntaxError: invalid character '\ufeff'`。

**我的处理**：要求改回仅关键字参数（兼容旧调用）；BOM 问题批量清理并记录到缺陷表 D2-02。

---

## 第 3 轮　模板与展示层

**我的输入**：「活动详情页把年级限定显示成需审核了，全部改成查 POLICY_LABELS，顺便登录页显示年级」。

**AI 产出**：3 个模板改查表、按钮文案区分、登录页加年级说明；新增 `GRADE_LABELS` 注入。

**我的判断**：接受。并让 AI 记进影响分析「预估偏差原因：展示层硬编码」。

---

## 第 4 轮　CR-02 实现

**我的输入**：「按观察者加邮件通道；先写记录再发送；失败只能记 FAILED，不能抛；同一事件不能发两次」。

**AI 产出**：

- `MockEmailSender`（可 `fail_all` / `fail_to` 注入失败）；
- `EmailChannel`：事件白名单、`event_key` 哈希、`INSERT OR IGNORE` 幂等、失败改状态；
- `email_log` 表 + 唯一索引 + 5 个仓储函数；
- `NotificationService` 默认通道加一项。

**验证**：`test_cr2_03` 显示邮件失败时报名仍 `已通过`、记录 `FAILED`，符合要求。

---

## 第 5 轮　记录页、回归与材料

**我的输入**：「加一个管理员邮件记录页，跑全量测试，把报告和 PPT 也更新成 V2」。

**AI 产出**：

- `/admin/emails` + `admin_emails.html`（统计卡 + 表格）；
- `CAMPUSEVENT_MAIL_FAIL=1` 演示开关；
- 全量回归 81/81，`docs/test-report-v2.xml`；
- 更新报告与 PPT（V2 后缀）。

**我的验收**：浏览器实际点过三条路径——大一被拒、大二通过、邮件失败留痕，截图见 `docs/screenshots/v2_*.png`。

---

## 本轮协作统计

| 指标 | 数值 |
| --- | --- |
| 协作轮次 | 5 |
| AI 直接产出的代码行 | 约 360 行（含测试） |
| AI 产出被我打回/修正 | 2 处（参数签名、模板硬编码） |
| 需要我人工判断的设计点 | 3 处（继承关系、check 位置、先写后发顺序） |
| 回归失败→修复 | 1 轮 |

**体会**：这次 AI 在「按已有模式新增一个类」上非常稳，几乎不用改；出问题的地方都在**边界**——接口签名演进、展示层硬编码、文件编码。说明把模式约定写清楚（v1 文档里的「策略无状态、观察者只订阅」）能显著降低协作成本。
