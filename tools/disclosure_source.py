#!/usr/bin/env python3
"""从单一权威源读取「生成与审阅说明」，供 Markdown 与 LaTeX 构建注入。"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTICE_PATH = ROOT / "publication" / "disclosure_block.md"


def notice_markdown() -> str:
    """返回权威声明完整 Markdown（含标题，无首尾空行）。"""
    text = NOTICE_PATH.read_text(encoding="utf-8").strip()
    if not text.startswith("# 生成与审阅说明\n"):
        raise ValueError("disclosure_block.md 必须以 '# 生成与审阅说明' 开头")
    return text


def notice_body() -> str:
    """返回权威声明的正文段落（不含标题）。"""
    lines = notice_markdown().splitlines()
    return "\n".join(lines[1:]).strip()


def latex_escape(text: str) -> str:
    table = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(table.get(ch, ch) for ch in text)


def notice_latex() -> str:
    """返回可直接放进 LaTeX 单元格的正文（保留句子连续性）。"""
    body = notice_body()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    return r"\par ".join(latex_escape(p) for p in paragraphs)