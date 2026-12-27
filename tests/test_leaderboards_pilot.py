"""CODS 榜单预测效度试点：6.6 patel2026leaderboards 的 CODS 2025 公开榜单切片、数据卡、台账与附录 J.5。"""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

from tests.json_approx import assert_json_close

ROOT = Path(__file__).resolve().parents[1]
LEADERBOARDS_ANCHOR = "patel2026leaderboards"
DATA_DIR = ROOT / "data/open/cods2025_leaderboard"

DATA_HASHES = {
    "final_teams.csv": "f3227cd205cfd888ef5f58a181adfb28e2b65bc571d3ce2ea522b8b3843e9985",
    "top8_public_hidden.csv": "9f2be60f1ce4a9af1f8914bfcc84c414f0097c488ce3109a2210604a82ac5359",
    "reported_aggregates.csv": "e1779d0dfb22c4abb85e47371e17075989fcdacee4c826beb8cb7cf8e991918e",
    "scoring_variants.csv": "a4714c01a4e40f917e941aec651adde029476f5a6e01264818c7552e4786e574",
    "submission_log_summary.csv": "55e1f915982ebce77b201b9e836c8ca51a7588bcf663201cc6378d8142393292",
}


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_pilot_structure_and_key_metrics():
    leaderboards_pilot = load("outputs/vApp/leaderboards_pilot.json")
    assert leaderboards_pilot["lab"] == "leaderboards_pilot" and leaderboards_pilot["seed"] == 48
    assert leaderboards_pilot["n_anchors"] == 1 and leaderboards_pilot["chapters"] == ["6.6"]
    assert leaderboards_pilot["assertions_total"] == 7 and leaderboards_pilot["assertions_passed"] == 7
    assert set(leaderboards_pilot["probes"]) == {LEADERBOARDS_ANCHOR}
    p = leaderboards_pilot["probes"][LEADERBOARDS_ANCHOR]
    assert p["anchor_id"] == LEADERBOARDS_ANCHOR and p["chapter"] == "6.6"
    assert p["kind"] == "public-domain-data-pilot" and p["data"] == ["cods2025_leaderboard"]
    assert len(p["assertions"]) == 7 and all(a["passed"] for a in p["assertions"])
    assert {a["name"] for a in p["assertions"]} == {
        "final_score_reconstruction_and_margin",
        "track_weight_sensitivity_flips_top1",
        "top8_planning_alignment_is_null_and_tie_sensitive",
        "top8_execution_alignment_is_negative_in_this_slice",
        "reported_full_sample_and_top8_slice_disagree",
        "submission_log_aggregates_reconcile",
        "data_provenance_hashes_and_card",
    }
    assert "不是" in p["boundary"] and "LLM" in p["boundary"] and "0.69" in p["boundary"]

    m = p["metrics"]
    fr = m["final_ranking"]
    assert fr["n_teams"] == 11 and fr["order_matches_reported_rank"] is True
    assert fr["max_abs_final_error_vs_reported"] == 0.0004
    assert fr["top1"] == "Smart Maint. Crew" and fr["top2"] == "WaterLevel"
    assert fr["top1_minus_top2"] == 0.227 and fr["rank3_minus_rank4"] == 0.001
    assert fr["execution_only_top1"] == "horizon"
    assert abs(fr["spearman_plan_vs_final"] - 0.8018) < 1e-4
    assert abs(fr["spearman_exec_vs_final"] - 0.6000) < 1e-4

    ws = m["weight_sensitivity"]
    assert ws["equal_weights_top1"] == "WaterLevel" and ws["equal_weights_top2"] == "Smart Maint. Crew"
    assert ws["equal_weights_margin"] == 0.398
    assert ws["table4_equal_weights_top1_label"] == "Team A"
    assert abs(ws["official_top1_unique_top_share"] - 0.4356) < 1e-9
    assert ws["official_top1_alpha_min"] == 0.564 and ws["official_top1_alpha_max"] == 0.999
    assert ws["n_alpha_grid_with_top_tie"] == 1
    assert abs(ws["mean_kendall_tau_vs_official_ranking"] - 0.7538) < 1e-4

    t8 = m["top8_alignment"]
    assert t8["planning"]["n"] == 8 and t8["execution"]["n"] == 8
    assert abs(t8["planning"]["spearman_rho"] + 0.130744) < 1e-6
    assert abs(t8["planning"]["spearman_p"] - 0.757634) < 1e-6
    assert abs(t8["planning"]["mean_delta_hidden_minus_public"] + 12.3387) < 1e-4
    assert t8["planning"]["tie_break_sensitivity"]["p05"] < 0.0 < t8["planning"]["tie_break_sensitivity"]["p95"]
    assert abs(t8["execution"]["spearman_rho"] + 0.751779) < 1e-6
    assert abs(t8["execution"]["spearman_p"] - 0.03147) < 1e-6
    assert abs(t8["execution"]["mean_delta_hidden_minus_public"] - 0.0012) < 1e-4
    assert t8["execution"]["tie_break_sensitivity"]["p95"] < 0.0
    assert t8["planning"]["unique_public_scores"] == 4 and t8["execution"]["unique_public_scores"] == 4

    rep = m["reported_aggregates"]["tracks"]
    assert rep["planning"]["table3_rho_pub_priv"] == 0.69 and rep["planning"]["f4_rho"] == 0.62
    assert rep["planning"]["table3_max_rank_shift"] == 8 and rep["planning"]["f4_max_rank_shift"] == 6
    assert rep["execution"]["table3_max_rank_shift"] == 9 and rep["execution"]["f4_max_rank_shift"] == 8
    assert abs(rep["planning"]["table3_fisher_ci"]["ci_low"] - 0.3563) < 1e-4
    assert abs(rep["planning"]["table3_fisher_ci"]["ci_high"] - 0.8676) < 1e-4
    assert rep["execution"]["table3_fisher_ci"]["ci_low"] < 0 < rep["execution"]["table3_fisher_ci"]["ci_high"]
    assert rep["planning"]["table3_perm_p_two_sided"] < 0.01
    assert rep["execution"]["table3_perm_p_two_sided"] > 0.50
    assert m["submission_log"]["total_rows"] == 300
    assert m["submission_log"]["status_sum_equals_total"] is True
    assert m["submission_log"]["track_sum_equals_total"] is True


