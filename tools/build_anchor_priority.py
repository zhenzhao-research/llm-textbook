#!/usr/bin/env python3
"""按章生成剩余 CPU 候选锚点的优先级表（B52）。

输入：outputs/vApp/anchor_verification_levels.json（先运行 tools/build_anchor_levels.py）
输出：outputs/vApp/anchor_priority.json + frontier/ANCHOR_PRIORITY.md

规则（透明、可重算，不含主观“重要性”打分）：
- P2：候选属于服务/立场类论文（`zhou2026servingoptim`），机制探针收益低，先人工复核是否保留。
- P0：该章尚无任何锚点进 Lab（覆盖缺口最大）。
- P1：其余仍有 1 条 CPU 候选、且该章已有 1 条锚点进 Lab 的章节。
"""
from __future__ import annotations

import json
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from llmbook.utils.jsonio import write_json

IN_JSON = ROOT / "outputs/vApp/anchor_verification_levels.json"
OUT_JSON = ROOT / "outputs/vApp/anchor_priority.json"
OUT_MD = ROOT / "frontier/ANCHOR_PRIORITY.md"

P2_SPECIAL = {"zhou2026servingoptim"}
PRIORITY_MEANING = {
    "P0": "该章尚无锚点进 Lab：优先补第一条机制探针，消除整章空白。",
    "P1": "该章已有 1 条锚点进 Lab、剩 1 条 CPU 候选：按章顺序继续补齐。",
    "P2": "服务/立场类候选：机制切面间接，先复核是否保留在 CPU 候选池。",
}


def main() -> dict[str, Any]:
    levels = json.loads(IN_JSON.read_text(encoding="utf-8"))
    chapters = {c["chapter"]: c for c in levels["chapters"]}
    by_chapter: "OrderedDict[str, list[dict[str, Any]]]" = OrderedDict()
    for r in levels["anchors"]:
        if r.get("triage_category") != "cpu_probe_candidate":
            continue
        by_chapter.setdefault(r["chapter"], []).append(r)

    chapter_rows = []
    candidate_rows = []
    for ch in sorted(by_chapter, key=lambda x: tuple(int(p) for p in x.split("."))):
        cands = by_chapter[ch]
        ch_info = chapters[ch]
        for r in cands:
            if r["anchor_id"] in P2_SPECIAL:
                pri = "P2"
            elif ch_info["n_probed"] == 0:
                pri = "P0"
            else:
                pri = "P1"
            row = {
                "priority": pri,
                "chapter": ch,
                "anchor_id": r["anchor_id"],
                "title": r["title"],
                "chapter_n_anchors": ch_info["n_anchors"],
                "chapter_n_probed": ch_info["n_probed"],
                "reason": PRIORITY_MEANING[pri],
            }
            candidate_rows.append(row)
        pri_set = sorted({x["priority"] for x in candidate_rows if x["chapter"] == ch})
        chapter_rows.append({
            "chapter": ch,
            "n_anchors": ch_info["n_anchors"],
            "n_probed": ch_info["n_probed"],
            "n_remaining_cpu": len(cands),
            "candidate_ids": [r["anchor_id"] for r in cands],
            "priority": pri_set[0] if len(pri_set) == 1 else "/".join(pri_set),
        })

    counts = {p: sum(1 for r in candidate_rows if r["priority"] == p) for p in ("P0", "P1", "P2")}
    data = {
        "schema": "llmbook.anchor_priority.v1",
        "checked_at": "2026-12-25",
        "source": "outputs/vApp/anchor_verification_levels.json",
        "n_remaining_cpu_rows": len(candidate_rows),
        "n_chapters_with_remaining_cpu": len(by_chapter),
        "priority_counts": counts,
        "rules": PRIORITY_MEANING,
        "chapters": chapter_rows,
        "candidates": candidate_rows,
        "note": ("B52 后剩余 CPU 候选按章优先级表；P0/P1/P2 只由“该章是否已有锚点进 Lab”"
                 "和少量服务/立场类例外机械推导，不表示论文重要性或已完成验证。"),
    }
    write_json(OUT_JSON, data)

    lines = [
        "# 剩余 CPU 候选锚点按章优先级表（B52）",
        "",
        f"> 对象：B52 后仍未进 Lab 的 {len(candidate_rows)} 行 CPU 候选（{len(by_chapter)} 章）。"
        "优先级只按覆盖缺口机械划分，不代表论文质量或重要性。",
        "",
        "## 1. 规则与统计",
        "",
        "| 优先级 | 含义 | 条数 |",
        "|---|---|---:|",
    ]
    for p in ("P0", "P1", "P2"):
        lines.append(f"| {p} | {PRIORITY_MEANING[p]} | {counts[p]} |")
    lines += [
        "",
        "## 2. 按章优先级",
        "",
        "| 优先级 | 章 | 锚点数 | 已进 Lab | 剩余 CPU 候选 | 候选 ID |",
        "|---|---|---:|---:|---:|---|",
    ]
    if not chapter_rows:
        lines.append("| — | — | — | — | — | 无剩余 CPU 候选 |")
    for r in chapter_rows:
        ids = "、".join(f"`{x}`" for x in r["candidate_ids"])
        lines.append(
            f"| {r['priority']} | {r['chapter']} | {r['n_anchors']} | {r['n_probed']} | {r['n_remaining_cpu']} | {ids} |"
        )
    lines += [
        "",
        "## 3. 候选明细",
        "",
        "| 优先级 | 章 | 锚点 ID | 标题 |",
        "|---|---|---|---|",
    ]
    if not candidate_rows:
        tc = levels["triage_counts"]
        lines.append(
            f"| — | — | — | B52 后已补完全部 CPU 候选；剩余 {levels['n_literature_anchors']} 条文献锚点为 "
            f"{tc.get('needs_domain_data', 0)} 领域数据 + {tc.get('needs_hardware_or_cluster', 0)} 硬件/集群 + "
            f"{tc.get('survey_or_position', 0)} 综述/立场，按用户口径不计入 CPU 指标 |"
        )
    for r in candidate_rows:
        title = r["title"].replace("|", "\\|")
        lines.append(f"| {r['priority']} | {r['chapter']} | `{r['anchor_id']}` | {title} |")
    lines += ["", "规则与机器可读明细见 `outputs/vApp/anchor_priority.json`。", ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    print(f"anchor priority: chapters={len(by_chapter)} candidates={len(candidate_rows)} counts={counts}")
    return data


if __name__ == "__main__":
    main()
