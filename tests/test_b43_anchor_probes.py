"""B43：12 条 CPU 锚点探针；台账与读数计数断言在 B45 后指向当前状态（76 行/75 唯一、剩余 58、读数 101 条）。"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_b43_twelve_probes_and_boundaries():
    prior = set()
    for rel in (
        "outputs/vApp/b37_anchor_probes.json",
        "outputs/vApp/b41_anchor_probes.json",
        "outputs/vApp/b42_anchor_probes.json",
    ):
        prior |= set(load(rel)["probes"])
    b43 = load("outputs/vApp/b43_anchor_probes.json")
    assert b43["lab"] == "b43_anchor_probes"
    assert b43["seed"] == 43
    assert b43["n_anchors"] == 12
    assert b43["assertions_total"] == 36 and b43["assertions_passed"] == 36
    expected = {
        "mahapatra2026gradient", "das2026tree", "kubicek2026lsa", "zenn2026likely",
        "zhao2026calibrationforward", "viswanathan2026discretizing", "jin2026drto",
        "velasco2026ttcgame", "zhang2026hybridlora", "ba2026synthselect",
        "sargent2026pprank", "cortes2026deferral",
    }
    assert set(b43["probes"]) == expected
    assert set(b43["probes"]).isdisjoint(prior)
    for aid, p in b43["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["boundary"]
        assert len(p["assertions"]) >= 3
        assert all(a["passed"] for a in p["assertions"]), aid
        assert len(p["boundary"]) >= 30 and ("不" in p["boundary"] or "非" in p["boundary"])
    chap = sorted(p["chapter"] for p in b43["probes"].values())
    assert chap == ["0.6", "1.1", "1.3", "1.7", "3.4", "4.2", "4.2", "4.5", "4.7", "4.8", "8.3", "9.1"]


def test_b43_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/b43_anchor_probes.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.b43_anchor_probes"],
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


def test_b43_anchor_levels_current_rows_and_remaining_triage():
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
    b43_ids = set(load("outputs/vApp/b43_anchor_probes.json")["probes"])
    probed = {r["anchor_id"] for r in d["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    assert b43_ids <= probed and len(probed) == 83
    rows_velasco = [r for r in d["anchors"] if r["anchor_id"] == "velasco2026ttcgame"]
    assert [r["chapter"] for r in rows_velasco] == ["4.5", "9.5"]
    assert all(r["level"] == "cpu_mechanism_probe" and "b43_anchor_probes.json" in r["probe_json"] for r in rows_velasco)
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert "未进 Lab 的 50 行文献锚点" in triage_md and triage_md.count("| `") >= 50
    for aid in b43_ids:
        assert aid not in triage_md


def test_b43_remaining_cpu_candidates_and_priority_table():
    import yaml

    tri = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_ids = {r["anchor_id"] for r in lv["anchors"] if r["level"] == "literature_anchor_not_in_lab"}
    b42_ids = set(load("outputs/vApp/b42_anchor_probes.json")["probes"])
    b43_ids = set(load("outputs/vApp/b43_anchor_probes.json")["probes"])
    remaining_cpu = sorted(aid for aid in lit_ids if tri["anchors"][aid]["category"] == "cpu_probe_candidate")
    assert len(remaining_cpu) == 0
    rows = [r for r in lv["anchors"] if r["triage_category"] == "cpu_probe_candidate"]
    assert len(rows) == 0
    assert b42_ids.isdisjoint(tri["anchors"]) is False
    assert len(b42_ids & set(tri["anchors"])) == 12
    assert len(b43_ids & set(tri["anchors"])) == 12

    p = load("outputs/vApp/anchor_priority.json")
    assert p["schema"] == "llmbook.anchor_priority.v1"
    assert p["n_remaining_cpu_rows"] == 0
    assert p["n_chapters_with_remaining_cpu"] == 0
    assert p["priority_counts"] == {"P0": 0, "P1": 0, "P2": 0}
    assert p["candidates"] == []
    md = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "0 行" in md and "0 章" in md and "无剩余 CPU 候选" in md


def test_b43_readings_manifest_current_expansion():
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
