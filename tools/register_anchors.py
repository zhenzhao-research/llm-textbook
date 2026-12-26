#!/usr/bin/env python3
"""把已核验的前沿锚点追加到 coverage/anchors/bibliography（幂等）。

输入 JSON：[{"chapter":"4.1","doc":"docs/volumes/v04/ch01.md","chapter_class":"B",
"freshness":"FAST","anchors":[{anchor fields + primary_class}]}]
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def q(s: str) -> str:
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


def coverage_block(e: dict) -> str:
    lines = [
        f'  "{e["chapter"]}":',
        '    policy: "required"',
        f'    doc: {q(e["doc"])}',
        f'    chapter_class: {q(e.get("chapter_class", "B"))}',
        f'    freshness: {q(e.get("freshness", "FAST"))}',
        '    last_verified_at: "2026-12-25"',
        f'    verified_by: {q(e.get("verified_by", "主笔执行（B2 批量补充）"))}',
    ]
    return "\n".join(lines) + "\n"


def anchor_block(e: dict) -> str:
    lines = [f'  "{e["chapter"]}":', f'    chapter_class: {q(e.get("chapter_class", "B"))}', '    anchors:']
    for a in e["anchors"]:
        for key in ("bibkey", "title", "authors", "published", "venue", "url", "retrieved_at",
                    "evidence_tier", "kind", "status", "reading", "relation", "verified_at", "verified_by"):
            lines.append(f'      - {key}: {q(a[key])}' if key == "bibkey" else f'        {key}: {q(a[key])}')
    return "\n".join(lines) + "\n"


def bib_entry(a: dict) -> str:
    authors = " and ".join(a.get("author_list") or [a["authors"]])
    year = int(a["published"][:4])
    month_idx = int(a["published"][5:7]) - 1
    eid = a["url"].rsplit("/", 1)[-1]
    primary = a.get("primary_class", "cs.CL")
    kw = "frontier, " + ", ".join(a.get("keywords", ["llm", "alignment"]))
    return f"""
@misc{{{a['bibkey']},
  author = {{{authors}}},
  title = {{{a['title']}}},
  year = {{{year}}},
  month = {MONTHS[month_idx]},
  eprint = {{{eid}}},
  archivePrefix = {{arXiv}},
  primaryClass = {{{primary}}},
  doi = {{10.48550/arXiv.{eid}}},
  url = {{{a['url']}}},
  keywords = {{{kw}}},
  note = {{arXiv preprint}}
}}
"""


def append_before_map_end(path: Path, new_text: str) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(text.rstrip("\n") + "\n" + new_text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json_file", type=Path)
    args = ap.parse_args()
    entries = json.loads(args.json_file.read_text(encoding="utf-8"))
    cov_p = ROOT / "frontier/coverage.yaml"
    anc_p = ROOT / "frontier/anchors.yaml"
    bib_p = ROOT / "papers/bibliography.bib"
    cov_t = cov_p.read_text(encoding="utf-8")
    anc_t = anc_p.read_text(encoding="utf-8")
    bib_t = bib_p.read_text(encoding="utf-8")
    cov_add, anc_add, bib_add = [], [], []
    for e in entries:
        ch = e["chapter"]
        if f'  "{ch}":' not in cov_t:
            cov_add.append(coverage_block(e))
        if f'  "{ch}":' not in anc_t:
            anc_add.append(anchor_block(e))
        for a in e["anchors"]:
            if a["bibkey"] not in bib_t:
                bib_add.append(bib_entry(a))
    if cov_add:
        append_before_map_end(cov_p, "".join(cov_add))
    if anc_add:
        append_before_map_end(anc_p, "".join(anc_add))
    if bib_add:
        append_before_map_end(bib_p, "".join(bib_add))
    print(f"coverage +{len(cov_add)}, anchors +{len(anc_add)}, bib +{len(bib_add)}")


if __name__ == "__main__":
    main()