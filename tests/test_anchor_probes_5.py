"""前沿锚点探针 V：14 条 P0 CPU 锚点探针；计数断言在 前沿锚点探针 VI 后指向当前台账（76 行/75 唯一、剩余 58、读数 101 条）。"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

from tests.json_approx import assert_json_close

ROOT = Path(__file__).resolve().parents[1]


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


EXPECTED_ANCHOR_PROBES_5 = {
    "phan2026klbounds", "shinnick2026beyondppl", "zhang2026precisionlaws",
    "tang2025quantconv", "kim2026iam", "kanavalau2026tapernorm",
    "trochelmann2026kitenorm", "joseph2026minigpt", "teke2026ufakzeka",
    "roth2026hackenv", "khalifa2026countdown", "bellibatlu2026audit",
    "gaucher2026robustmia", "xu2025patternaware",
}


def test_fourteen_probes_and_boundaries():
    prior = set()
    for rel in (
        "outputs/vApp/anchor_probes_1.json",
        "outputs/vApp/anchor_probes_2.json",
        "outputs/vApp/anchor_probes_3.json",
        "outputs/vApp/anchor_probes_4.json",
    ):
        prior |= set(load(rel)["probes"])
    anchor_probes_5 = load("outputs/vApp/anchor_probes_5.json")
    assert anchor_probes_5["lab"] == "anchor_probes_5"
    assert anchor_probes_5["seed"] == 44
    assert anchor_probes_5["n_anchors"] == 14
    assert anchor_probes_5["assertions_total"] == 42 and anchor_probes_5["assertions_passed"] == 42
    assert set(anchor_probes_5["probes"]) == EXPECTED_ANCHOR_PROBES_5
    assert set(anchor_probes_5["probes"]).isdisjoint(prior)
    for aid, p in anchor_probes_5["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["boundary"]
        assert len(p["assertions"]) >= 3
        assert all(a["passed"] for a in p["assertions"]), aid
        assert len(p["boundary"]) >= 30 and ("不" in p["boundary"] or "非" in p["boundary"])
        assert p["metrics"]
    chap = sorted(p["chapter"] for p in anchor_probes_5["probes"].values())
    assert chap == ["0.2", "0.2", "0.4", "0.4", "0.5", "1.5", "1.5", "1.6", "1.6", "4.6", "4.6", "6.6", "8.6", "9.4"]


def test_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/anchor_probes_5.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.anchor_probes_5"],
            cwd=ROOT, check=True, capture_output=True,
        )
        after = json.loads(out.read_text(encoding="utf-8"))
    finally:
        out.write_bytes(before_bytes)

    def strip_runtime(d):
        d = copy.deepcopy(d)
        d.pop("runtime_sec", None)
        d.pop("part_runtime_sec", None)
        for p in d["probes"].values():
            p.pop("runtime_sec", None)
        return d

    assert_json_close(strip_runtime(before), strip_runtime(after))


def test_anchor_levels_61_rows_and_remaining_triage():
    d = load("outputs/vApp/anchor_verification_levels.json")
    assert d["schema"] == "llmbook.anchor_verification_levels.v2"
    assert d["n_anchors"] == 134
    assert d["n_probed"] == 84 and d["n_probed_unique"] == 83 and d["n_probes"] == 83
    assert d["levels"] == {
        "cpu_mechanism_probe": 82,
        "analytic_probe_no_hardware": 2,
        "literature_anchor_not_in_lab": 50,
    }
    assert sum(d["levels"].values()) == d["n_anchors"]
    assert d["triage_counts"] == {
        "cpu_probe_candidate": 0,
        "needs_domain_data": 30,
        "needs_hardware_or_cluster": 15,
        "survey_or_position": 5,
    }
    assert d["triage_rows"] == 50 and d["triage_unique_anchors"] == 50
    assert d["probe_sources"] == [
        "outputs/vApp/anchor_probes_1.json",
        "outputs/vApp/anchor_probes_2.json",
        "outputs/vApp/anchor_probes_3.json",
        "outputs/vApp/anchor_probes_4.json",
        "outputs/vApp/anchor_probes_5.json",
        "outputs/vApp/anchor_probes_6.json",
        "outputs/vApp/domain_data_pilots.json",
        "outputs/vApp/longpibench_pilot.json",
        "outputs/vApp/leaderboards_pilot.json",
        "outputs/vApp/compression_pilot.json",
        "outputs/vApp/sae_steering_pilot.json",
        "outputs/vApp/paraphrase_robustness.json",
    ]
    lit = [r for r in d["anchors"] if r["level"] == "literature_anchor_not_in_lab"]
    assert len(lit) == 50
    for r in lit:
        assert r["triage_category"] in d["definition"]["triage_categories"]
        assert r["next_step"] and r["probe_json"] is None
    anchor_probes_5_ids = set(load("outputs/vApp/anchor_probes_5.json")["probes"])
    probed = {r["anchor_id"] for r in d["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    assert anchor_probes_5_ids <= probed and len(probed) == 83
    assert anchor_probes_5_ids == EXPECTED_ANCHOR_PROBES_5
    for r in d["anchors"]:
        if r["anchor_id"] in anchor_probes_5_ids:
            assert r["probe_json"].startswith(f"outputs/vApp/anchor_probes_5.json#probes.{r['anchor_id']}")
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert "未进 Lab 的 50 行文献锚点" in triage_md and triage_md.count("| `") >= 50
    for aid in anchor_probes_5_ids:
        assert aid not in triage_md


def test_remaining_cpu_candidates_and_priority_table():
    import yaml

    tri = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_ids = {r["anchor_id"] for r in lv["anchors"] if r["level"] == "literature_anchor_not_in_lab"}
    remaining_cpu = sorted(aid for aid in lit_ids if tri["anchors"][aid]["category"] == "cpu_probe_candidate")
    assert len(remaining_cpu) == 0
    rows = [r for r in lv["anchors"] if r["triage_category"] == "cpu_probe_candidate"]
    assert len(rows) == 0
    # 前沿锚点探针 V 唯一留下的 AMP 候选在 前沿锚点探针 VI 已补进 Lab
    anchor_probes_6_ids = set(load("outputs/vApp/anchor_probes_6.json")["probes"])
    assert "lovig2026decoupled" in anchor_probes_6_ids

    p = load("outputs/vApp/anchor_priority.json")
    assert p["schema"] == "llmbook.anchor_priority.v1"
    assert p["n_remaining_cpu_rows"] == 0
    assert p["n_chapters_with_remaining_cpu"] == 0
    assert p["priority_counts"] == {"P0": 0, "P1": 0, "P2": 0}
    assert p["candidates"] == []
    md = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "0 行" in md and "0 章" in md and "无剩余 CPU 候选" in md


def test_readings_manifest_expanded_to_83():
    subprocess.run(
        [sys.executable, "tools/audit_readings.py"],
        cwd=ROOT, check=True, capture_output=True,
    )
    r = load("outputs/vApp/audit_readings.json")
    assert r["all_ok"] is True
    assert r["n_checks"] == 101 and r["n_checks_passed"] == 101
    assert r["n_stale_checks"] == 18 and r["n_stale_passed"] == 18
    assert len({c["file"] for c in r["checks"]}) == 67
    manifest = (ROOT / "frontier/readings_manifest.yaml").read_text(encoding="utf-8")
    assert "revision: v2.3-E1" in manifest and "101 条正文读数/67 章" in manifest
