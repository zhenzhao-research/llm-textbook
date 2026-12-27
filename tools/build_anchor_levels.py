#!/usr/bin/env python3
"""锚点可验证等级与分诊台账：合并前沿/公开数据/开源模型实验探针，并对未进 Lab 的文献锚点逐条分诊。"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from llmbook.utils.jsonio import write_json

ANCHORS = ROOT / "frontier/anchors.yaml"
TRIAGE = ROOT / "frontier/anchor_triage.yaml"
PROBE_SOURCES = [
    ROOT / "outputs/vApp/anchor_probes_1.json",
    ROOT / "outputs/vApp/anchor_probes_2.json",
    ROOT / "outputs/vApp/anchor_probes_3.json",
    ROOT / "outputs/vApp/anchor_probes_4.json",
    ROOT / "outputs/vApp/anchor_probes_5.json",
    ROOT / "outputs/vApp/anchor_probes_6.json",
    ROOT / "outputs/vApp/domain_data_pilots.json",
    ROOT / "outputs/vApp/longpibench_pilot.json",
    ROOT / "outputs/vApp/leaderboards_pilot.json",
    ROOT / "outputs/vApp/compression_pilot.json",
    ROOT / "outputs/vApp/sae_steering_pilot.json",
    ROOT / "outputs/vApp/paraphrase_robustness.json",
]
SRC_LABELS = {"anchor_probes_1.json": "前沿锚点探针 I",
              "anchor_probes_2.json": "前沿锚点探针 II",
              "anchor_probes_3.json": "前沿锚点探针 III",
              "anchor_probes_4.json": "前沿锚点探针 IV",
              "anchor_probes_5.json": "前沿锚点探针 V",
              "anchor_probes_6.json": "前沿锚点探针 VI",
              "domain_data_pilots.json": "领域数据试点",
              "longpibench_pilot.json": "LongPIBench 提示注入试点",
              "leaderboards_pilot.json": "CODS 榜单预测效度试点",
              "compression_pilot.json": "SmolLM2-135M 压缩交互试点",
              "sae_steering_pilot.json": "tiny-SAE steering 试点",
              "paraphrase_robustness.json": "HC3 改写攻击鲁棒性试点"}

OUT_JSON = ROOT / "outputs/vApp/anchor_verification_levels.json"
OUT_MD = ROOT / "frontier/ANCHOR_LEVELS.md"
OUT_TRIAGE_MD = ROOT / "frontier/ANCHOR_TRIAGE.md"
OUT_DOMAIN_MD = ROOT / "frontier/DOMAIN_DATA_TRIAGE.md"
DOMAIN_TRIAGE = ROOT / "frontier/domain_data_triage.yaml"


def _short(text: str, n: int = 110) -> str:
    text = (text or "").replace("|", "\\|").replace("\n", " ")
    return text if len(text) <= n else text[: n - 1] + "…"


_BOUNDARY_LABELS = {
    "广度证据复核": "统一口径", "复现审计": "统一口径",
    "领域数据试点": "领域数据试点", "LongPIBench 提示注入试点": "LongPIBench 提示注入试点",
    "CODS 榜单预测效度试点": "CODS 榜单预测效度试点", "SmolLM2-135M 压缩交互试点": "SmolLM2-135M 压缩交互试点",
    "压缩稳定性实验": "压缩稳定性实验", "tiny-SAE steering 试点": "tiny-SAE steering 试点",
    "HC3 改写攻击鲁棒性试点": "HC3 改写攻击鲁棒性试点", "改写协议复核": "改写协议复核",
    "T5 三 seed 稳定性复核": "T5 三 seed 稳定性复核", "Qwen 三 seed 稳定性复核": "Qwen 三 seed 稳定性复核",
}


def _clean_boundary(text: str) -> str:
    import re
    text = text or ""
    for k, v in _BOUNDARY_LABELS.items():
        text = re.sub(rf"\b{k}\b", v, text)
    text = text.replace("统一口径 口径", "统一口径").replace("按统一口径", "按统一口径")
    return text



def main() -> dict[str, Any]:
    anchors_doc = yaml.safe_load(ANCHORS.read_text(encoding="utf-8"))
    triage_doc = yaml.safe_load(TRIAGE.read_text(encoding="utf-8"))
    triage_categories: dict[str, Any] = triage_doc["categories"]
    triage_map: dict[str, dict[str, str]] = triage_doc["anchors"]
    domain_doc = yaml.safe_load(DOMAIN_TRIAGE.read_text(encoding="utf-8"))
    domain_tiers: dict[str, Any] = domain_doc["tiers"]
    domain_map: dict[str, dict[str, str]] = domain_doc["anchors"]

    probes: dict[str, dict[str, Any]] = {}
    probe_source: dict[str, str] = {}
    src_counts: Counter = Counter()
    for src in PROBE_SOURCES:
        if not src.exists():
            raise SystemExit(f"missing probe source: {src}")
        doc = json.loads(src.read_text(encoding="utf-8"))
        rel = str(src.relative_to(ROOT))
        for aid, probe in doc["probes"].items():
            if aid in probes:
                raise SystemExit(f"duplicate probe id: {aid}")
            probes[aid] = probe
            probe_source[aid] = rel
            src_counts[SRC_LABELS.get(src.name, src.stem)] += 1
    src_summary = " + ".join(f"{label} {src_counts[label]} 条" for label in SRC_LABELS.values() if src_counts.get(label))

    chapters: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    for chapter, info in anchors_doc["chapters"].items():
        anchors = info.get("anchors", []) or []
        ch_rows = []
        for a in anchors:
            aid = a.get("bibkey") or a.get("id")
            if aid in probes:
                p = probes[aid]
                level = "analytic_probe_no_hardware" if chapter == "3.6" else "cpu_mechanism_probe"
                row = {
                    "chapter": chapter,
                    "anchor_id": aid,
                    "title": a.get("title", ""),
                    "level": level,
                    "probe_json": f"{probe_source[aid]}#probes.{aid}",
                    "boundary": _clean_boundary(p.get("boundary", "")),
                    "evidence_tier": a.get("evidence_tier"),
                    "triage_category": None,
                    "triage_label": None,
                    "next_step": None,
                    "domain_tier": None,
                    "domain_tier_label": None,
                    "domain_need": None,
                    "domain_next_action": None,
                }
            else:
                tr = triage_map.get(aid)
                if tr is None:
                    raise SystemExit(f"missing triage for anchor: {aid} (chapter {chapter})")
                cat = tr["category"]
                meta = triage_categories[cat]
                dt = domain_map.get(aid) if cat == "needs_domain_data" else None
                if cat == "needs_domain_data" and dt is None:
                    raise SystemExit(f"missing domain tier for anchor: {aid}")
                if dt is not None and dt["tier"] not in domain_tiers:
                    raise SystemExit(f"invalid domain tier for anchor: {aid}: {dt['tier']}")
                row = {
                    "chapter": chapter,
                    "anchor_id": aid,
                    "title": a.get("title", ""),
                    "level": "literature_anchor_not_in_lab",
                    "probe_json": None,
                    "boundary": "当前只作为论文地图/正文锚点；未进 Lab，不能写成已验证。",
                    "evidence_tier": a.get("evidence_tier"),
                    "triage_category": cat,
                    "triage_label": meta["label"],
                    "next_step": meta["next_step"],
                    "domain_tier": dt["tier"] if dt else None,
                    "domain_tier_label": domain_tiers[dt["tier"]]["label"] if dt else None,
                    "domain_need": dt["need"] if dt else None,
                    "domain_next_action": dt["next_action"] if dt else None,
                }
            ch_rows.append(row)
            rows.append(row)
        chapters.append({
            "chapter": chapter,
            "n_anchors": len(ch_rows),
            "n_probed": sum(1 for r in ch_rows if r["level"] != "literature_anchor_not_in_lab"),
            "n_not_in_lab": sum(1 for r in ch_rows if r["level"] == "literature_anchor_not_in_lab"),
            "probed_ids": [r["anchor_id"] for r in ch_rows if r["level"] != "literature_anchor_not_in_lab"],
        })

    levels = {
        "cpu_mechanism_probe": sum(1 for r in rows if r["level"] == "cpu_mechanism_probe"),
        "analytic_probe_no_hardware": sum(1 for r in rows if r["level"] == "analytic_probe_no_hardware"),
        "literature_anchor_not_in_lab": sum(1 for r in rows if r["level"] == "literature_anchor_not_in_lab"),
    }
    probed_rows = sum(1 for r in rows if r["level"] != "literature_anchor_not_in_lab")
    probed_unique = len({r["anchor_id"] for r in rows if r["level"] != "literature_anchor_not_in_lab"})
    triage_counts = Counter(
        r["triage_category"] for r in rows if r["triage_category"] is not None
    )
    triage_unique = {r["anchor_id"] for r in rows if r["triage_category"] is not None}
    triage_counts = {k: triage_counts.get(k, 0) for k in
                     ("cpu_probe_candidate", "needs_domain_data", "needs_hardware_or_cluster", "survey_or_position")}
    cpu_unique = len({r["anchor_id"] for r in rows if r["triage_category"] == "cpu_probe_candidate"})
    domain_rows = [r for r in rows if r["triage_category"] == "needs_domain_data"]
    domain_ids = {r["anchor_id"] for r in domain_rows}
    missing_domain = sorted(domain_ids - set(domain_map))
    extra_domain = sorted(set(domain_map) - domain_ids)
    if missing_domain or extra_domain:
        raise SystemExit(f"domain triage mismatch: missing={missing_domain} extra={extra_domain}")
    domain_counts = Counter(r["domain_tier"] for r in domain_rows)
    domain_counts = {k: domain_counts.get(k, 0) for k in domain_tiers}
    if domain_counts != domain_doc.get("counts_expected"):
        raise SystemExit(f"domain triage counts mismatch: got={domain_counts} expected={domain_doc.get('counts_expected')}")
    data = {
        "schema": "llmbook.anchor_verification_levels.v2",
        "checked_at": "2026-12-25",
        "n_anchors": len(rows),
        "n_chapters_with_anchors": sum(1 for c in chapters if c["n_anchors"] > 0),
        "n_probed": probed_rows,
        "n_probed_unique": probed_unique,
        "n_probes": len(probes),
        "levels": levels,
        "n_probed_anchors_cpu": levels["cpu_mechanism_probe"],
        "n_probed_anchors_analytic": levels["analytic_probe_no_hardware"],
        "n_literature_anchors": levels["literature_anchor_not_in_lab"],
        "triage_counts": dict(triage_counts),
        "triage_rows": sum(triage_counts.values()),
        "triage_unique_anchors": len(triage_unique),
        "probe_sources": [str(s.relative_to(ROOT)) for s in PROBE_SOURCES],
        "triage_source": "frontier/anchor_triage.yaml",
        "domain_data_triage_source": "frontier/domain_data_triage.yaml",
        "domain_data_triage_rows": len(domain_rows),
        "domain_data_triage_unique_anchors": len(domain_ids),
        "domain_data_triage_counts": domain_counts,
        "domain_data_tiers": {
            k: {"label": v["label"], "meaning": v["meaning"], "next_step": v["next_step"]}
            for k, v in domain_tiers.items()
        },
        "definition": {
            "cpu_mechanism_probe": "CPU 小规模/公开数据/解析探针，只验证机制切面，不声称复现论文全量结果。",
            "analytic_probe_no_hardware": "解析/闭式模型探针，不计入硬件证据，不含 GPU/通信实测。",
            "literature_anchor_not_in_lab": "仅论文地图/正文锚点，尚未进入 Lab；不能标为已验证。",
            "triage_categories": {
                k: {"label": v["label"], "meaning": v["meaning"], "next_step": v["next_step"]}
                for k, v in triage_categories.items()
            },
        },
        "chapters": chapters,
        "anchors": rows,
        "note": (
            f"{probed_rows}/{len(rows)} 行锚点已进 CPU Lab（{probed_unique} 个唯一锚点，{len(probes)} 条探针；{src_summary}）；"
            f"其余 {levels['literature_anchor_not_in_lab']} 行（{len(triage_unique)} 个唯一 bibkey）已逐条分诊，"
            f"其中仍有 {triage_counts.get('cpu_probe_candidate', 0)} 行/{cpu_unique} 个唯一 CPU 候选未实现；"
            f"剩余 {len(domain_rows)} 条 needs_domain_data 已按公开小集/需开源模型/需私有或大规模三档分诊"
            f"（{domain_counts}）；不把候选、领域数据需求或硬件需求写成已验证。"
        ),
    }
    write_json(OUT_JSON, data)

    lines = [
        "# 前沿锚点可验证等级台账",
        "",
        f"> 统计口径：{len(rows)} 条锚点 / 133 篇唯一作品；已进 CPU Lab {probed_rows} 行（{probed_unique} 个唯一锚点；{src_summary}），"
        f"其中 {levels['cpu_mechanism_probe']} 行 CPU 机制探针、{levels['analytic_probe_no_hardware']} 行为解析探针（不计硬件证据）；"
        f"其余 {levels['literature_anchor_not_in_lab']} 条为文献锚点，已逐条分诊到 `frontier/ANCHOR_TRIAGE.md`；"
        f"其中剩余 {len(domain_rows)} 条领域数据锚点另做三档资源分诊（`frontier/DOMAIN_DATA_TRIAGE.md`）。",
        "> 本台账只做证据等级盘点，不把未进 Lab 的锚点写成已验证，也不伪造论文全量复现。",
        "",
        "## 1. 等级定义与统计",
        "",
        "| 等级 | 数量 | 含义 |",
        "|---|---:|---|",
        f"| `cpu_mechanism_probe` | {levels['cpu_mechanism_probe']} | CPU 小规模/公开数据/解析探针，只验证机制切面 |",
        f"| `analytic_probe_no_hardware` | {levels['analytic_probe_no_hardware']} | 解析/闭式探针，不含 GPU/通信实测 |",
        f"| `literature_anchor_not_in_lab` | {levels['literature_anchor_not_in_lab']} | 仅论文地图/正文锚点，尚未进 Lab |",
        f"| 合计 | {len(rows)} | {probed_rows} 行已进 Lab（{probed_unique} 个唯一锚点），{levels['literature_anchor_not_in_lab']} 条未进 Lab |",
        "",
        "## 2. 已进 Lab 的锚点",
        "",
        "| 章 | 锚点 ID | 等级 | 探针来源 | 边界摘要 |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        if r["level"] != "literature_anchor_not_in_lab":
            rel_src = (r["probe_json"] or "").split("#", 1)[0]
            src = SRC_LABELS.get(Path(rel_src).name, "未知")
            lines.append(
                f"| {r['chapter']} | `{r['anchor_id']}` | {r['level']} | {src} | {_short(r['boundary'])} |"
            )
    lines += [
        "",
        "## 3. 未进 Lab 的文献锚点分诊统计",
        "",
        "| 分诊类别 | 含义 | 条数（按章锚点计） | 下一步 |",
        "|---|---|---:|---|",
    ]
    for k, meta in triage_categories.items():
        lines.append(
            f"| `{k}` | {meta['label']}：{meta['meaning']} | {triage_counts.get(k, 0)} | {meta['next_step']} |"
        )
    lines += [
        "",
        f"分诊明细共 {sum(triage_counts.values())} 行（{len(triage_unique)} 个唯一 bibkey）；`velasco2026ttcgame` 在 4.5/9.5 两行复用，均已计入已进 Lab；完整逐条表见 `frontier/ANCHOR_TRIAGE.md` 与 `outputs/vApp/anchor_verification_levels.json`。",
        "",
        "### 3.1 领域数据锚点三档分诊",
        "",
        "| 档位 | 标签 | 条数 | 含义 | 下一步 |",
        "|---|---|---:|---|---|",
        *[
            f"| `{k}` | {meta['label']} | {domain_counts.get(k, 0)} | {meta['meaning']} | {meta['next_step']} |"
            for k, meta in domain_tiers.items()
        ],
        "",
        f"对象为 {len(domain_rows)} 条 `needs_domain_data` 剩余锚点；逐条所需资源与下一步见 `frontier/DOMAIN_DATA_TRIAGE.md`。",
        "",
        "## 4. 各章锚点覆盖（仅列有锚点的章）",
        "",
        "| 章 | 锚点数 | 已进 Lab | 未进 Lab | 已进 Lab 锚点 |",
        "|---|---:|---:|---:|---|",
    ]
    for c in chapters:
        if c["n_anchors"] == 0:
            continue
        ids = "、".join(f"`{x}`" for x in c["probed_ids"]) if c["probed_ids"] else "—"
        lines.append(f"| {c['chapter']} | {c['n_anchors']} | {c['n_probed']} | {c['n_not_in_lab']} | {ids} |")
    lines += [
        "",
        "## 5. 后续分诊规则",
        "",
        f"1. **可 CPU 最小验证候选**：补小规模/合成/解析探针，明确输入、指标与 `boundary`，进入 `labs/frontier/` 与 `outputs/vApp/`；目前还剩 {triage_counts.get('cpu_probe_candidate', 0)} 行/{cpu_unique} 个唯一候选，不表示已完成。",
        "2. **需领域数据**：标注所需数据与许可；优先用公开真实小数据集做机制试点，试点后把锚点移入已进 Lab 并记录边界，无数据时仅保留文献锚点，不硬造实验。",
        "3. **需真实硬件/集群**：不计入 CPU 证据指标，但不得用解析模型冒充硬件实测。",
        "4. **综述/立场/报告**：没有可直接复算的核心机制，保留为论文地图与观察项。",
        "",
        "完整逐条记录见 `outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_TRIAGE.md` 与 `frontier/DOMAIN_DATA_TRIAGE.md`。",
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    tlines = [
        "# 前沿文献锚点逐条分诊表",
        "",
        f"> 对象：未进 Lab 的 {levels['literature_anchor_not_in_lab']} 行文献锚点（{len(triage_unique)} 个唯一 bibkey）。本表只做分诊与下一步建议，不把候选写成已验证。",
        "",
        "## 1. 分诊类别",
        "",
        "| 类别 | 标签 | 含义 | 下一步 |",
        "|---|---|---|---|",
    ]
    for k, meta in triage_categories.items():
        tlines.append(f"| `{k}` | {meta['label']} | {meta['meaning']} | {meta['next_step']} |")
    tlines += [
        "",
        f"统计：`cpu_probe_candidate` {triage_counts.get('cpu_probe_candidate', 0)}、`needs_domain_data` {triage_counts.get('needs_domain_data', 0)}、"
        f"`needs_hardware_or_cluster` {triage_counts.get('needs_hardware_or_cluster', 0)}、`survey_or_position` {triage_counts.get('survey_or_position', 0)}。",
        "",
        "领域数据三档分诊：" + "、".join(
            f"`{k}` {domain_counts.get(k, 0)}" for k in domain_tiers
        ) + "（逐条见 `frontier/DOMAIN_DATA_TRIAGE.md`）。",
        "",
        "## 2. 逐条分诊",
        "",
        "| 章 | 锚点 ID | 类别 | 领域数据档位 | 标题 | 下一步 |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        if r["triage_category"] is None:
            continue
        tier = f"`{r['domain_tier']}`" if r.get("domain_tier") else "—"
        tlines.append(
            f"| {r['chapter']} | `{r['anchor_id']}` | `{r['triage_category']}` | {tier} | {_short(r['title'], 70)} | {r['next_step']} |"
        )
    tlines.append("")
    OUT_TRIAGE_MD.write_text("\n".join(tlines), encoding="utf-8")

    dlines = [
        "# 领域数据锚点三档资源分诊表",
        "",
        f"> 对象：剩余 {len(domain_rows)} 条 `needs_domain_data` 锚点（均为 `literature_anchor_not_in_lab`）。"
        "分档只表示进入 Lab 的资源门槛，不表示论文质量、重要性或已完成验证。",
        "",
        "## 1. 档位定义与统计",
        "",
        "| 档位 | 标签 | 条数 | 含义 | 下一步 |",
        "|---|---|---:|---|---|",
    ]
    for k, meta in domain_tiers.items():
        dlines.append(
            f"| `{k}` | {meta['label']} | {domain_counts.get(k, 0)} | {meta['meaning']} | {meta['next_step']} |"
        )
    dlines += [
        "",
        f"合计 {len(domain_rows)} 条 / {len(domain_ids)} 个唯一 bibkey。此前已通过公开数据或开源小模型试点把 `liu2026longpibench`、`patel2026leaderboards`、`nema2026compression`、`jorgensen2026saesteer` 与 `shportko2026paraphrase` 移入 Lab；"
        "其余锚点分档与下一步均为作者单人机械归类，无第二人复核。",
        "",
        "## 2. 逐条分诊",
        "",
        "| 章 | 锚点 ID | 档位 | 标题 | 所需资源 | 下一步 |",
        "|---|---|---|---|---|---|",
    ]
    for r in domain_rows:
        dlines.append(
            f"| {r['chapter']} | `{r['anchor_id']}` | `{r['domain_tier']}` | {_short(r['title'], 70)} | "
            f"{_short(r['domain_need'], 90)} | {_short(r['domain_next_action'], 110)} |"
        )
    dlines.append("")
    OUT_DOMAIN_MD.write_text("\n".join(dlines), encoding="utf-8")

    print(
        f"anchor levels: total={len(rows)} probed_rows={probed_rows} probed_unique={probed_unique} probes={len(probes)} levels={levels} "
        f"triage={dict(triage_counts)} triage_unique={len(triage_unique)} domain_tiers={domain_counts}"
    )
    return data


if __name__ == "__main__":
    main()
