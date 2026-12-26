"""B41：文献锚点逐条分诊、8 条新增 CPU 机制探针与正文关键数字自动一致性门禁。"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_b41_anchor_levels_and_full_triage():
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
        assert r["next_step"]
        assert r["probe_json"] is None
    md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert "逐条分诊" in md and "`cpu_probe_candidate`" in md
    # 表头 + 53 行逐条记录
    assert md.count("| `") >= 52
    levels_md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in levels_md and "`frontier/ANCHOR_TRIAGE.md`" in levels_md


def test_b41_eight_new_probes_and_boundaries():
    b37 = load("outputs/vApp/b37_anchor_probes.json")["probes"]
    b41 = load("outputs/vApp/b41_anchor_probes.json")
    assert b41["lab"] == "b41_anchor_probes"
    assert b41["n_anchors"] == 8
    assert b41["assertions_total"] == 24 and b41["assertions_passed"] == 24
    expected = {
        "smith2026expansion", "zilberman2026decay", "wang2026subdoc",
        "mohamed2026prokv", "xia2026relaxedspec", "dabod2026rerankgate",
        "anglin2026nestedci", "koike2025detectormia",
    }
    assert set(b41["probes"]) == expected
    assert set(b41["probes"]).isdisjoint(b37)
    for aid, p in b41["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["boundary"]
        assert len(p["assertions"]) >= 3
        assert all(a["passed"] for a in p["assertions"]), aid
    chap = sorted(p["chapter"] for p in b41["probes"].values())
    assert chap == ["1.2", "1.4", "2.2", "3.4", "5.2", "6.3", "8.2", "9.2"]


def test_b41_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/b41_anchor_probes.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.b41_anchor_probes"],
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


def test_b41_readings_audit_recomputes_and_passes():
    subprocess.run(
        [sys.executable, "tools/audit_readings.py"],
        cwd=ROOT, check=True, capture_output=True,
    )
    r = load("outputs/vApp/audit_readings.json")
    assert r["schema"] == "llmbook.audit_readings.v1"
    assert r["all_ok"] is True
    assert r["n_checks"] == 101 and r["n_checks_passed"] == 101
    assert r["n_stale_checks"] == 18 and r["n_stale_passed"] == 18
    for c in r["checks"]:
        assert c["ok"] and c["rendered"] in (ROOT / c["file"]).read_text(encoding="utf-8")
    for c in r["stale_checks"]:
        assert c["ok"] is True and c["present"] is False


def test_b41_anchor_triage_yaml_covers_all_literature_anchors():
    import yaml

    tri = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_ids = {r["anchor_id"] for r in lv["anchors"] if r["level"] == "literature_anchor_not_in_lab"}
    # B41 原始分诊 YAML 保留 111 个唯一 bibkey；B49 后 52 条未进 Lab 必须全部有分诊。
    assert len(tri["anchors"]) == 111 and lit_ids <= set(tri["anchors"])
    cats = set(tri["categories"])
    for aid, row in tri["anchors"].items():
        assert row["category"] in cats, aid
    probed = {r["anchor_id"] for r in lv["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    assert len(probed) == 83
    assert len(probed & set(tri["anchors"])) == 61  # B42/B43 各 12 + B44 14 + B45 15 + B46 3 + B47 1 + B48 1 + B49 1 + B51 1 + B52 1


def test_b41_wikitext_sample_audit_fixed_200_segments():
    subprocess.run(
        [sys.executable, "tools/audit_wikitext_sample.py"],
        cwd=ROOT, check=True, capture_output=True,
    )
    r = load("outputs/vApp/wikitext_sample_audit.json")
    assert r["schema"] == "llmbook.wikitext_sample_audit.v1"
    assert r["n_segments"] == 200 and r["sampled_chars"] == 149290
    assert r["all_ok"] is True and all(c["passed"] for c in r["checks"])
    assert r["counts"] == {
        "email_like": 0, "url_like": 0, "ipv4_like": 0,
        "phone_like": 0, "explicit_term_like": 0,
    }
    assert "不是人工逐条审读" in r["boundary"]
    readme = (ROOT / "data/open/wikitext2/README.md").read_text(encoding="utf-8")
    assert "固定 200 段启发式抽检" in readme and "149,290" in readme
