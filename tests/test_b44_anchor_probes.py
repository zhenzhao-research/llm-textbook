"""B44：14 条 P0 CPU 锚点探针；计数断言在 B45 后指向当前台账（76 行/75 唯一、剩余 58、读数 101 条）。"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


EXPECTED_B44 = {
    "phan2026klbounds", "shinnick2026beyondppl", "zhang2026precisionlaws",
    "tang2025quantconv", "kim2026iam", "kanavalau2026tapernorm",
    "trochelmann2026kitenorm", "joseph2026minigpt", "teke2026ufakzeka",
    "roth2026hackenv", "khalifa2026countdown", "bellibatlu2026audit",
    "gaucher2026robustmia", "xu2025patternaware",
}


def test_b44_fourteen_probes_and_boundaries():
    prior = set()
    for rel in (
        "outputs/vApp/b37_anchor_probes.json",
        "outputs/vApp/b41_anchor_probes.json",
        "outputs/vApp/b42_anchor_probes.json",
        "outputs/vApp/b43_anchor_probes.json",
    ):
        prior |= set(load(rel)["probes"])
    b44 = load("outputs/vApp/b44_anchor_probes.json")
    assert b44["lab"] == "b44_anchor_probes"
    assert b44["seed"] == 44
    assert b44["n_anchors"] == 14
    assert b44["assertions_total"] == 42 and b44["assertions_passed"] == 42
    assert set(b44["probes"]) == EXPECTED_B44
    assert set(b44["probes"]).isdisjoint(prior)
    for aid, p in b44["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["boundary"]
        assert len(p["assertions"]) >= 3
        assert all(a["passed"] for a in p["assertions"]), aid
        assert len(p["boundary"]) >= 30 and ("不" in p["boundary"] or "非" in p["boundary"])
        assert p["metrics"]
    chap = sorted(p["chapter"] for p in b44["probes"].values())
    assert chap == ["0.2", "0.2", "0.4", "0.4", "0.5", "1.5", "1.5", "1.6", "1.6", "4.6", "4.6", "6.6", "8.6", "9.4"]


def test_b44_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/b44_anchor_probes.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.b44_anchor_probes"],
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


def test_b44_anchor_levels_61_rows_and_remaining_triage():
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
    b44_ids = set(load("outputs/vApp/b44_anchor_probes.json")["probes"])
    probed = {r["anchor_id"] for r in d["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    assert b44_ids <= probed and len(probed) == 83
    assert b44_ids == EXPECTED_B44
    for r in d["anchors"]:
        if r["anchor_id"] in b44_ids:
            assert r["probe_json"].startswith(f"outputs/vApp/b44_anchor_probes.json#probes.{r['anchor_id']}")
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert "未进 Lab 的 50 行文献锚点" in triage_md and triage_md.count("| `") >= 50
    for aid in b44_ids:
        assert aid not in triage_md


def test_b44_remaining_cpu_candidates_and_priority_table():
    import yaml

    tri = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_ids = {r["anchor_id"] for r in lv["anchors"] if r["level"] == "literature_anchor_not_in_lab"}
    remaining_cpu = sorted(aid for aid in lit_ids if tri["anchors"][aid]["category"] == "cpu_probe_candidate")
    assert len(remaining_cpu) == 0
    rows = [r for r in lv["anchors"] if r["triage_category"] == "cpu_probe_candidate"]
    assert len(rows) == 0
    # B44 唯一留下的 AMP 候选在 B45 已补进 Lab
    b45_ids = set(load("outputs/vApp/b45_anchor_probes.json")["probes"])
    assert "lovig2026decoupled" in b45_ids

    p = load("outputs/vApp/anchor_priority.json")
    assert p["schema"] == "llmbook.anchor_priority.v1"
    assert p["n_remaining_cpu_rows"] == 0
    assert p["n_chapters_with_remaining_cpu"] == 0
    assert p["priority_counts"] == {"P0": 0, "P1": 0, "P2": 0}
    assert p["candidates"] == []
    md = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "0 行" in md and "0 章" in md and "无剩余 CPU 候选" in md


def test_b44_readings_manifest_expanded_to_83():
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
