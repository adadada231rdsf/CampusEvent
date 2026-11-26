# -*- coding: utf-8 -*-
"""生成 v2 增量设计图（CR-01 / CR-02 改了什么）。

    C:\\Users\\alice\\anaconda3\\python.exe tools\\diagram_v2.py
输出：docs/diagrams/class-diagram-v2-delta.png
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
matplotlib.rcParams["axes.unicode_minus"] = False

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "docs" / "diagrams" / "class-diagram-v2-delta.png"

INK = "#22303C"
BLUE = "#1F5FA8"
GREEN = "#1E7A4B"
ORANGE = "#B4651B"
GREY = "#8A94A0"
FILL = "#F7F9FC"
FILL_NEW = "#F0FAF4"


def box(ax, x, y, w, h, title, lines, color=INK, fill=FILL, stereo="", dashed=False, fs=7.9):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=color,
                           linewidth=1.5, linestyle="--" if dashed else "-", zorder=3))
    ax.text(x + w / 2, y + h - 0.13, title, ha="center", va="top", fontsize=8.9,
            color=color, weight="bold", zorder=4)
    if stereo:
        ax.text(x + w / 2, y + h - 0.34, stereo, ha="center", va="top", fontsize=7.2,
                color=GREY, style="italic", zorder=4)
    ty = y + h - (0.50 if stereo else 0.36)
    for line in lines:
        ax.text(x + 0.10, ty, line, ha="left", va="top", fontsize=fs, color=INK, zorder=4)
        ty -= 0.205


def arrow(ax, p1, p2, label="", color=INK, ls="-", fs=7.0, dy=0.06):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11,
                                 color=color, linewidth=1.2, linestyle=ls, zorder=2,
                                 shrinkA=2, shrinkB=2))
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + dy
        ax.text(mx, my, label, ha="center", va="bottom", fontsize=fs, color=color,
                zorder=5, bbox=dict(boxstyle="round,pad=0.10", fc="white", ec="none", alpha=0.92))


def main() -> None:
    fig, ax = plt.subplots(figsize=(13.2, 8.4))
    ax.set_xlim(0, 13.2)
    ax.set_ylim(0, 8.4)
    ax.axis("off")
    ax.set_title("CampusEvent v2 增量设计（CR-01 年级限定 · CR-02 邮件通知）",
                 fontsize=13.0, color=INK, pad=10, weight="bold")

    # ---------------- CR-01：策略侧 ----------------
    box(ax, 0.35, 5.35, 2.55, 1.85, "RegistrationPolicy",
        ["+ decide(seats_left)  «abstract»",
         "+ requires_approval()  «abstract»",
         "+ check(seats_left,",
         "        capacity, student=None)",
         "// v2：新增 student 形参"], color=BLUE, stereo="«abstract»")

    box(ax, 3.25, 6.05, 2.20, 1.15, "DirectPolicy",
        ["code = \"DIRECT\"", "+ decide → 已通过"], color=BLUE)
    box(ax, 3.25, 4.75, 2.20, 1.15, "ApprovalPolicy",
        ["code = \"APPROVAL\"", "+ decide → 待审核"], color=BLUE)

    box(ax, 6.05, 5.75, 2.85, 1.55, "GradeLimitedDirectPolicy",
        ["code = \"GRADE_LIMITED\"",
         "+ check() 覆盖：先查名额，",
         "  再校验 grade ∈ {2,3}",
         "  否则 GRADE_NOT_ALLOWED"], color=GREEN, fill=FILL_NEW)

    box(ax, 9.55, 5.70, 3.30, 1.65, "RegistrationService",
        ["+ register(aid, sid)",
         "  policy.check(..., student=st)",
         "// 事务 / 重复报名 / 开始时间",
         "// 核心流程没有改动"], color=GREY, dashed=True, fill="#FAFAFA")

    arrow(ax, (2.90, 6.30), (3.25, 6.55), "extends", dy=-0.22)
    arrow(ax, (2.90, 5.80), (3.25, 5.30), "extends", dy=-0.22)
    arrow(ax, (5.45, 6.55), (6.05, 6.55), "extends", color=GREEN, dy=-0.22)
    arrow(ax, (8.90, 6.05), (9.55, 5.90), "仅 1 行", color=ORANGE, dy=-0.30)

    # ---------------- CR-01：学生字段 ----------------
    box(ax, 0.35, 3.05, 2.55, 1.55, "Student",
        ["+ student_id / name",
         "+ grade: int = 1  «v2»",
         "+ email: str = \"\"  «v2»"], color=GREEN, fill=FILL_NEW)
    # Student 的新字段被策略（grade）与邮件通道（email）读取，见下方说明

    # ---------------- CR-02：通知侧 ----------------
    box(ax, 3.25, 2.55, 2.55, 1.60, "INotificationChannel",
        ["+ deliver(conn, message)",
         "  «abstract»"], color=BLUE, stereo="«abstract»")

    box(ax, 6.25, 3.05, 2.30, 0.95, "InboxChannel", ["name = \"inbox\""], color=BLUE)
    box(ax, 6.25, 1.75, 2.30, 0.95, "AuditChannel", ["name = \"audit\""], color=BLUE)

    box(ax, 9.55, 2.75, 3.30, 2.55, "EmailChannel  «v2»",
        ["name = \"email\"",
         "+ deliver()：仅处理",
         "  报名通过 / 审核通过 / 拒绝",
         "  event_key = sha1(学生|活动|",
         "                    事件|内容)",
         "  先写 email_log 再发送",
         "  失败 → FAILED + 原因"], color=GREEN, fill=FILL_NEW)

    arrow(ax, (5.80, 3.60), (6.25, 3.60), "implements")
    arrow(ax, (5.80, 3.10), (6.25, 2.30), "implements")
    arrow(ax, (6.00, 3.95), (9.55, 4.55), "implements", color=GREEN)

    box(ax, 9.55, 1.75, 3.30, 0.75, "MockEmailSender  «v2»",
        ["send(to, subject, body)，可注入失败"], color=GREEN, fill=FILL_NEW, fs=7.6)
    arrow(ax, (11.20, 2.75), (11.20, 2.50), "依赖", color=GREEN, ls="--", dy=0.0)

    box(ax, 6.25, 0.45, 2.55, 0.85, "email_log 表  «v2»",
        ["recipient / subject / body /",
         "status / created_at + 唯一 event_key"], color=GREEN, fill=FILL_NEW, fs=7.2)
    arrow(ax, (9.55, 3.05), (8.80, 1.30), "写入", color=GREEN, ls="--", dy=0.02)

    ax.text(0.35, 0.35,
            "图例：绿色 = v2 新增；蓝色 = v1 已有；灰色虚线框 = 核心流程未改，仅调用参数变化",
            fontsize=8.0, color=GREY)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=200, bbox_inches="tight", facecolor="white")
    print("saved", OUT)


if __name__ == "__main__":
    main()
