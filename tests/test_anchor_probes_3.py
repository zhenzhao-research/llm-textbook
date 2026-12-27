"""前沿锚点探针 III：12 条新 CPU 锚点探针；计数断言在 前沿锚点探针 VI 后指向当前台账（76 行/75 唯一、剩余 58）。"""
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


def test_twelve_probes_and_boundaries():
    anchor_probes_1 = load("outputs/vApp/anchor_probes_1.json")["probes"]
    anchor_probes_2 = load("outputs/vApp/anchor_probes_2.json")["probes"]
    anchor_probes_3 = load("outputs/vApp/anchor_probes_3.json")
    assert anchor_probes_3["lab"] == "anchor_probes_3"
    assert anchor_probes_3["seed"] == 42
    assert anchor_probes_3["n_anchors"] == 12
    assert anchor_probes_3["assertions_total"] == 36 and anchor_probes_3["assertions_passed"] == 36
    expected = {
        "su2026adamwstability", "magnusson2026count", "wen2026dataschedules",
        "jin2026silentdeath", "wang2026unbiaseddpo", "rad2026rlver",
        "kumar2026specspec", "eldenk2026uniference", "he2026mcpaudit",
        "su2025flowkl", "lbath2026trace", "barakat2026passk",
    }
    assert set(anchor_probes_3["probes"]) == expected
    assert set(anchor_probes_3["probes"]).isdisjoint(anchor_probes_1) and set(anchor_probes_3["probes"]).isdisjoint(anchor_probes_2)
    for aid, p in anchor_probes_3["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["boundary"]
        assert len(p["assertions"]) >= 3
        assert all(a["passed"] for a in p["assertions"]), aid
    chap = sorted(p["chapter"] for p in anchor_probes_3["probes"].values())
    assert chap == ["0.3", "1.1", "2.3", "3.1", "4.3", "4.4", "5.2", "5.4", "6.5", "7.3", "8.1", "9.3"]


def test_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/anchor_probes_3.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.anchor_probes_3"],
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


def test_anchor_levels_current_and_remaining_triage():
    d = load("outputs/vApp/anchor_verification_levels.json")
    assert d["schema"] == "llmbook.anchor_verification_levels.v2"
    assert d["n_anchors"] == 134 and d["n_probed"] == 84
    assert d["levels"] == {
        "cpu_mechanism_probe": 82,
        "analytic_probe_no_hardware": 2,
        "literature_anchor_not_in_lab": 50,
    }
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
    probed = {r["anchor_id"] for r in d["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    anchor_probes_3_ids = set(load("outputs/vApp/anchor_probes_3.json")["probes"])
    assert anchor_probes_3_ids <= probed
    assert len(probed) == 83
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    assert "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert triage_md.count("| `") >= 50
    for aid in anchor_probes_3_ids:
        assert aid not in triage_md


def test_remaining_cpu_candidates_current_counts():
    import yaml

    tri = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_ids = {r["anchor_id"] for r in lv["anchors"] if r["level"] == "literature_anchor_not_in_lab"}
    anchor_probes_3_ids = set(load("outputs/vApp/anchor_probes_3.json")["probes"])
    remaining_cpu = [
        aid for aid in lit_ids if tri["anchors"][aid]["category"] == "cpu_probe_candidate"
    ]
    assert len(remaining_cpu) == 0
    rows = sum(1 for r in lv["anchors"] if r["triage_category"] == "cpu_probe_candidate")
    assert rows == 0
    assert anchor_probes_3_ids.isdisjoint(tri["anchors"]) is False
    assert len(anchor_probes_3_ids & set(tri["anchors"])) == 12


def test_readings_manifest_current_expansion():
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
