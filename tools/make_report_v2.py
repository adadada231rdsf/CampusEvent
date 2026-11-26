# -*- coding: utf-8 -*-
"""在 baseline-v1 报告基础上生成 V2 报告：新增“需求变更实现”章节，附录顺延。

    C:\\Users\\alice\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe tools\\make_report_v2.py
"""
from __future__ import annotations

import copy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

BASE = Path(__file__).resolve().parent.parent
SRC = BASE / "docs" / "实验二_实验报告_宋逸轩.docx"
OUT = BASE / "docs" / "实验二_实验报告_宋逸轩_V2.docx"
SHOT = BASE / "docs" / "screenshots"
DIAG = BASE / "docs" / "diagrams"

BODY_FONT = "Segoe UI"
EA_FONT = "等线"
MONO = "Consolas"


def style_run(run, size=10.5, bold=False, name=BODY_FONT):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    if name == MONO:
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), MONO)
    else:
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), EA_FONT)


class Inserter:
    """在锚点段落前依次插入内容，保证顺序正确。"""

    def __init__(self, doc, anchor):
        self.doc = doc
        self.anchor = anchor

    def _p(self):
        return self.doc.add_paragraph()

    def h1(self, text):
        p = self._p()
        p.style = self.doc.styles["Heading 1"]
        style_run(p.add_run(text), 16, True, "等线")
        self.anchor._p.addprevious(p._p)
        return p

    def h2(self, text):
        p = self._p()
        p.style = self.doc.styles["Heading 2"]
        style_run(p.add_run(text), 13, True, "等线")
        self.anchor._p.addprevious(p._p)
        return p

    def body(self, text, indent=True):
        p = self._p()
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.space_after = Pt(3)
        if indent:
            p.paragraph_format.first_line_indent = Pt(21)
        style_run(p.add_run(text), 10.5)
        self.anchor._p.addprevious(p._p)
        return p

    def bullet(self, text):
        p = self._p()
        p.paragraph_format.left_indent = Pt(21)
        p.paragraph_format.first_line_indent = Pt(-10)
        p.paragraph_format.line_spacing = 1.35
        p.paragraph_format.space_after = Pt(1)
        style_run(p.add_run("· " + text), 10.5)
        self.anchor._p.addprevious(p._p)
        return p

    def code(self, text):
        for line in text.strip("\n").split("\n"):
            p = self._p()
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.left_indent = Pt(14)
            style_run(p.add_run(line if line else " "), 8.5, False, MONO)
            self.anchor._p.addprevious(p._p)

    def image(self, path: Path, caption: str, width=15.4):
        p = self._p()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(1)
        p.add_run().add_picture(str(path), width=Cm(width))
        self.anchor._p.addprevious(p._p)
        cap = self._p()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(6)
        style_run(cap.add_run(caption), 9)
        self.anchor._p.addprevious(cap._p)

    def table(self, header, rows, widths=None):
        t = self.doc.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        for i, h in enumerate(header):
            cell = t.rows[0].cells[i]
            cell.text = ""
            style_run(cell.paragraphs[0].add_run(h), 9.5, True, "等线")
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = ""
                style_run(cells[i].paragraphs[0].add_run(str(v)), 9)
        self.anchor._p.addprevious(t._tbl)
        # 表后留白
        p = self._p()
        p.paragraph_format.space_after = Pt(2)
        self.anchor._p.addprevious(p._p)

    def page_break(self):
        p = self._p()
        p.add_run().add_break(WD_BREAK.PAGE)
        self.anchor._p.addprevious(p._p)


