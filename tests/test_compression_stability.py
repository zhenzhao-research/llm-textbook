"""压缩稳定性实验：3.5 nema2026compression 的 16 块稳定性、LoRA 多 seed 与 CPU 系统观测补强审计。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMPRESSION_STABILITY_KEY = "nema2026compression_stability"
COMPRESSION_PILOT_SHA = "c8ed5759e7fb07e51c905a8479f54a486296a16994cb58af8582782f3193d0f0"


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_top_level_and_seven_assertions():
    d = load("outputs/vApp/compression_stability.json")
    assert d["lab"] == "compression_stability"
    assert d["seed"] == 50
    assert d["n_anchors"] == 0
    assert d["chapters"] == ["3.5"]
    assert d["assertions_total"] == 7 and d["assertions_passed"] == 7
    assert set(d["probes"]) == {COMPRESSION_STABILITY_KEY}
    p = d["probes"][COMPRESSION_STABILITY_KEY]
    assert p["anchor_id"] == "nema2026compression"
    assert p["chapter"] == "3.5"
    assert p["kind"] == "supplementary-stability-and-system-audit"
    assert p["source_compression_pilot_sha256"] == COMPRESSION_PILOT_SHA
    assert all(a["passed"] for a in p["assertions"])
    assert "不是新锚点" in p["boundary"]
    assert "GPU/集群/通信实测" in p["boundary"]


def test_block_stability_and_paired_diffs():
    p = load("outputs/vApp/compression_stability.json")["probes"][COMPRESSION_STABILITY_KEY]
    bs = p["block_stability"]
    assert bs["n_blocks"] == 16 and bs["eval_tokens"] == 2048
    assert bs["fold_spearman_min"] > 0.95
    assert bs["fold_spearman_vs_full"] == pytest.approx(
        [0.986813, 0.995604, 0.995604, 0.995604], abs=1e-6
    )
    assert all(v == 4 for v in bs["key_relation_folds_true"].values())
    expected_ranking = sorted(
        bs["per_config"].items(), key=lambda kv: kv[1]["ppl_from_mean_loss"]
    )
    assert [x["name"] for x in bs["full_ranking"]] == [k for k, _ in expected_ranking]
    assert [x["ppl"] for x in bs["full_ranking"]] == pytest.approx(
        [v["ppl_from_mean_loss"] for _, v in expected_ranking], abs=1e-6
    )

    cfg = bs["per_config"]
    assert cfg["baseline_fp32"]["ppl_from_mean_loss"] == pytest.approx(24.071732, abs=1e-6)
    assert cfg["int8_per_channel"]["ppl_from_mean_loss"] == pytest.approx(24.531917, abs=1e-6)
    assert cfg["nf4_b64"]["ppl_from_mean_loss"] == pytest.approx(32.415054, abs=1e-6)
    assert cfg["prune25_l1"]["ppl_from_mean_loss"] == pytest.approx(40.443343, abs=1e-6)
    assert cfg["lora_only_fp32"]["ppl_from_mean_loss"] == pytest.approx(23.285013, abs=1e-6)

    paired = p["paired_vs_baseline"]
    assert paired["int8_per_channel"]["delta_ppl_pct_geomean"] == pytest.approx(1.912, abs=1e-3)
    assert paired["int8_per_channel"]["ci95_excludes_zero"] is True
    assert paired["int8_dynamic_cpu"]["delta_ppl_pct_geomean"] == pytest.approx(211.3, abs=1e-3)
    assert paired["nf4_b64"]["delta_ppl_pct_geomean"] == pytest.approx(34.66, abs=1e-3)
    assert paired["prune25_l1"]["delta_ppl_pct_geomean"] == pytest.approx(68.012, abs=1e-3)
    assert paired["lora_only_fp32"]["delta_ppl_pct_geomean"] == pytest.approx(-3.268, abs=1e-3)
    assert paired["lora_only_fp32"]["ci95_excludes_zero"] is True


def test_lora_seed_sweep_signs_are_stable():
    p = load("outputs/vApp/compression_stability.json")["probes"][COMPRESSION_STABILITY_KEY]
    sweep = p["lora_seed_sweep"]
    assert sweep["seeds"] == [49, 50, 51]
    assert sweep["new_seeds_rerun"] == [50, 51]
    assert len(sweep["summary"]) == 5

    only = sweep["summary"]["lora_only_fp32"]
    assert only["ppl_by_seed"] == pytest.approx(
        {"49": 23.285013, "50": 23.286777, "51": 23.304153}, abs=1e-6
    )
    assert only["gain_sign_stable"] is True
    assert only["gain_pct_by_seed"] == pytest.approx(
        {"49": 3.268, "50": 3.261, "51": 3.189}, abs=1e-3
    )
    assert only["sd_ppl"] < 0.02

    compressed = {k: v for k, v in sweep["summary"].items() if k != "lora_only_fp32"}
    assert len(compressed) == 4
    for item in compressed.values():
        assert item["all_below_compressed_base"] is True
        assert item["all_above_fp32_baseline"] is True
        assert item["all_above_lora_only"] is True
        assert item["all_below_fp32_baseline"] is False

    prune = sweep["summary"]["prune25_then_lora"]
    nf4 = sweep["summary"]["nf4_then_lora"]
    assert prune["reduction_pct_by_seed_vs_compressed"] == pytest.approx(
        {"49": 9.24, "50": 9.23, "51": 9.483}, abs=1e-3
    )
    assert nf4["reduction_pct_by_seed_vs_compressed"] == pytest.approx(
        {"49": 5.696, "50": 5.766, "51": 5.874}, abs=1e-3
    )


def test_cpu_system_measurements_are_observed_not_speedup_claims():
    p = load("outputs/vApp/compression_stability.json")["probes"][COMPRESSION_STABILITY_KEY]
    sysc = p["system"]["configs"]
    expected = {
        "baseline_fp32",
        "int8_per_channel",
        "int8_dynamic_cpu",
        "nf4_b64",
        "prune25_l1",
        "nf4_then_prune25",
    }
    assert set(sysc) == expected

    base = sysc["baseline_fp32"]
    assert base["model_mem_mb"] == pytest.approx(538.06, abs=1e-3)
    for name in ("int8_per_channel", "nf4_b64", "prune25_l1", "nf4_then_prune25"):
        assert sysc[name]["model_mem_mb"] == pytest.approx(538.06, abs=1e-3)
    assert sysc["int8_dynamic_cpu"]["model_mem_mb"] == pytest.approx(113.387, abs=1e-3)

    for item in sysc.values():
        assert item["peak_rss_mb"] > 300
        assert item["prefill_128_ms_median"] > 0
        assert item["generate_16_tokens_ms_median"] > 0
        assert item["new_tokens_seen"] == [16, 16, 16]

    # 剪枝/fake quant 的模型张量内存不变；峰值 RSS 受临时副本/掩码/分配器影响，不能据此声称省内存。
    assert sysc["prune25_l1"]["peak_rss_mb"] > 2_500
    assert sysc["nf4_then_prune25"]["peak_rss_mb"] > 2_500
    assert "RSS includes Python/PyTorch" in sysc["baseline_fp32"]["measurement_note"]


def test_does_not_change_anchor_ledger():
    d = load("outputs/vApp/anchor_verification_levels.json")
    assert d["n_anchors"] == 134
    assert d["n_probed"] == 84
    assert d["n_probed_unique"] == 83
    assert d["n_probes"] == 83
    assert d["levels"] == {
        "cpu_mechanism_probe": 82,
        "analytic_probe_no_hardware": 2,
        "literature_anchor_not_in_lab": 50,
    }
    assert d["domain_data_triage_counts"] == {
        "public_small_probe": 0,
        "needs_open_model": 18,
        "needs_private_or_large": 12,
    }
    assert d["probe_sources"][-1] == "outputs/vApp/paraphrase_robustness.json"
