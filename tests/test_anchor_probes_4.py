"""前沿锚点探针 IV：12 条 CPU 锚点探针；台账与读数计数断言在 前沿锚点探针 VI 后指向当前状态（76 行/75 唯一、剩余 58、读数 101 条）。"""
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
    prior = set()
    for rel in (
        "outputs/vApp/anchor_probes_1.json",
        "outputs/vApp/anchor_probes_2.json",
        "outputs/vApp/anchor_probes_3.json",
    ):
        prior |= set(load(rel)["probes"])
    anchor_probes_4 = load("outputs/vApp/anchor_probes_4.json")
    assert anchor_probes_4["lab"] == "anchor_probes_4"
    assert anchor_probes_4["seed"] == 43
    assert anchor_probes_4["n_anchors"] == 12
    assert anchor_probes_4["assertions_total"] == 36 and anchor_probes_4["assertions_passed"] == 36
    expected = {
        "mahapatra2026gradient", "das2026tree", "kubicek2026lsa", "zenn2026likely",
        "zhao2026calibrationforward", "viswanathan2026discretizing", "jin2026drto",
        "velasco2026ttcgame", "zhang2026hybridlora", "ba2026synthselect",
        "sargent2026pprank", "cortes2026deferral",
    }
    assert set(anchor_probes_4["probes"]) == expected
    assert set(anchor_probes_4["probes"]).isdisjoint(prior)
    for aid, p in anchor_probes_4["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["boundary"]
        assert len(p["assertions"]) >= 3
        assert all(a["passed"] for a in p["assertions"]), aid
        assert len(p["boundary"]) >= 30 and ("不" in p["boundary"] or "非" in p["boundary"])
    chap = sorted(p["chapter"] for p in anchor_probes_4["probes"].values())
    assert chap == ["0.6", "1.1", "1.3", "1.7", "3.4", "4.2", "4.2", "4.5", "4.7", "4.8", "8.3", "9.1"]


def test_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/anchor_probes_4.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.anchor_probes_4"],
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


def test_anchor_levels_current_rows_and_remaining_triage():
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
    anchor_probes_4_ids = set(load("outputs/vApp/anchor_probes_4.json")["probes"])
    probed = {r["anchor_id"] for r in d["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    assert anchor_probes_4_ids <= probed and len(probed) == 83
    rows_velasco = [r for r in d["anchors"] if r["anchor_id"] == "velasco2026ttcgame"]
    assert [r["chapter"] for r in rows_velasco] == ["4.5", "9.5"]
    assert all(r["level"] == "cpu_mechanism_probe" and "anchor_probes_4.json" in r["probe_json"] for r in rows_velasco)
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert "未进 Lab 的 50 行文献锚点" in triage_md and triage_md.count("| `") >= 50
    for aid in anchor_probes_4_ids:
        assert aid not in triage_md


def test_remaining_cpu_candidates_and_priority_table():
    import yaml

    tri = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_ids = {r["anchor_id"] for r in lv["anchors"] if r["level"] == "literature_anchor_not_in_lab"}
    anchor_probes_3_ids = set(load("outputs/vApp/anchor_probes_3.json")["probes"])
    anchor_probes_4_ids = set(load("outputs/vApp/anchor_probes_4.json")["probes"])
    remaining_cpu = sorted(aid for aid in lit_ids if tri["anchors"][aid]["category"] == "cpu_probe_candidate")
    assert len(remaining_cpu) == 0
    rows = [r for r in lv["anchors"] if r["triage_category"] == "cpu_probe_candidate"]
    assert len(rows) == 0
    assert anchor_probes_3_ids.isdisjoint(tri["anchors"]) is False
    assert len(anchor_probes_3_ids & set(tri["anchors"])) == 12
    assert len(anchor_probes_4_ids & set(tri["anchors"])) == 12

    p = load("outputs/vApp/anchor_priority.json")
    assert p["schema"] == "llmbook.anchor_priority.v1"
    assert p["n_remaining_cpu_rows"] == 0
    assert p["n_chapters_with_remaining_cpu"] == 0
    assert p["priority_counts"] == {"P0": 0, "P1": 0, "P2": 0}
    assert p["candidates"] == []
    md = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "0 行" in md and "0 章" in md and "无剩余 CPU 候选" in md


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