def test_pilot_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/leaderboards_pilot.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.leaderboards_pilot"],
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


def test_data_hashes_shapes_and_card():
    for name, sha in DATA_HASHES.items():
        p = DATA_DIR / name
        assert p.exists(), name
        assert hashlib.sha256(p.read_bytes()).hexdigest() == sha, name

    final = pd.read_csv(DATA_DIR / "final_teams.csv")
    assert list(final.columns) == ["rank", "team", "c_plan", "c_exec", "final_f"]
    assert len(final) == 11 and final["rank"].tolist() == list(range(1, 12))
    # Table 13 的 owner 列未复制（避免二次扩散账号名）
    assert "planning_owner" not in final.columns and "execution_owner" not in final.columns
    top8 = pd.read_csv(DATA_DIR / "top8_public_hidden.csv")
    assert list(top8.columns) == ["track", "slot", "public_score", "hidden_score"]
    assert len(top8) == 16
    assert top8.groupby("track").size().to_dict() == {"execution": 8, "planning": 8}

    rep = pd.read_csv(DATA_DIR / "reported_aggregates.csv")
    assert len(rep) == 2 and set(rep["track"]) == {"planning", "execution"}
    var = pd.read_csv(DATA_DIR / "scoring_variants.csv")
    assert len(var) == 4 and var.set_index("setting").loc["equal_track_weights", "margin"] == 0.398
    sub = pd.read_csv(DATA_DIR / "submission_log_summary.csv")
    assert len(sub) == 19 and dict(zip(sub["metric"], sub["value"]))["total_rows"] == 300

    card = (DATA_DIR / "DATA_CARD.md").read_text(encoding="utf-8")
    for needle in (
        "arXiv:2605.08518", "CC BY 4.0", "Apache-2.0",
        "2d66c7537feccae5a4f6b05ee7112336cde1a196",
        "c185ec107dfbab1b5cd6debd296bd08be8a49eb1e997c874c54c5bd8dfae5ec5",
        "不是比赛全量原始结果", "0.69", "0.62", "不能按 slot 跨 track", "Owner",
    ):
        assert needle in card, needle
    readme = (ROOT / "data/open/README.md").read_text(encoding="utf-8")
    for needle in ("cods2025_leaderboard", "2605.08518", "0.69", "Apache-2.0"):
        assert needle in readme, needle


