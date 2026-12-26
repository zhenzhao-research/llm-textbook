#!/usr/bin/env python3
"""B72 round_18 事实核验：重查 frontier/anchors.yaml 的 arXiv 锚点与非 arXiv 链接。

- arXiv：按 id_list 批量请求 export.arxiv.org API，核对题名 token 重合（>=0.75）与发表年月。
- 非 arXiv：请求官方 URL，记录 HTTP 状态（仅证明链接可达，不等于内容逐字核验）。
输出：review/round_18/frontier_arxiv_check.json
"""
from __future__ import annotations
import json, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
NS = {"a": "http://www.w3.org/2005/Atom"}

def toks(s):
    return set(re.findall(r"[a-z0-9]+", s.lower()))

def fetch_arxiv(ids):
    out = {}
    for i in range(0, len(ids), 40):
        batch = ids[i:i+40]
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({"id_list": ",".join(batch), "max_results": len(batch)})
        raw = None
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (textbook-factcheck)"})
                raw = urllib.request.urlopen(req, timeout=45).read()
                break
            except Exception as e:
                if attempt == 3:
                    print("arxiv batch failed", i, e)
                time.sleep(3 + attempt * 2)
        if raw is None:
            continue
        root = ET.fromstring(raw)
        for e in root.findall("a:entry", NS):
            aid_url = e.findtext("a:id", default="", namespaces=NS)
            aid = aid_url.rsplit("/abs/", 1)[-1].split("v")[0]
            out[aid] = {
                "title": " ".join(e.findtext("a:title", default="", namespaces=NS).split()),
                "published": e.findtext("a:published", default="", namespaces=NS)[:10],
                "authors": [a.findtext("a:name", default="", namespaces=NS) for a in e.findall("a:author", NS)],
            }
        time.sleep(1.2)
    return out

def check_url(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (textbook-factcheck)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return {"status": getattr(r, "status", 200), "final_url": r.geturl()}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "error": f"HTTP {e.code}"}
    except Exception as e:
        return {"status": None, "error": f"{type(e).__name__}: {e}"}

def main():
    data = yaml.safe_load((ROOT / "frontier/anchors.yaml").read_text(encoding="utf-8"))
    anchors = []
    for ch, v in data["chapters"].items():
        for a in v.get("anchors", []):
            anchors.append((ch, a))
    arxiv_ids = []
    nonarxiv = []
    for ch, a in anchors:
        m = re.search(r"arxiv\.org/(?:abs|html)/(\d{4}\.\d{4,5})", a.get("url", ""))
        if m:
            if m.group(1) not in arxiv_ids: arxiv_ids.append(m.group(1))
        else:
            nonarxiv.append((ch, a))
    print("anchors", len(anchors), "arxiv unique", len(arxiv_ids), "nonarxiv", len(nonarxiv))
    meta = fetch_arxiv(arxiv_ids)
    problems = []
    ok = 0
    for ch, a in anchors:
        m = re.search(r"arxiv\.org/(?:abs|html)/(\d{4}\.\d{4,5})", a.get("url", ""))
        if not m:
            continue
        aid = m.group(1)
        rec = meta.get(aid)
        if not rec:
            problems.append({"chapter": ch, "bibkey": a.get("bibkey"), "arxiv": aid, "status": "not_found", "book_title": a.get("title")})
            continue
        ta, tb = toks(a.get("title", "")), toks(rec["title"])
        overlap = len(ta & tb) / max(1, len(ta))
        ym_ok = str(a.get("published", ""))[:7] == rec["published"][:7]
        ok_flag = overlap >= 0.75 and ym_ok
        if ok_flag: ok += 1
        else:
            problems.append({"chapter": ch, "bibkey": a.get("bibkey"), "arxiv": aid, "status": "mismatch",
                             "book_title": a.get("title"), "api_title": rec["title"], "api_published": rec["published"],
                             "title_overlap": round(overlap, 3), "year_month_match": ym_ok})
    nonarxiv_results = []
    for ch, a in nonarxiv:
        r = check_url(a.get("url", ""))
        rec = {"chapter": ch, "bibkey": a.get("bibkey"), "book_title": a.get("title"), "url": a.get("url"), **r}
        nonarxiv_results.append(rec)
    payload = {
        "checked_at": date.today().isoformat(),
        "rows": len(anchors),
        "arxiv_entries": sum(1 for ch,a in anchors if 'arxiv.org' in a.get('url','')),
        "unique_ids": len(arxiv_ids),
        "fetched": len(meta),
        "arxiv_ok": ok,
        "arxiv_issues": problems,
        "nonarxiv": nonarxiv_results,
        "meta": meta,
    }
    out = ROOT / "review/round_18/frontier_arxiv_check.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"arxiv_ok={ok}/{len(anchors)-len(nonarxiv)} issues={len(problems)} nonarxiv={[(x['bibkey'], x['status']) for x in nonarxiv_results]}")
    for p in problems[:10]: print("ISSUE", p)

if __name__ == "__main__":
    main()
