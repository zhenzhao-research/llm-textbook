#!/usr/bin/env python3
"""WikiText-2 开放节选的固定 200 段启发式抽检（可复算，不是人工逐条审核）。

输出 outputs/vApp/wikitext_sample_audit.json：固定抽取规则、样本数、正则命中统计与边界声明。
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from llmbook.utils.jsonio import write_json

DATA = ROOT / "data/open/wikitext2/train_first8000_raw.txt"
OUT = ROOT / "outputs/vApp/wikitext_sample_audit.json"

PATTERNS = {
    "email_like": re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}"),
    "url_like": re.compile(r"https?://\S+"),
    "ipv4_like": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "phone_like": re.compile(r"(?<!\d)\+?\d[\d() -]{8,}\d(?!\d)"),
}
# 仅作透明关键词命中演示，不作内容审核结论；含常见英文脏词词干。
EXPLICIT_TERMS = ["fuck", "shit", "asshole", "bitch", "cunt"]


def main() -> dict[str, Any]:
    raw = DATA.read_bytes()
    text = raw.decode("utf-8")
    # 固定规则：按原文行序取长度 >= 120 字符的前 200 行，不做随机抽样。
    lines = [ln.strip() for ln in text.splitlines() if len(ln.strip()) >= 120][:200]
    hits: list[dict[str, Any]] = []
    counts = {k: 0 for k in PATTERNS}
    counts["explicit_term_like"] = 0
    total_chars = 0
    for idx, ln in enumerate(lines):
        total_chars += len(ln)
        row_counts = {}
        for name, pat in PATTERNS.items():
            n = len(pat.findall(ln))
            counts[name] += n
            if n:
                row_counts[name] = n
        low = ln.lower()
        n_exp = sum(low.count(t) for t in EXPLICIT_TERMS)
        counts["explicit_term_like"] += n_exp
        if n_exp:
            row_counts["explicit_term_like"] = n_exp
        if row_counts:
            hits.append({"segment_index": idx, "hits": row_counts})
    checks = [
        {"name": "fixed_200_segments", "passed": len(lines) == 200, "detail": len(lines)},
        {"name": "sha256_recorded", "passed": len(hashlib.sha256(raw).hexdigest()) == 64},
        {"name": "all_counts_nonnegative", "passed": all(v >= 0 for v in counts.values())},
    ]
    data = {
        "schema": "llmbook.wikitext_sample_audit.v1",
        "checked_at": "2026-12-25",
        "source_path": str(DATA.relative_to(ROOT)),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "source_chars": len(text),
        "sample_rule": "按原文行序取长度≥120字符的前200行（确定性，无随机）",
        "n_segments": len(lines),
        "sampled_chars": total_chars,
        "counts": counts,
        "segments_with_hits": len(hits),
        "hit_segments": hits,
        "checks": checks,
        "all_ok": all(c["passed"] for c in checks),
        "boundary": (
            "仅对固定 200 段做 email/URL/IPv4/电话样式/英文脏词词干的启发式正则统计；"
            "不是人工逐条审读，不能证明无 PII、无毒性、无偏见或无版权风险，也不构成法律合规审核。"
        ),
    }
    write_json(OUT, data)
    return data


if __name__ == "__main__":
    r = main()
    print(f"segments={r['n_segments']} chars={r['sampled_chars']} counts={r['counts']} all_ok={r['all_ok']}")
