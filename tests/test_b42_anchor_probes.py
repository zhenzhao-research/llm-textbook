"""B42：12 条新 CPU 锚点探针；计数断言在 B45 后指向当前台账（76 行/75 唯一、剩余 58）。"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_b42_twelve_probes_and_boundaries():
    b37 = load("outputs/vApp/b37_anchor_probes.json")["probes"]
    b41 = load("outputs/vApp/b41_anchor_probes.json")["probes"]
    b42 = load("outputs/vApp/b42_anchor_probes.json")
    assert b42["lab"] == "b42_anchor_probes"
    assert b42["seed"] == 42
    assert b42["n_anchors"] == 12
    assert b42["assertions_total"] == 36 and b42["assertions_passed"] == 36
    expected = {
        "su2026adamwstability", "magnusson2026count", "wen2026dataschedules",
        "jin2026silentdeath", "wang2026unbiaseddpo", "rad2026rlver",
        "kumar2026specspec", "eldenk2026uniference", "he2026mcpaudit",
        "su2025flowkl", "lbath2026trace", "barakat2026passk",
    }
    assert set(b42["probes"]) == expected
    assert set(b42["probes"]).isdisjoint(b37) and set(b42["probes"]).isdisjoint(b41)
    for aid, p in b42["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["boundary"]
        assert len(p["assertions"]) >= 3
        assert all(a["passed"] for a in p["assertions"]), aid
    chap = sorted(p["chapter"] for p in b42["probes"].values())
    assert chap == ["0.3", "1.1", "2.3", "3.1", "4.3", "4.4", "5.2", "5.4", "6.5", "7.3", "8.1", "9.3"]


def test_b42_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/b42_anchor_probes.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.b42_anchor_probes"],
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

    assert strip_runtime(before) == strip_runtime(after)


def test_b42_anchor_levels_current_and_remaining_triage():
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
        "outputs/vApp/b37_anchor_probes.json",
        "outputs/vApp/b41_anchor_probes.json",
        "outputs/vApp/b42_anchor_probes.json",
        "outputs/vApp/b43_anchor_probes.json",
        "outputs/vApp/b44_anchor_probes.json",
        "outputs/vApp/b45_anchor_probes.json",
        "outputs/vApp/b46_domain_data_pilots.json",
        "outputs/vApp/b47_longpibench_pilot.json",
        "outputs/vApp/b48_leaderboards_pilot.json",
        "outputs/vApp/b49_compression_pilot.json",
        "outputs/vApp/b51_sae_steering_pilot.json",
        "outputs/vApp/b52_paraphrase_robustness.json",
    ]
    lit = [r for r in d["anchors"] if r["level"] == "literature_anchor_not_in_lab"]
    assert len(lit) == 50
    for r in lit:
        assert r["triage_category"] in d["definition"]["triage_categories"]
        assert r["next_step"] and r["probe_json"] is None
    probed = {r["anchor_id"] for r in d["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    b42_ids = set(load("outputs/vApp/b42_anchor_probes.json")["probes"])
    assert b42_ids <= probed
    assert len(probed) == 83
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    assert "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert triage_md.count("| `") >= 50
    for aid in b42_ids:
        assert aid not in triage_md


def test_b42_remaining_cpu_candidates_current_counts():
    import yaml

    tri = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_ids = {r["anchor_id"] for r in lv["anchors"] if r["level"] == "literature_anchor_not_in_lab"}
    b42_ids = set(load("outputs/vApp/b42_anchor_probes.json")["probes"])
    remaining_cpu = [
        aid for aid in lit_ids if tri["anchors"][aid]["category"] == "cpu_probe_candidate"
    ]
    assert len(remaining_cpu) == 0
    rows = sum(1 for r in lv["anchors"] if r["triage_category"] == "cpu_probe_candidate")
    assert rows == 0
    assert b42_ids.isdisjoint(tri["anchors"]) is False
    assert len(b42_ids & set(tri["anchors"])) == 12


def test_b42_readings_manifest_current_expansion():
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
