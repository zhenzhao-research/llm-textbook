#!/usr/bin/env python3
"""v2.3 前沿覆盖 lint（B0 门禁）。

检查项：
- coverage.yaml：67 章单一事实源、required/exempt 分支、FAST/STABLE 复核时效；
- anchors.yaml：required 章至少 2 条 A/B/C 锚点、至少 1 条在 12 个月窗口、
  字段齐全、status/reading/relation 合法、extension≤2、debate≤1；
- exempt 章：reason/approved_by/approved_at/revisit_on 齐全、未过期、
  FRONTIER 与章内含“本卷无强近作章：X.Y”；
- bibliography.bib：bibkey 存在、keywords 含 frontier、无占位词；
- FRONTIER.md：10 卷齐全、关键小节齐全、样章卷内容非空；
- 8.1/5.1 等 C 类章至少 1 条 C 级来源；
- 全文禁止 [待查]/TBD/待补/TODO。

用法：
  python tools/lint_frontier.py --scope baseline
  python tools/lint_frontier.py --chapter 1.3
  python tools/lint_frontier.py --scope all
"""

from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
BANNED = ("[待查]", "TBD", "待补", "TODO")
REQUIRED_ANCHOR_FIELDS = [
    "bibkey", "title", "authors", "published", "venue", "url", "retrieved_at",
    "evidence_tier", "kind", "status", "reading", "relation", "verified_at",
    "verified_by",
]
VALID_TIERS = {"A", "B", "C"}
VALID_STATUS = {"共识", "争议", "可能被推翻"}
VALID_READING = {"instructor", "extension", "debate"}
C_KINDS = {
    "official_report", "technical_report", "model_card", "system_card",
    "official_spec", "official_engineering_report", "evaluation_report",
}
VOL_SECTIONS = [
    "## 版头", "## 近 18 个月关键进展", "## 3 个争议",
    "## 2 个可能被推翻的判断", "## 观察项（未核验）", "## 豁免说明",
    "## 本卷学生延伸阅读",
]
BASELINE_EXPECTED = {
    "0.1": {"policy": "exempt", "chapter_class": "A", "freshness": "EXEMPT"},
    "1.3": {"policy": "required", "chapter_class": "A", "freshness": "STABLE"},
    "4.4": {"policy": "required", "chapter_class": "B", "freshness": "FAST"},
    "5.1": {"policy": "required", "chapter_class": "C", "freshness": "STABLE"},
    "8.1": {"policy": "required", "chapter_class": "C", "freshness": "FAST"},
}
VOL_NAMES = {
    "0": "数学与工程基础", "1": "Transformer 与注意力", "2": "预训练数据与目标",
    "3": "架构演进", "4": "后训练与强化学习", "5": "推理与部署",
    "6": "检索增强与上下文工程", "7": "Agent", "8": "评测、安全与治理",
    "9": "多模态与世界模型",
}
ALL_67 = [
    "0.1", "0.2", "0.3", "0.4", "0.5", "0.6",
    "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.7",
    "2.1", "2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8",
    "3.1", "3.2", "3.3", "3.4", "3.5", "3.6",
    "4.1", "4.2", "4.3", "4.4", "4.5", "4.6", "4.7", "4.8",
    "5.1", "5.2", "5.3", "5.4", "5.5", "5.6",
    "6.1", "6.2", "6.3", "6.4", "6.5", "6.6", "6.7",
    "7.1", "7.2", "7.3", "7.4", "7.5", "7.6",
    "8.1", "8.2", "8.3", "8.4", "8.5", "8.6", "8.7",
    "9.1", "9.2", "9.3", "9.4", "9.5", "9.6",
]


def norm_chapter(key: Any) -> str:
    if isinstance(key, float):
        return f"{key:.1f}"
    return str(key)


def parse_date(value: Any) -> date:
    if isinstance(value, date) and not isinstance(value, str):
        return value if not hasattr(value, "date") else value.date()
    return date.fromisoformat(str(value)[:10])


