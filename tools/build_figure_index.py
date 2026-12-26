#!/usr/bin/env python3
"""生成 docs/figures_index.md：把仓库 76 张 SVG 全部以 alt+图注列出（含 5 张项目/公开数据图）。"""
from __future__ import annotations

import glob
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import embed_figures as ef  # noqa: E402


def main() -> None:
    svgs = sorted(Path(p) for p in glob.glob(str(ROOT / "plots/*.svg")))
    # 章内已嵌入的图
    embedded: set[str] = set()
    for p in ef.chapter_files():
        embedded |= set(ef.FIG_RE.findall(p.read_text(encoding="utf-8")))
    lines = [
        "# 全书图索引（76 张 SVG）",
        "",
        "> 由 `python tools/build_figure_index.py` 生成；每张图含 alt 与图注；章内已嵌入 71 张，另有 5 张项目/公开数据图在此统一索引。",
        "",
    ]
    for p in svgs:
        stem = p.stem
        lab = ef.label_for(stem)
        tag = "章内已嵌入" if stem in embedded else "项目/公开数据图"
        lines += [f"## {stem}（{tag}）", "", f"![图 {stem} {lab}](../plots/{stem}.svg)", "",
                  f"*图 {stem}　{lab}。文件：`plots/{stem}.svg`。{ef.reading_for(stem)}*", ""]
    (ROOT / "docs/figures_index.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote docs/figures_index.md", len(svgs), "svgs; embedded", len(embedded))


if __name__ == "__main__":
    main()
