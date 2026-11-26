# AI 协作开发日志（v2：CR-01 / CR-02）

- 学生：242806010116　宋逸轩
- 协作工具：DeepSeek Harness（编码智能体）+ 人工验收
- 时间：2026-11-26
- 基线：`baseline-v1`；分支：`change-v2`

> v1 的 11 轮记录见 `AI_DEV_LOG.md`。本文件只记录本次变更的 5 轮协作。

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
