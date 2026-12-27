#!/usr/bin/env python3
"""章节篇幅审计：统计中文字符数，检查全库 ≥8,000 与两条编辑红线。

红线（LongPIBench 提示注入试点 落地）：
- 3.5 `docs/volumes/v03/ch05.md` ≤ 9,000 中文字符（防继续膨胀；领域数据试点 时 8,990，余量 10）；
- 4.7 `docs/volumes/v04/ch07.md` ≥ 8,000 中文字符（防删改掉到目标线下；领域数据试点 时 8,016，余量 16）。
"""
from __future__ import annotations
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = 8000
SPECIAL_MAX = {"docs/volumes/v03/ch05.md": 9000}
SPECIAL_MIN = {"docs/volumes/v04/ch07.md": 8000}

def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))

def main() -> int:
    files = sorted((ROOT / "docs/volumes").glob("v*/ch*.md")) + sorted((ROOT / "docs/samples").glob("*.md"))
    rows = [(cjk(p.read_text(encoding="utf-8")), p.relative_to(ROOT).as_posix()) for p in files]
    below = [(c, rel) for c, rel in rows if c < TARGET]
    print(f"chapters={len(rows)} target={TARGET} reached={len(rows)-len(below)} below={len(below)}")
    for c, rel in rows:
        if c >= TARGET:
            print(f"[OK] {c:5d} {rel}")
    print("--- below target (top 12 shortest) ---")
    for c, rel in sorted(below)[:12]:
        print(f"[LOW] {c:5d} {rel}")
    by_rel = {rel: c for c, rel in rows}
    special_ok = True
    print("--- special red lines ---")
    for rel, cap in SPECIAL_MAX.items():
        c = by_rel.get(rel)
        ok = c is not None and c <= cap
        special_ok &= ok
        print(f"[{'PASS' if ok else 'FAIL'}] {rel} <= {cap}: {c} (margin {None if c is None else cap - c})")
    for rel, floor in SPECIAL_MIN.items():
        c = by_rel.get(rel)
        ok = c is not None and c >= floor
        special_ok &= ok
        print(f"[{'PASS' if ok else 'FAIL'}] {rel} >= {floor}: {c} (margin {None if c is None else c - floor})")
    print(f"SPECIAL: {'PASS' if special_ok else 'FAIL'}; below_target={len(below)}")
    return 0 if not below and special_ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
