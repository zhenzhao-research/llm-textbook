"""B45：补完剩余 15 条 CPU 候选锚点、CPU 候选池清零，读数门禁扩到 101 条/67 章（全书覆盖）。"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


EXPECTED_B45 = {
    "chooi2025dpadamw", "lovig2026decoupled", "zhang2026backpropoptimal",
    "alqahtani2026tokenizers", "zhu2026rirope", "spiesberger2026softcontam",
    "ji2026tlrsdpo", "zhang2026conspo", "zuo2026adaptive", "zhang2026geora",
    "zheng2026comerge", "zhou2026servingoptim", "feng2026agentmodular",
    "clemente2026coupledguidance", "perezgonzalez2026severity",
}


def test_b45_fifteen_probes_and_boundaries():
    prior = set()
    for rel in (
        "outputs/vApp/b37_anchor_probes.json",
        "outputs/vApp/b41_anchor_probes.json",
        "outputs/vApp/b42_anchor_probes.json",
        "outputs/vApp/b43_anchor_probes.json",
        "outputs/vApp/b44_anchor_probes.json",
    ):
        prior |= set(load(rel)["probes"])
    b45 = load("outputs/vApp/b45_anchor_probes.json")
    assert b45["lab"] == "b45_anchor_probes"
    assert b45["seed"] == 45
    assert b45["n_anchors"] == 15
    assert b45["assertions_total"] == 45 and b45["assertions_passed"] == 45
    assert set(b45["probes"]) == EXPECTED_B45
    assert set(b45["probes"]).isdisjoint(prior)
    for aid, p in b45["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["boundary"]
        assert len(p["assertions"]) >= 3
        assert all(a["passed"] for a in p["assertions"]), aid
        assert len(p["boundary"]) >= 30 and ("不" in p["boundary"] or "非" in p["boundary"])
        assert p["metrics"]
    chap = sorted(p["chapter"] for p in b45["probes"].values())
    assert chap == ["0.3", "0.5", "0.6", "1.2", "1.4", "2.2", "4.3", "4.4", "4.5", "4.7", "4.8", "5.3", "6.5", "7.3", "8.2"]


def test_b45_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/b45_anchor_probes.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.b45_anchor_probes"],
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


def test_b45_anchor_levels_all_cpu_candidates_cleared():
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
        assert r["triage_category"] != "cpu_probe_candidate"
        assert r["next_step"] and r["probe_json"] is None
    b45_ids = set(load("outputs/vApp/b45_anchor_probes.json")["probes"])
    probed = {r["anchor_id"] for r in d["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    assert b45_ids <= probed and len(probed) == 83
    for r in d["anchors"]:
        if r["anchor_id"] in b45_ids:
            assert r["probe_json"].startswith(f"outputs/vApp/b45_anchor_probes.json#probes.{r['anchor_id']}")
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert "未进 Lab 的 50 行文献锚点" in triage_md and triage_md.count("| `") >= 50
    for aid in b45_ids:
        assert aid not in triage_md


def test_b45_priority_table_zero_remaining_cpu():
    import yaml

    tri = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_ids = {r["anchor_id"] for r in lv["anchors"] if r["level"] == "literature_anchor_not_in_lab"}
    remaining_cpu = sorted(aid for aid in lit_ids if tri["anchors"][aid]["category"] == "cpu_probe_candidate")
    assert remaining_cpu == []
    rows = [r for r in lv["anchors"] if r["triage_category"] == "cpu_probe_candidate"]
    assert rows == []
    p = load("outputs/vApp/anchor_priority.json")
    assert p["schema"] == "llmbook.anchor_priority.v1"
    assert p["n_remaining_cpu_rows"] == 0
    assert p["n_chapters_with_remaining_cpu"] == 0
    assert p["priority_counts"] == {"P0": 0, "P1": 0, "P2": 0}
    assert p["candidates"] == []
    assert p["chapters"] == []
    md = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "0 行" in md and "0 章" in md and "无剩余 CPU 候选" in md
    assert "50 条文献锚点" in md


def test_b45_readings_manifest_covers_all_67_chapters():
    subprocess.run(
        [sys.executable, "tools/audit_readings.py"],
        cwd=ROOT, check=True, capture_output=True,
    )
    r = load("outputs/vApp/audit_readings.json")
    assert r["all_ok"] is True
    assert r["n_checks"] == 101 and r["n_checks_passed"] == 101
    assert r["n_stale_checks"] == 18 and r["n_stale_passed"] == 18
    files = {c["file"] for c in r["checks"]}
    assert len(files) == 67
    all_chapters = {str(p) for p in (ROOT / "docs/volumes").glob("v[0-9][0-9]/ch*.md")}
    all_chapters |= {str(p) for p in (ROOT / "docs/samples").glob("v[0-9][0-9]_*.md")}
    assert {str((ROOT / f).resolve()) for f in files} == {str(Path(f).resolve()) for f in all_chapters}
    manifest = (ROOT / "frontier/readings_manifest.yaml").read_text(encoding="utf-8")
    assert "revision: v2.3-E1" in manifest and "101 条正文读数/67 章" in manifest
