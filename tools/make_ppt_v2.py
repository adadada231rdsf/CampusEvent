# -*- coding: utf-8 -*-
"""生成 v2 答辩演示：在 v1 基础上新增 CR-01 / CR-02 / 变更度量三页。

    C:\\Users\\alice\\anaconda3\\python.exe tools\\make_ppt_v2.py
输出：docs/实验二_演示_宋逸轩_V2.pptx
"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "tools"))

import make_ppt as M  # noqa: E402

from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.text import MSO_ANCHOR  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

OUT = BASE / "docs" / "实验二_演示_宋逸轩_V2.pptx"
ACCENT = M.ACCENT
PRIMARY = M.PRIMARY
WHITE = M.WHITE
INK = M.INK
MUTED = M.MUTED


def _table(slide, rows, x, y, w, h, col_w=None):
    tbl = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                 Inches(w), Inches(h)).table
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(val)
            for run in cell.text_frame.paragraphs[0].runs:
                run.font.name = M.FONT
                run.font.size = Pt(10.5 if c else 11)
                run.font.bold = r == 0
                run.font.color.rgb = WHITE if r == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = PRIMARY if r == 0 else (
                WHITE if r % 2 else RGBColor(0xF7, 0xF8, 0xFA))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    return tbl


def _renumber(slide, old, new):
    """把页脚页码文本框从 old 改成 new（v1 的 deploy/ai 页写死了 12/13）。"""
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() == old:
            para = sh.text_frame.paragraphs[0]
            if para.runs:
                para.runs[0].text = new
                for r in para.runs[1:]:
                    r.text = ""
            return True
    return False


def slide_cr01(prs):
    s = M.page(prs, "CHANGE · CR-01", "年级限定报名：新增一个策略类，核心流程只改 1 行", "12")

    M.card(s, 0.75, 1.85, 6.15, 3.05, top_color=ACCENT)
    M.text(s, 0.98, 2.02, 5.7, 0.35, "要求", size=13, bold=True, color=ACCENT)
    M.text(s, 0.98, 2.42, 5.7, 2.3, [
        ("·　Activity 支持「年级限定直接报名」", {"size": 11.5}),
        ("·　Student 新增 grade（1—4）", {"size": 11.5}),
        ("·　仅 grade ∈ {2,3} 可报名，其余给明确提示", {"size": 11.5}),
        ("·　名额 / 开始时间 / 重复报名 仍要生效", {"size": 11.5}),
        ("·　原有直接报名、审核报名行为不变", {"size": 11.5}),
    ], spacing=1.25)

    M.card(s, 7.15, 1.85, 5.45, 3.05, top_color=PRIMARY)
    M.text(s, 7.38, 2.02, 5.0, 0.35, "做法", size=13, bold=True)
    M.text(s, 7.38, 2.42, 5.0, 2.3, [
        ("·　新增 GradeLimitedDirectPolicy", {"size": 11.5}),
        ("　　（继承 DirectPolicy，只覆盖 check）", {"size": 10.5, "color": MUTED}),
        ("·　check() 加可选 student 参数，策略保持无状态", {"size": 11.5}),
        ("·　RegistrationService 只多传 student（1 行）", {"size": 11.5}),
        ("·　迁移：student 加列 + activity 重建表放开 CHECK", {"size": 11.5}),
    ], spacing=1.25)

    M.card(s, 0.75, 5.05, 11.85, 1.75, top_color=RGBColor(0x1E, 0x7A, 0x4B))
    M.text(s, 1.0, 5.2, 11.3, 0.32, "为什么不写进 Service：if 分支会回来", size=12.5, bold=True,
           color=RGBColor(0x1E, 0x7A, 0x4B))
    M.text(s, 1.0, 5.55, 11.4, 1.1,
           "v1 刻意把「按类型判断」从 Service 里清掉；CR-01 用策略实现，新增第三类活动只加一个类。"
           "代价是 check() 签名演进，已在影响分析里记为技术债（后续用 RegistrationContext 收敛）。",
           size=11, color=MUTED, spacing=1.2)


def slide_cr02(prs):
    s = M.page(prs, "CHANGE · CR-02", "邮件通知：新增观察者，业务代码零改动", "13")

    M.text(s, 0.75, 1.8, 11.9, 0.4,
           "三类事件（报名通过 / 审核通过 / 拒绝）→ 站内信 + 模拟邮件；失败只留痕，不回滚报名；同一事件只发一次。",
           size=12, color=MUTED)

    cards = [
        ("失败不回滚", "邮件在事务提交后投递；通道内 try/except 吞异常返回 False，publish 也不抛。"),
        ("失败必须留痕", "先写 email_log 占位行（SENT），失败改 FAILED 并写 MailSendError 原因。"),
        ("同一事件只发一次", "event_key = sha1(学生|活动|事件|内容)，唯一索引 + INSERT OR IGNORE。"),
        ("可注入故障", "MockEmailSender 支持 fail_all / fail_to；页面用 CAMPUSEVENT_MAIL_FAIL=1 演示。"),
    ]
    for i, (title, desc) in enumerate(cards):
        col, row = i % 2, i // 2
        x = 0.75 + col * 6.05
        y = 2.35 + row * 1.65
        M.card(s, x, y, 5.8, 1.45, top_color=ACCENT if i % 2 == 0 else PRIMARY)
        M.text(s, x + 0.22, y + 0.12, 5.35, 0.3, title, size=12.5, bold=True)
        M.text(s, x + 0.22, y + 0.5, 5.4, 0.85, desc, size=10.5, color=MUTED, spacing=1.2)

    M.card(s, 0.75, 5.7, 11.85, 1.1, top_color=RGBColor(0x1E, 0x7A, 0x4B))
    M.text(s, 1.0, 5.85, 11.3, 0.85,
           "证据：/admin/emails 页面可查收件人 / 主题 / 正文 / 状态 / 时间；注入故障后报名仍成功，记录为 FAILED。",
           size=11, color=MUTED, spacing=1.2)


def slide_metrics(prs):
    s = M.page(prs, "CHANGE · METRICS", "变更后的账：3 个类、每类 ≤3 行、回归 81 条全绿", "14")
    rows = [
        ("3.7 对照指标", "baseline-v1", "change-v2"),
        ("新增类数", "—（基线）", "3（策略 1 + 通道 1 + 发送器 1）"),
        ("修改的核心业务类", "—", "3 个，各 ≤3 行"),
        ("域层代码行数", "701", "1154"),
        ("测试数量", "65", "81（+16）"),
        ("回归失败数", "0", "0"),
        ("AI 交互轮次", "11", "5"),
    ]
    _table(s, rows, 0.75, 1.9, 7.1, 3.3)
    M.card(s, 8.15, 1.9, 4.45, 4.4, top_color=ACCENT)
    M.text(s, 8.4, 2.08, 4.0, 4.1, [
        ("结论", {"size": 14, "bold": True, "color": ACCENT}),
        ("策略模式：新规则 = 1 个类", {"size": 11.5}),
        ("观察者模式：新渠道 = 1 个通道", {"size": 11.5}),
        ("Service 改动：1 行 / 0 行", {"size": 11.5}),
        ("", {"size": 8}),
        ("遗留技术债", {"size": 14, "bold": True, "color": ACCENT}),
        ("·　策略参数会继续膨胀 → RegistrationContext", {"size": 11}),
        ("·　去重两套实现 → 统一事件 ID", {"size": 11}),
        ("·　邮件同步发送 → 后续改异步", {"size": 11}),
    ], spacing=1.2)
    M.text(s, 0.75, 5.45, 11.9, 0.9,
           "教师材料的两张变更测试表（CR1-01 ~ CR2-05）逐条对应用例，结果全部通过；旧断言与新需求冲突的 1 条按需求更新并注明原因。",
           size=11, color=MUTED, spacing=1.2)


def main() -> None:
    prs = M.new_deck()
    M.slide_cover(prs)
    M.slide_overview(prs)
    M.slide_rules(prs)
    M.slide_arch(prs)
    M.slide_policy(prs)
    M.slide_observer(prs)
    M.slide_diagram(prs, "CLASS DIAGRAM", "类图：实体只带数据，规则在服务与策略里", "07",
                    BASE / "docs" / "diagrams" / "class-diagram-v1.png",
                    "实线继承 / 虚线依赖；v2 的增量见第 12—14 页")
    M.slide_diagram(prs, "SEQUENCE · REGISTER", "报名时序：四条拒绝分支 + 提交后通知", "08",
                    BASE / "docs" / "diagrams" / "seq-register.png",
                    "通知发生在 COMMIT 之后，失败不回头改状态")
    M.slide_diagram(prs, "SEQUENCE · APPROVE", "审批时序：批准时再查一次名额", "09",
                    BASE / "docs" / "diagrams" / "seq-approve.png",
                    "拒绝也要通知，且要写原因")
    M.slide_data(prs)
    M.slide_test(prs)
    slide_cr01(prs)
    slide_cr02(prs)
    slide_metrics(prs)
    M.slide_deploy(prs)
    _renumber(prs.slides[-1], "12", "15")
    M.slide_ai(prs)
    _renumber(prs.slides[-1], "13", "16")
    M.slide_end(prs)

    M.OUT = OUT
    prs.save(OUT)
    print("saved:", OUT, "slides:", len(prs.slides))


if __name__ == "__main__":
    main()