def test_domain_triage_and_ledger_updated():
    tri = yaml.safe_load((ROOT / "frontier/domain_data_triage.yaml").read_text(encoding="utf-8"))
    assert tri["counts_expected"] == {
        "public_small_probe": 0, "needs_open_model": 18, "needs_private_or_large": 12,
    }
    assert len(tri["anchors"]) == 30 and LEADERBOARDS_ANCHOR not in tri["anchors"]
    counts = {k: sum(1 for v in tri["anchors"].values() if v["tier"] == k) for k in tri["counts_expected"]}
    assert counts == tri["counts_expected"]

    d = load("outputs/vApp/anchor_verification_levels.json")
    assert d["n_anchors"] == 134 and d["n_probed"] == 84 and d["n_probed_unique"] == 83 and d["n_probes"] == 83
    assert d["levels"] == {
        "cpu_mechanism_probe": 82, "analytic_probe_no_hardware": 2, "literature_anchor_not_in_lab": 50,
    }
    assert d["triage_counts"] == {
        "cpu_probe_candidate": 0, "needs_domain_data": 30,
        "needs_hardware_or_cluster": 15, "survey_or_position": 5,
    }
    assert d["triage_rows"] == 50 and d["triage_unique_anchors"] == 50
    assert d["domain_data_triage_counts"] == {
        "public_small_probe": 0, "needs_open_model": 18, "needs_private_or_large": 12,
    }
    assert d["probe_sources"][-1] == "outputs/vApp/paraphrase_robustness.json"
    rows = [r for r in d["anchors"] if r["anchor_id"] == LEADERBOARDS_ANCHOR]
    assert len(rows) == 1 and rows[0]["level"] == "cpu_mechanism_probe"
    assert rows[0]["probe_json"] == "outputs/vApp/leaderboards_pilot.json#probes.patel2026leaderboards"
    lit = [r for r in d["anchors"] if r["level"] == "literature_anchor_not_in_lab"]
    assert len(lit) == 50 and LEADERBOARDS_ANCHOR not in {r["anchor_id"] for r in lit}

    at = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    assert at["anchors"][LEADERBOARDS_ANCHOR]["resolved_in"] == "已进 Lab"
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert triage_md.count("| `") >= 50 and LEADERBOARDS_ANCHOR not in triage_md
    dom_md = (ROOT / "frontier/DOMAIN_DATA_TRIAGE.md").read_text(encoding="utf-8")
    assert "合计 30 条" in dom_md and f"| `{LEADERBOARDS_ANCHOR}` |" not in dom_md
    prio = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "50 条文献锚点" in prio and "30 领域数据" in prio


def test_appendix_j5_and_chapter_link():
    j = (ROOT / "docs/appendices/J_lab_boundary_questions.md").read_text(encoding="utf-8")
    for needle in ("J.5", "0.0004", "0.398", "0.1307", "0.7518", "0.3563", "CODS 榜单预测效度试点输出"):
        assert needle in j, needle
    assert "尚无外部试做数据" in j
    ch = (ROOT / "docs/volumes/v06/ch06.md").read_text(encoding="utf-8")
    for needle in ("CODS 榜单预测效度试点输出", "J.5", "CODS 2025", "0.69", "0.62"):
        assert needle in ch, needle