def main() -> None:
    doc = Document(SRC)

    # ---------- 封面版本说明 ----------
    for p in doc.paragraphs[:16]:
        if "baseline-v1" in p.text and "CR" in p.text:
            for r in p.runs[1:]:
                r.text = ""
            p.runs[0].text = ("个人独立完成，对应 v1 基线 baseline-v1；v2 已完成 CR-01（年级限定报名）"
                              "与 CR-02（邮件通知），材料以 V2 后缀命名。")
            break

    anchor = None
    for p in doc.paragraphs:
        if p.style.name == "Heading 1" and p.text.strip().startswith("七、附录"):
            anchor = p
            break
    if anchor is None:
        raise SystemExit("未找到“七、附录”标题")

    ins = Inserter(doc, anchor)
    ins.page_break()

    # ================= 第七章 需求变更 =================
    ins.h1("七、需求变更实现（CR-01 / CR-02）")
    ins.body("教师在实验二验收基线后的课堂上发布了两个变更单。收到 CR 后先做影响分析（docs/06_变更影响分析_V2.md），"
             "再在 change-v2 分支上实现；本系统原有的策略模式与观察者模式正是为这类变更预留的扩展点。")

    ins.h2("7.1 CR-01：新增年级限定报名")
    ins.body("变更要求：活动新增「年级限定直接报名」；学生新增年级字段（1—4）；仅大二、大三可报名，其他年级要给出明确提示；"
             "该规则仍须遵守名额、活动开始时间、重复报名等公共约束；原有直接报名与审核报名的行为不得改变。")
    ins.body("设计选择：新增一个策略类 GradeLimitedDirectPolicy，继承 DirectPolicy（因为报名状态没变，仍是提交即通过），"
             "只覆盖前置校验；策略基类的 check() 增加可选的 student 参数，由 Service 把已取到的学生行传进来，"
             "策略保持无状态、可单测。RegistrationService 只改了 1 行调用参数，事务、名额、重复报名、开始时间四段逻辑一行未改。")
    ins.code("""class GradeLimitedDirectPolicy(DirectPolicy):
    code, label = "GRADE_LIMITED", "年级限定（大二/大三）"

    def check(self, *, seats_left, capacity, student=None):
        super().check(seats_left=seats_left, capacity=capacity)   # 先走公共规则（名额）
        grade = int(student["grade"])
        if grade not in (2, 3):
            raise SealError(f"该活动仅限大二、大三学生报名，你当前是{grade_label(grade)}学生",
                            "GRADE_NOT_ALLOWED")""")
    ins.body("数据迁移：SQLite 不能修改 CHECK 约束，因此 activity 表采用「建新表→拷数据→换名」的方式放开 GRADE_LIMITED；"
             "student 表用 ALTER TABLE 补 grade、email 两列。迁移函数 migrate_v2() 在 connect() 中自动执行、幂等，"
             "旧库不重建、数据不丢，并由 tests/test_v2_change.py 中的迁移用例覆盖。")
    ins.image(SHOT / "v2_01_grade_rejected.png",
              "图 7-1  大一学生报名年级限定活动被拒绝，提示写明原因与当前年级")
    ins.image(SHOT / "v2_02_grade_pass.png",
              "图 7-2  大二学生报名同一活动成功，剩余名额实时扣减")

    ins.h2("7.2 CR-02：新增邮件通知")
    ins.body("变更要求：在站内消息之外，对报名通过、审核通过、审核拒绝三类事件同步发送模拟邮件；"
             "邮件失败必须记录错误但不得回滚报名；同一业务事件不得重复发送；且不能把邮件代码写进 RegistrationService。")
    ins.body("设计选择：新增 EmailChannel 作为观察者订阅 publish()，内部用 MockEmailSender 模拟发送；"
             "NotificationService 默认通道加一项即可，业务代码零改动。"
             "三个硬要求分别落在：① 邮件在事务提交后投递，异常在通道内吞掉返回 False，不向上抛，因此不影响报名；"
             "② 先写 email_log 占位行再发送，失败时改 FAILED 并写入错误原因，保证「尝试过」一定有记录；"
             "③ event_key = sha1(学生|活动|事件类型|内容) 并建唯一索引，INSERT OR IGNORE 后 rowcount 为 0 即跳过，重复提交不会发第二封。")
    ins.code("""email_id = repo.begin_email(conn, student_id, recipient, subject, body, event_key)
if email_id is None:            # 同一业务事件已发过（唯一索引挡住）
    return False
try:
    self.sender.send(recipient, subject, body)
except Exception as exc:        # 邮件失败：只留痕，不抛、不回滚报名
    repo.mark_email_failed(conn, email_id, f"{type(exc).__name__}: {exc}")
    return False""")
    ins.body("为便于验收，新增管理员页面「邮件记录」（/admin/emails），展示收件人、主题、正文、状态（SENT / FAILED）、时间与统计；"
             "同时提供 CAMPUSEVENT_MAIL_FAIL=1 开关强制注入发送失败，用于演示 CR2-03。")
    ins.image(DIAG / "class-diagram-v2-delta.png",
              "图 7-3  v2 增量设计：绿色为新增，灰色虚线框表示核心流程未改（仅 1 行调用参数变化）")
    ins.image(SHOT / "v2_04_admin_emails.png",
              "图 7-4  邮件记录页：报名通过后站内信与邮件同时留痕（状态 SENT）")
    ins.image(SHOT / "v2_05_mail_failed.png",
              "图 7-5  注入邮件故障后：报名仍然成功，邮件记录为 FAILED 并写明失败原因")

    ins.h2("7.3 变更后的回归与可维护性度量")
    ins.table(
        ["变更测试（教师材料）", "期望", "结果"],
        [
            ["CR1-01 大二报名年级限定", "通过", "通过（状态已通过）"],
            ["CR1-02 大三报名年级限定", "通过", "通过"],
            ["CR1-03 大一报名年级限定", "拒绝并显示原因", "通过（GRADE_NOT_ALLOWED + 提示年级）"],
            ["CR1-04 大四报名年级限定", "拒绝并显示原因", "通过"],
            ["CR1-05 重跑原有 C1—C10", "全部保持通过", "通过（1 条旧断言按需求更新）"],
            ["CR2-01 直接报名通过", "站内信与邮件均有记录", "通过（SENT）"],
            ["CR2-02 审核批准 / 拒绝", "两渠道记录对应结果", "通过（主题区分通过/未通过）"],
            ["CR2-03 邮件发送失败", "报名状态正确、错误有日志", "通过（仍已通过，FAILED + 原因）"],
            ["CR2-04 重复提交同一动作", "不重复生成相同通知", "通过（event_key 唯一索引）"],
            ["CR2-05 重跑原有 C1—C10", "原有功能保持通过", "通过"],
        ],
    )
    ins.body("回归结果：变更后共 81 条自动化用例（v1 的 65 条 + v2 新增 16 条），0 失败，报告归档为 docs/test-report-v2.xml。"
             "其中 test_labels_cover_both_policies 断言「只有两种策略标签」，与 CR-01 直接冲突，属于「旧测试断言了新需求已改变的行为」，"
             "按需求更新为三项并在测试中注明原因，未改实现去迁就旧断言。")
    ins.table(
        ["指标", "baseline-v1", "change-v2", "说明"],
        [
            ["新增类数", "—", "3", "GradeLimitedDirectPolicy、EmailChannel、MockEmailSender"],
            ["修改的核心业务类", "—", "3（各 ≤3 行）", "Policy 签名、Service 1 行、Notifier 1 行"],
            ["域层代码行数", "701", "1154", "迁移与邮件记录占主要增量"],
            ["测试数量", "65", "81", "新增 16 条，全部通过"],
            ["回归失败数", "0", "0", "1 条旧断言按需求更新"],
            ["AI 交互轮次", "11", "5", "需求明确、模式沿用，沟通成本下降"],
        ],
    )
    ins.body("结论：两个 CR 都落在 v1 预留的扩展点上——新增一种报名规则只需加一个策略类，新增一种通知方式只需加一个观察者，"
             "核心服务分别只改了 1 行和 0 行。代价集中在策略接口签名演进与数据库迁移，后者用幂等迁移函数控制在可接受范围。")

    # 附录顺延为第八章
    for r in anchor.runs[1:]:
        r.text = ""
    anchor.runs[0].text = "八、附录"

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
