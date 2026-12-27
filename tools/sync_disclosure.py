#!/usr/bin/env python3
"""把 publication/disclosure_block.md 同步进带标记的 Markdown 载体。

用法：
  python3 tools/sync_disclosure.py          # 写入
  python3 tools/sync_disclosure.py --check  # 只核对
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from disclosure_source import notice_markdown  # noqa: E402

START = "<!-- disclosure:start -->"
END = "<!-- disclosure:end -->"

TARGETS = [
    ROOT / "README.md",
    ROOT / "book" / "README.md",
    ROOT / "docs" / "EDITION_E1_20261227.md",
]


def synced_text(text: str, rel: str) -> str:
    if START not in text or END not in text:
        raise ValueError(f"{rel}: 缺少 disclosure 标记")
    block = f"{START}\n{notice_markdown()}\n{END}"
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), flags=re.S)
    if len(pattern.findall(text)) != 1:
        raise ValueError(f"{rel}: disclosure 标记必须恰好一组")
    return pattern.sub(lambda _: block, text, count=1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    changed = 0
    for path in TARGETS:
        rel = path.relative_to(ROOT).as_posix()
        old = path.read_text(encoding="utf-8")
        new = synced_text(old, rel)
        if new != old:
            changed += 1
            if not args.check:
                path.write_text(new, encoding="utf-8")
            else:
                print(f"OUT OF SYNC: {rel}")
        else:
            print(f"OK: {rel}")
    if args.check and changed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())