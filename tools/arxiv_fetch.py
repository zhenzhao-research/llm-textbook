#!/usr/bin/env python3
"""查询 arXiv API 并打印近 18 个月候选（用于前沿锚点初筛）。"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

NS = {"a": "http://www.w3.org/2005/Atom"}


def search(terms: str, max_results: int = 12):
    date_clause = "submittedDate:[202506250000 TO 202612252359]"
    q = f'abs:"{terms}" AND {date_clause}'
    url = ("http://export.arxiv.org/api/query?search_query="
           + urllib.parse.quote(q)
           + f"&start=0&max_results={max_results}&sortBy=relevance&sortOrder=descending")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                raw = resp.read()
            break
        except Exception as exc:  # noqa: BLE001
            if attempt == 2:
                raise
            time.sleep(3)
    root = ET.fromstring(raw)
    out = []
    for e in root.findall("a:entry", NS):
        aid_url = e.findtext("a:id", default="", namespaces=NS)
        aid = aid_url.rsplit("/abs/", 1)[-1]
        title = " ".join(e.findtext("a:title", default="", namespaces=NS).split())
        pub = e.findtext("a:published", default="", namespaces=NS)
        authors = [a.findtext("a:name", default="", namespaces=NS) for a in e.findall("a:author", NS)]
        summary = " ".join(e.findtext("a:summary", default="", namespaces=NS).split())
        cats = [c.attrib.get("term", "") for c in e.findall("a:category", NS)]
        comment = e.findtext("{http://arxiv.org/schemas/atom}comment", default="", namespaces=NS)
        out.append({"id": aid, "title": title, "published": pub, "authors": authors,
                    "summary": summary, "cats": cats, "comment": comment})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("terms")
    ap.add_argument("--n", type=int, default=12)
    args = ap.parse_args()
    for r in search(args.terms, args.n):
        print(f"{r['id']} | {r['published'][:10]} | {r['title']}")
        print(f"   {r['summary'][:240]}")


if __name__ == "__main__":
    main()