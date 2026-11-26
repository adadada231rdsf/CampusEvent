# -*- coding: utf-8 -*-
"""刷新 V2 报告里的交付物清单：把指向 v1 文件名的引用改成 V2，并更新页数/测试数字。

    python tools/sync_report_v2_refs.py
"""
from pathlib import Path

from docx import Document

DOC = Path(r"C:\Users\alice\Desktop\web实验\CampusEvent\docs\实验二_实验报告_宋逸轩_V2.docx")

REPLACE = {
    "docs/01_需求分析_SRS.md": "docs/01_需求分析_SRS_V2.md",
    "docs/02_用例说明.md": "docs/02_用例说明_V2.md",
    "docs/03_设计模式与UML说明.md": "docs/03_设计模式与UML说明_V2.md",
    "docs/04_设计评审表.md": "docs/04_设计评审表_V2.md",
    "docs/05_测试用例与回归表.md": "docs/05_测试用例与回归表_V2.md",
    "docs/06_变更影响分析模板.md": "docs/06_变更影响分析_V2.md",
    "docs/07_项目总结.md": "docs/07_项目总结_V2.md",
    "docs/08_验收记录.md": "docs/08_验收记录_V2.md",
    "docs/实验二_实验报告_宋逸轩.docx": "docs/实验二_实验报告_宋逸轩_V2.docx",
    "docs/实验二_演示_宋逸轩.pptx": "docs/实验二_演示_宋逸轩_V2.pptx",
    "docs/test-report.xml、docs/test-summary.json": "docs/test-report-v2.xml",
    "测试原始报告": "测试原始报告（v2）",
    "演示文稿（15 页）": "演示文稿（17 页，含 CR 三页）",
    "AI_DEV_LOG.md": "AI_DEV_LOG.md（v1 11 轮 + v2 5 轮）",
}


def fix_text(text: str) -> str:
    out = text
    for old, new in REPLACE.items():
        out = out.replace(old, new)
    return out


def main() -> None:
    doc = Document(DOC)
    changed = 0

    for p in doc.paragraphs:
        if not p.runs:
            continue
        full = "".join(r.text for r in p.runs)
        new = fix_text(full)
        if new != full:
            p.runs[0].text = new
            for r in p.runs[1:]:
                r.text = ""
            changed += 1

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if not p.runs:
                        continue
                    full = "".join(r.text for r in p.runs)
                    new = fix_text(full)
                    if new != full:
                        p.runs[0].text = new
                        for r in p.runs[1:]:
                            r.text = ""
                        changed += 1

    doc.save(DOC)
    print("updated paragraphs:", changed)


if __name__ == "__main__":
    main()
