# 设计模式与 UML 说明（v2 增量）

- 课程：《软件工程》实验二　CampusEvent
- 学生：242806010116　宋逸轩
- 基线：`baseline-v1`（v1 的完整类图与时序图见 `docs/03_设计模式与UML说明_V2.md` 与 `docs/diagrams/`）
- 本文件只说明 **change-v2 新增/改动了什么，以及为什么这样改**

![v2 增量设计](diagrams/class-diagram-v2-delta.png)

> 图：绿色为 v2 新增，蓝色为 v1 已有，灰色虚线框表示核心流程未改、仅调用参数变化。

---

## 1. CR-01：年级限定报名 = 新增一个策略类

### 1.1 类结构

```
RegistrationPolicy（抽象）
├─ check(*, seats_left, capacity, student=None)   ← v2 增加 student 形参
├─ DirectPolicy            decide() → 已通过
│   └─ GradeLimitedDirectPolicy  check() 覆盖：先 super().check()，再校验 grade ∈ {2,3}
└─ ApprovalPolicy          decide() → 待审核
```

| 类 | 职责 | 变化 |
| --- | --- | --- |
| `RegistrationPolicy` | 定义「一次报名落到什么状态」与公共约束（名额） | `check()` 增加可选 `student` 参数，默认 `None`，旧调用不受影响 |
| `DirectPolicy` | 提交即通过 | 不变 |
| `ApprovalPolicy` | 提交后待审核 | 不变 |
| `GradeLimitedDirectPolicy` | 年级限定活动的直接报名 | **新增**：继承 `DirectPolicy`，只覆盖资格检查 |

### 1.2 为什么继承 `DirectPolicy` 而不是继承抽象基类

年级限定活动**没有改变报名状态**（提交即通过），只改变了「谁有资格提交」。若直接继承 `RegistrationPolicy`，需要重复实现 `decide()` 与 `requires_approval()`；继承 `DirectPolicy` 后只写 8 行资格校验，符合 DRY，也把「年级限定 = 直接报名 + 资格」的业务事实表达在继承关系里。

### 1.3 为什么资格校验放 `check()` 而不是 `decide()`

- `decide()` 的语义是「状态迁移」，年级不满足时不应产生任何状态；
- `check()` 的语义是「前置校验」，与名额校验同级，异常统一以 `SealError` 抛出，界面层只需展示 `message`；
- 这样「名额满」与「年级不符」的错误码分别是 `CAPACITY_FULL` / `GRADE_NOT_ALLOWED`，便于测试与后续统计。

### 1.4 为什么策略不自己去查学生

v1 约定策略是**无状态、可共享的单例**（`_POLICIES` 里每个策略只有一个实例）。若策略内部查库，就需要注入连接，破坏无状态性并让单测必须建库。改为 Service 把已取到的 `Row` 传入，策略只做纯判断，单测可以直接构造 `{"grade": 1}` 这样的字典。

### 1.5 与「可组合规则」方案的对比

| 维度 | 新增策略类（采纳） | 规则责任链 |
| --- | --- | --- |
| 改动量 | +1 类，Service 1 行 | 需重构 `check()` 为规则列表，改 3 个类 |
| 可读性 | 一个类对应一种活动类型，直观 | 规则可自由组合，但调用链变长 |
| 适用场景 | 活动类型有限、每类规则固定 | 规则数量与组合爆炸时 |
| 结论 | 当前 3 类活动，够用 | 记为后续演进方向 |

---

## 2. CR-02：邮件通知 = 新增一个观察者通道

### 2.1 类结构

```
INotificationChannel（抽象）
├─ InboxChannel     站内信（v1）
├─ AuditChannel     审计留痕（v1）
└─ EmailChannel     v2：三类事件 → 模拟邮件
        └── MockEmailSender   send(to, subject, body)，可注入失败
```

`NotificationService` 默认通道：`[InboxChannel(), AuditChannel(), EmailChannel()]`（v2 只改这一行）。

### 2.2 三个硬要求的实现位置

| 要求 | 实现 |
| --- | --- |
| 邮件失败不得回滚报名 | 邮件在事务提交后由 `publish()` 投递；`EmailChannel` 内部 `try/except` 吞异常返回 `False`；`publish()` 对所有通道异常也只记录不抛 |
| 失败必须留痕 | 先 `begin_email()` 写 `SENT` 占位行，发送失败再 `mark_email_failed()` 改 `FAILED` 并写 `error` |
| 同一事件不重复发送 | `event_key = sha1(学生|活动|事件类型|内容)`，`email_log` 上唯一索引，`INSERT OR IGNORE` 后 `rowcount==0` 即跳过 |

### 2.3 为什么「先写记录再发送」

反过来（先发送成功再写记录）在两个时刻会丢证据：① 发送成功、写库前进程崩溃；② 发送抛异常但记录没写成。先写占位行、再改状态，能保证「每一封尝试发送的邮件都有一行记录」，这也是 CR「失败必须记录错误」的直接要求。

### 2.4 为什么邮件正文复用站内信文案

`EmailChannel` 直接使用 `message.content` 作为正文，主题按事件类型映射。好处是不新增模板、文案只维护一处；代价是将来邮件需要独立排版（HTML、落款）时要拆出 `NotificationTemplate`，已列为技术债。

### 2.5 观察者模式在这里的实际收益

本次 CR-02 的三个事件点（报名通过、审核批准、审核拒绝）在 v1 已经统一走 `_notify()` → `publish()`。因此**业务代码一行未改**，只新增订阅者；如果 v1 把通知写在 Service 里，本次至少改 3 处，并且要在每处重复处理失败语义。

---

## 3. 数据库结构增量

| 表 | 变化 | 说明 |
| --- | --- | --- |
| `student` | `+ grade INTEGER NOT NULL DEFAULT 1 CHECK(1..4)`、`+ email TEXT NOT NULL DEFAULT ''` | 年级用于 CR-01，邮箱用于 CR-02 |
| `activity` | `policy_type` 的 CHECK 由 `('DIRECT','APPROVAL')` 扩为 `('DIRECT','APPROVAL','GRADE_LIMITED')` | SQLite 不支持改 CHECK，用「建新表→拷数据→换名」迁移 |
| `email_log` | **新增**：`email_id, student_id, recipient, subject, body, status(SENT/FAILED), error, event_key, created_at`；唯一索引 `ux_email_event(event_key)` | 邮件记录与幂等键 |

迁移实现见 `app/domain/repository.py::migrate_v2()`，在 `connect()` 中自动执行、幂等、不删数据；由 `tests/test_v2_change.py::test_v1_database_migrates_to_v2` 覆盖。

---

## 4. 设计结论

1. 两个 CR 都落在 v1 预留的扩展点上（策略注册表、通知通道列表），没有推翻原有结构；
2. 代价集中在「策略接口签名」和「迁移函数」两处，属于一次性成本；
3. 仍未解决的老问题：策略只接收 `seats_left` 与 `student`，如果将来出现需要「活动本身 + 报名历史」的规则，应改为传 `RegistrationContext` 对象，而不是继续加参数。