def months_before(d: date, months: int) -> date:
    total = d.year * 12 + (d.month - 1) - months
    y, m0 = divmod(total, 12)
    m = m0 + 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day)


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_bibtex(text: str) -> dict[str, str]:
    entries: dict[str, str] = {}
    for m in re.finditer(r"@\w+\s*\{", text):
        start = m.end() - 1
        head = re.match(r"\s*([^,\s]+)\s*,", text[start + 1:])
        if not head:
            continue
        key = head.group(1)
        depth = 0
        j = start
        while j < len(text):
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
                if depth == 0:
                    entries[key] = text[m.start():j + 1]
                    break
            j += 1
    return entries


def strip_comments(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("%"))


def volume_of(ch: str) -> str:
    return ch.split(".")[0]


def doc_path_for(ch: str, coverage: dict, root: Path) -> Path:
    # YAML keys may parse as floats; normalize lookup.
    chapters = {norm_chapter(k): v for k, v in (coverage.get("chapters") or {}).items()}
    entry = chapters.get(ch) or {}
    if entry.get("doc"):
        return root / entry["doc"]
    vol, minor = ch.split(".")
    return root / "docs" / "volumes" / f"v{int(vol):02d}" / f"ch{int(minor):02d}.md"


def run_lint(root: Path, scope: str, chapter: str | None, as_of_override: date | None) -> tuple[list[dict], dict]:
    coverage_raw = load_yaml(root / "frontier" / "coverage.yaml")
    anchors_raw = load_yaml(root / "frontier" / "anchors.yaml")
    coverage = {**coverage_raw,
                "chapters": {norm_chapter(k): v for k, v in (coverage_raw.get("chapters") or {}).items()}}
    anchors = {**anchors_raw,
               "chapters": {norm_chapter(k): v for k, v in (anchors_raw.get("chapters") or {}).items()}}
    cov_ch = coverage["chapters"]
    anc_ch = anchors["chapters"]

    as_of = as_of_override or parse_date(anchors.get("checked_at") or coverage.get("checked_at"))
    d18 = months_before(as_of, 18)
    d12 = months_before(as_of, 12)

    if chapter:
        target = [chapter]
    elif scope == "baseline":
        target = [norm_chapter(c) for c in coverage.get("baseline_scope", [])]
    else:
        target = sorted(ALL_67, key=lambda s: tuple(int(x) for x in s.split(".")))

    checks: list[dict] = []

    def add(name: str, passed: bool, detail: str = "", ch: str | None = None) -> None:
        checks.append({"chapter": ch, "name": name, "passed": bool(passed), "detail": detail})

    bib_path = root / "papers" / "bibliography.bib"
    bib_text = bib_path.read_text(encoding="utf-8") if bib_path.exists() else ""
    bib = parse_bibtex(strip_comments(bib_text))

    add("coverage_has_baseline_scope",
        set(coverage.get("baseline_scope", [])) == set(BASELINE_EXPECTED)
        and len(cov_ch) >= len(coverage.get("baseline_scope", [])),
        f"coverage entries={len(cov_ch)}, baseline_scope={coverage.get('baseline_scope')}")
    if not chapter and scope == "all":
        missing_cov = [c for c in target if c not in cov_ch]
        add("coverage_covers_all_67", not missing_cov,
            f"present={len(target) - len(missing_cov)}/{len(target)}, first_missing={missing_cov[:12]}")
        add("chapter_count_all_67", len(target) == 67, f"target={len(target)}")
    add("bib_file_exists", bib_path.exists(), str(bib_path))
    add("bib_has_entries", len(bib) >= 9, f"entries={len(bib)}")

    for ch in target:
        c = cov_ch.get(ch, {}) or {}
        a = anc_ch.get(ch, {}) or {}
        policy = c.get("policy")
        add("coverage_entry_exists", bool(c), "coverage entry present", ch)
        add("policy_required_or_exempt", policy in {"required", "exempt"}, f"policy={policy}", ch)

        if ch in BASELINE_EXPECTED:
            exp = BASELINE_EXPECTED[ch]
            ok = all(c.get(k) == exp[k] for k in exp)
            got = {k: c.get(k) for k in exp}
            add("baseline_policy_class_freshness_match", ok,
                f"expected={exp}, got={got}", ch)

        doc_path = doc_path_for(ch, coverage, root)
        doc_text = doc_path.read_text(encoding="utf-8") if doc_path.exists() else ""
        add("chapter_doc_exists", doc_path.exists(), str(doc_path.relative_to(root)) if doc_path.exists() else str(doc_path), ch)
        add("chapter_doc_has_paper_map", "论文地图（v2.3）" in doc_text, "论文地图（v2.3） heading present", ch)
        doc_banned = [t for t in BANNED if t in doc_text]
        add("chapter_doc_no_placeholders", not doc_banned, f"banned={doc_banned}", ch)

        vol = volume_of(ch)
        fr_path = root / "frontier" / f"v{int(vol):02d}_FRONTIER.md"
        fr_text = fr_path.read_text(encoding="utf-8") if fr_path.exists() else ""
        add("frontier_file_exists", fr_path.exists(), str(fr_path.relative_to(root)) if fr_path.exists() else str(fr_path), ch)
        fr_banned = [t for t in BANNED if t in fr_text]
        add("frontier_no_placeholders", not fr_banned, f"banned={fr_banned}", ch)

        lv = c.get("last_verified_at")
        if policy == "required":
            add("last_verified_at_present", bool(lv), f"last_verified_at={lv}", ch)
            if lv:
                age = (as_of - parse_date(lv)).days
                fresh = c.get("freshness")
                limit = 90 if fresh == "FAST" else 180 if fresh == "STABLE" else 10**6
                add("freshness_window", 0 <= age <= limit,
                    f"freshness={fresh}, age_days={age}, limit={limit}", ch)
            else:
                add("freshness_window", False, "last_verified_at missing", ch)

            anchors_list = a.get("anchors") or []
            add("anchors_count_ge_2", len(anchors_list) >= 2, f"count={len(anchors_list)}", ch)

            keys = [x.get("bibkey") for x in anchors_list if isinstance(x, dict)]
            add("anchor_bibkeys_unique", len(keys) == len(set(keys)) and all(keys),
                f"keys={keys}", ch)

            valid_abc = 0
            in_18 = 0
            in_12 = 0
            c_count = 0
            reading_counts = {"instructor": 0, "extension": 0, "debate": 0}
            bad_fields: list[str] = []
            bad_status: list[str] = []
            bad_reading: list[str] = []
            bad_dates: list[str] = []
            bad_relation: list[str] = []
            bad_verify: list[str] = []
            for idx, anchor in enumerate(anchors_list):
                if not isinstance(anchor, dict):
                    bad_fields.append(f"#{idx} not mapping")
                    continue
                label = anchor.get("bibkey") or f"#{idx}"
                miss = [f for f in REQUIRED_ANCHOR_FIELDS if anchor.get(f) in (None, "")]
                if miss:
                    bad_fields.append(f"{label}:{miss}")
                if anchor.get("evidence_tier") in VALID_TIERS:
                    valid_abc += 1
                if anchor.get("evidence_tier") == "C" and anchor.get("kind") in C_KINDS:
                    c_count += 1
                if anchor.get("status") not in VALID_STATUS:
                    bad_status.append(f"{label}:{anchor.get('status')}")
                if anchor.get("reading") not in VALID_READING:
                    bad_reading.append(f"{label}:{anchor.get('reading')}")
                else:
                    reading_counts[anchor["reading"]] += 1
                rel = str(anchor.get("relation") or "")
                if len(rel.strip()) < 15:
                    bad_relation.append(f"{label}:len={len(rel.strip())}")
                try:
                    pub = parse_date(anchor.get("published"))
                    if d18 <= pub <= as_of:
                        in_18 += 1
                    if d12 <= pub <= as_of:
                        in_12 += 1
                    if pub > as_of:
                        bad_dates.append(f"{label}:future published={pub}")
                except Exception as exc:  # noqa: BLE001
                    bad_dates.append(f"{label}:unparseable published ({exc})")
                try:
                    ver = parse_date(anchor.get("verified_at"))
                    if not (0 <= (as_of - ver).days <= 180):
                        bad_verify.append(f"{label}:age={(as_of - ver).days}")
                except Exception as exc:  # noqa: BLE001
                    bad_verify.append(f"{label}:unparseable verified_at ({exc})")
                bk = anchor.get("bibkey")
                if bk not in bib:
                    bad_fields.append(f"{label}:missing_bibkey")
                else:
                    kw = re.search(r"keywords\s*=\s*\{([^}]*)\}", bib[bk], re.I)
                    toks = [t.strip().lower() for t in re.split(r"[,;]", kw.group(1))] if kw else []
                    if "frontier" not in toks:
                        bad_fields.append(f"{label}:bib_without_frontier_keyword")
                    if any(t in bib[bk] for t in BANNED):
                        bad_fields.append(f"{label}:bib_placeholder")
                if bk and bk not in doc_text:
                    bad_fields.append(f"{label}:not_in_chapter_doc")

            add("anchor_fields_complete", not bad_fields, f"problems={bad_fields}", ch)
            add("anchor_evidence_tier_abc_ge_2", valid_abc >= 2, f"valid_abc={valid_abc}", ch)
            add("anchor_in_18m_window_ge_1", in_18 >= 1, f"in_18m={in_18} ({d18}..{as_of})", ch)
            add("anchor_in_12m_window_ge_1", in_12 >= 1, f"in_12m={in_12} ({d12}..{as_of})", ch)
            add("anchor_status_valid", not bad_status, f"bad={bad_status}", ch)
            add("anchor_reading_valid", not bad_reading, f"bad={bad_reading}", ch)
            add("anchor_reading_extension_le_2", reading_counts["extension"] <= 2,
                f"extension={reading_counts['extension']}", ch)
            add("anchor_reading_debate_le_1", reading_counts["debate"] <= 1,
                f"debate={reading_counts['debate']}", ch)
            add("anchor_relation_nonempty", not bad_relation, f"bad={bad_relation}", ch)
            add("anchor_dates_in_window", not bad_dates and in_18 == len(anchors_list),
                f"bad={bad_dates}, in_18={in_18}/{len(anchors_list)}", ch)
            add("anchor_verified_recent", not bad_verify, f"bad={bad_verify}", ch)
            if c.get("chapter_class") == "C":
                add("class_C_has_C_tier_source", c_count >= 1, f"C-tier count={c_count}", ch)
            anchor_ids = [f"{x.get('bibkey')}:{x.get('published')}" for x in anchors_list if isinstance(x, dict)]
            add("anchor_ledger", True, "; ".join(anchor_ids), ch)
        elif policy == "exempt":
            reason = str(c.get("exemption_reason") or "")
            add("exempt_reason_nonempty", len(reason.strip()) >= 20, f"len={len(reason.strip())}", ch)
            add("exempt_approved_by", bool(c.get("approved_by")), f"approved_by={c.get('approved_by')}", ch)
            try:
                ap = parse_date(c.get("approved_at"))
                add("exempt_approved_at", ap <= as_of, f"approved_at={ap}", ch)
            except Exception as exc:  # noqa: BLE001
                add("exempt_approved_at", False, f"bad approved_at ({exc})", ch)
            try:
                rv = parse_date(c.get("revisit_on"))
                add("exempt_revisit_not_expired", rv > as_of, f"revisit_on={rv}, as_of={as_of}", ch)
                add("exempt_revisit_le_1y", rv <= months_before(as_of, -12) and (rv - as_of).days <= 366,
                    f"days_left={(rv - as_of).days}", ch)
            except Exception as exc:  # noqa: BLE001
                add("exempt_revisit_not_expired", False, f"bad revisit_on ({exc})", ch)
            anchors_list = a.get("anchors") or []
            add("exempt_no_anchors", len(anchors_list) == 0, f"anchors={len(anchors_list)}", ch)
            phrase = f"本卷无强近作章：{ch}"
            add("exempt_phrase_in_frontier", phrase in fr_text, f"need '{phrase}'", ch)
            add("exempt_phrase_in_chapter_doc", phrase in doc_text, f"need '{phrase}'", ch)
            add("exempt_excluded_candidates_logged", len(a.get("excluded_candidates") or []) >= 1,
                f"excluded={len(a.get('excluded_candidates') or [])}", ch)
        else:
            add("unknown_policy_branch", False, f"policy={policy}", ch)

    # 10 卷 FRONTIER 文件与结构
    missing_vols = []
    missing_sections = []
    for vol in range(10):
        p = root / "frontier" / f"v{vol:02d}_FRONTIER.md"
        if not p.exists():
            missing_vols.append(p.name)
            continue
        txt = p.read_text(encoding="utf-8")
        for sec in VOL_SECTIONS:
            if sec not in txt:
                missing_sections.append(f"{p.name}:{sec}")
        for key in ("上次更新", "下次复核", "版次冻结日 F"):
            if key not in txt:
                missing_sections.append(f"{p.name}:{key}")
    add("all_10_frontier_files_exist", not missing_vols, f"missing={missing_vols}")
    add("all_volumes_have_required_sections", not missing_sections, f"missing={missing_sections}")

    # scope 相关卷的内容非空（B0 样章卷）
    scope_vols = sorted({volume_of(ch) for ch in target})
    empty_sections = []
    for vol in scope_vols:
        p = root / "frontier" / f"v{int(vol):02d}_FRONTIER.md"
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8")
        for sec in VOL_SECTIONS:
            pos = txt.find(sec)
            if pos < 0:
                continue
            rest = txt[pos + len(sec):]
            nxt = len(rest)
            for other in VOL_SECTIONS:
                j = rest.find(other)
                if j >= 0:
                    nxt = min(nxt, j)
            body = rest[:nxt].strip()
            if len(body) < 15:
                empty_sections.append(f"v{int(vol):02d}:{sec}")
    add("scope_volume_sections_nonempty", not empty_sections, f"empty={empty_sections}")

    # 全局占位词
    global_banned = []
    for p in [root / "frontier" / "anchors.yaml", root / "frontier" / "coverage.yaml",
              root / "papers" / "bibliography.bib"]:
        if p.exists():
            txt = p.read_text(encoding="utf-8")
            for t in BANNED:
                if t in txt:
                    global_banned.append(f"{p.name}:{t}")
    add("global_no_placeholders", not global_banned, f"found={global_banned}")

    passed = sum(1 for x in checks if x["passed"])
    summary = {
        "scope": chapter or scope,
        "as_of": str(as_of),
        "window_18m": [str(d18), str(as_of)],
        "window_12m": [str(d12), str(as_of)],
        "target_chapters": target,
        "checks": len(checks),
        "passed": passed,
        "failed": len(checks) - passed,
    }
    return checks, summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--scope", choices=["baseline", "all"], default="baseline")
    ap.add_argument("--chapter", default=None, help="只检查单章，如 1.3 或 0.1")
    ap.add_argument("--as-of", default=None, help="覆盖检查日期，如 2026-12-25")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    as_of = date.fromisoformat(args.as_of) if args.as_of else None
    checks, summary = run_lint(args.root.resolve(), args.scope, args.chapter, as_of)
    if args.json:
        print(json.dumps({"summary": summary, "checks": checks}, ensure_ascii=False, indent=2))
    else:
        last_ch = None
        for c in checks:
            if c["chapter"] != last_ch:
                label = c["chapter"] or "GLOBAL"
                print(f"\n== {label} ==")
                last_ch = c["chapter"]
            mark = "PASS" if c["passed"] else "FAIL"
            print(f"[{mark}] {c['name']}: {c['detail']}")
        print(f"\nSUMMARY: {summary['passed']}/{summary['checks']} checks passed; "
              f"scope={summary['scope']}, as_of={summary['as_of']}, "
              f"18m={summary['window_18m'][0]}..{summary['window_18m'][1]}")
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())