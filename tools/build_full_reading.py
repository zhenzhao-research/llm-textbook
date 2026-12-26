#!/usr/bin/env python3
"""生成 book/大模型教科书_v2.3_全本阅读版.md（B72，B71 全本的语言与排版修订版）。

包含：前置阅读指南、67 章正文、B64 薄弱章自测详解、B65 扩面自测详解、B66 错题回炉自测详解、B67 薄弱章错题回炉自测详解、B68 薄弱章错题回炉自测详解、B69 薄弱章错题回炉自测详解、B70 薄弱章错题回炉自测详解、B71 薄弱章错题回炉自测详解、附录 A–J、教师用书、章节契约。
图片路径从章内相对路径改写为上级目录可打开的 `大模型教科书_B0/plots/...`。
运行：python tools/build_full_reading.py
"""
from __future__ import annotations

import glob
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "book" / "大模型教科书_v2.3_全本阅读版.md"
sys.path.insert(0, str(ROOT / "tools"))
import build_appendices as ba  # noqa: E402

VOL_NAMES = {
    0: "第 0 卷 数学与工程基础",
    1: "第 1 卷 语言模型与训练",
    2: "第 2 卷 数据、优化与缩放",
    3: "第 3 卷 架构与效率",
    4: "第 4 卷 后训练与对齐",
    5: "第 5 卷 推理系统",
    6: "第 6 卷 RAG 与 Agent",
    7: "第 7 卷 多模态",
    8: "第 8 卷 评测、可解释与安全",
    9: "第 9 卷 领域方法与前沿",
}

APPENDICES = [
    "A_symbols_glossary.md", "B_paper_map.md", "C_diagnostic_test.md",
    "D_exercise_answers.md", "E_troubleshooting.md", "F_templates.md",
    "G_engineering_schedule.md", "H1_rl_prelim.md", "H2_stats_prelim.md",
    "I_cross_chapter_problems.md", "J_lab_boundary_questions.md",
]


def rewrite_images(s: str) -> str:
    s = s.replace("(../../../plots/", "(../plots/")
    s = s.replace("(../../plots/", "(../plots/")
    s = s.replace("<!-- auto-figures:start -->\n", "").replace("<!-- auto-figures:end -->\n", "")
    return s


def main() -> None:
    chapters = ba.chapter_docs()
    lines = [
        "# 大模型教科书（v2.3-B72）全本阅读版",
        "",
        "> 合并自仓库 `docs/`：前言与阅读指南、67 章正文（62 章正式稿 + 5 份样章）、B64 薄弱章自测详解、B65 扩面自测详解、B66 错题回炉自测详解、B67 薄弱章错题回炉自测详解、B68 薄弱章错题回炉自测详解、B69 薄弱章错题回炉自测详解、B70 薄弱章错题回炉自测详解、B71 薄弱章错题回炉自测详解、附录 A–J、教师用书、章节契约。生成时间：2026-12-26（B72）。",
        "> 代码、Lab、JSON 与门禁在仓库根目录；本文件按顺序连续阅读；图片位于 `plots/`（链接写作 `../plots/`）。",
        "",
        "## 总目录",
        "",
    ]
    idx = 0
    for vol in range(10):
        lines += [f"**{VOL_NAMES[vol]}**", ""]
        for cid, path in chapters.items():
            if int(cid.split(".")[0]) != vol:
                continue
            idx += 1
            title = re.search(r"^#\s+(.+)$", path.read_text(encoding="utf-8"), flags=re.M).group(1)
            lines.append(f"{idx}. {title}")
        lines.append("")
    for label, rel in [
        ("**B64 补充练习册**", "docs/B64_weak_chapter_workbook.md"),
        ("**B65 扩面练习册**", "docs/B65_weak_chapter_workbook_2.md"),
        ("**B66 错题回炉练习册**", "docs/B66_weak_chapter_workbook_3.md"),
        ("**B67 薄弱章错题回炉练习册**", "docs/B67_weak_chapter_workbook_4.md"),
        ("**B68 薄弱章错题回炉练习册**", "docs/B68_weak_chapter_workbook_5.md"),
        ("**B69 薄弱章错题回炉练习册**", "docs/B69_weak_chapter_workbook_6.md"),
        ("**B70 薄弱章错题回炉练习册**", "docs/B70_weak_chapter_workbook_7.md"),
        ("**B71 薄弱章错题回炉练习册**", "docs/B71_weak_chapter_workbook_8.md"),
    ]:
        wb = ROOT / rel
        wb_h = re.search(r"^#\s+(.+)$", wb.read_text(encoding="utf-8"), flags=re.M).group(1)
        idx += 1
        lines += [label, "", f"{idx}. {wb_h}", ""]
    lines += ["**附录与教师材料**", ""]
    for name in APPENDICES:
        p = ROOT / "docs/appendices" / name
        h = re.search(r"^#\s+(.+)$", p.read_text(encoding="utf-8"), flags=re.M).group(1)
        idx += 1
        lines.append(f"{idx}. {h}")
    for p in [ROOT / "docs/teacher_guide.md", ROOT / "docs/chapter_contracts.md", ROOT / "docs/figures_index.md"]:
        h = re.search(r"^#\s+(.+)$", p.read_text(encoding="utf-8"), flags=re.M).group(1)
        idx += 1
        lines.append(f"{idx}. {h}")
    lines += ["", "---", ""]

    def add_doc(p: Path, heading: str | None = None) -> None:
        text = rewrite_images(p.read_text(encoding="utf-8").strip())
        if heading:
            text = re.sub(r"^#\s+.+$", f"# {heading}", text, count=1, flags=re.M)
        lines.extend([text, "", "---", ""])

    add_doc(ROOT / "docs/00_front_matter.md")
    for cid, path in chapters.items():
        add_doc(path)
    add_doc(ROOT / "docs/B64_weak_chapter_workbook.md")
    add_doc(ROOT / "docs/B65_weak_chapter_workbook_2.md")
    add_doc(ROOT / "docs/B66_weak_chapter_workbook_3.md")
    add_doc(ROOT / "docs/B67_weak_chapter_workbook_4.md")
    add_doc(ROOT / "docs/B68_weak_chapter_workbook_5.md")
    add_doc(ROOT / "docs/B69_weak_chapter_workbook_6.md")
    add_doc(ROOT / "docs/B70_weak_chapter_workbook_7.md")
    add_doc(ROOT / "docs/B71_weak_chapter_workbook_8.md")
    for name in APPENDICES:
        add_doc(ROOT / "docs/appendices" / name)
    add_doc(ROOT / "docs/teacher_guide.md")
    add_doc(ROOT / "docs/chapter_contracts.md")
    add_doc(ROOT / "docs/figures_index.md")

    out_text = "\n".join(lines).rstrip() + "\n"
    OUT.write_text(out_text, encoding="utf-8")
    h = hashlib.sha256(out_text.encode("utf-8")).hexdigest()
    print(f"wrote {OUT} ({len(out_text)} bytes, {len(out_text.splitlines())} lines, sha256={h})")


if __name__ == "__main__":
    main()
