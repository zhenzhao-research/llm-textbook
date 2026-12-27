"""tiny-SAE steering 试点：8.4 jorgensen2026saesteer 的 tiny-SAE steering 机制试点。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
KEY = "jorgensen2026saesteer"


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def probe():
    return load("outputs/vApp/sae_steering_pilot.json")["probes"][KEY]


def test_top_level_and_seven_assertions():
    d = load("outputs/vApp/sae_steering_pilot.json")
    assert d["lab"] == "sae_steering_pilot"
    assert d["seed"] == 51
    assert d["n_anchors"] == 1
    assert d["chapters"] == ["8.4"]
    assert d["assertions_total"] == 7 and d["assertions_passed"] == 7
    assert set(d["probes"]) == {KEY}
    p = d["probes"][KEY]
    assert p["anchor_id"] == KEY and p["chapter"] == "8.4"
    assert p["kind"] == "cpu-open-model-sae-steering-pilot"
    assert all(a["passed"] for a in p["assertions"])
    assert "不是论文 AxBench 全量复现" in p["boundary"]
    assert "无 LoRA 参考" in p["boundary"]
    assert "不声称" in p["boundary"]


def test_provenance_and_public_sae_license_audit():
    p = probe()
    assert p["data"]["wikitext2"]["sha256"] == (
        "4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b"
    )
    model = p["data"]["model"]
    assert model["model_id"] == "HuggingFaceTB/SmolLM2-135M"
    assert model["license"] == "Apache-2.0"
    assert model["n_params"] == 134_515_008
    assert model["layer"] == 15 and model["hidden_size"] == 576
    assert model["model_files_sha256"]["model.safetensors"].startswith("80521b40")
    audit = p["data"]["public_sae_audit"]
    assert audit["repo_id"] == "EleutherAI/sae-SmolLM2-135M-64x"
    assert audit["readme_license_field"] is None
    assert audit["license_status"] == "not_declared_in_hf_model_card"
    assert len(audit["layers"]) == 10
    assert audit["sae_file_bytes_per_layer"] == 170_019_400
    assert "not_loaded" in audit["decision"]
    assert p["design"]["d_dict"] == 2304 and p["design"]["ks"] == [8, 32]
    assert p["data"]["wikitext2"]["n_sae_tokens_activations"] == 12371
    assert p["data"]["wikitext2"]["n_selection_prompts"] == 400
    assert p["data"]["wikitext2"]["n_eval_prompts"] == 200
    assert p["data"]["wikitext2"]["n_control_prompts"] == 200


def test_sae_reconstruction_and_selection():
    p = probe()
    k8, k32 = p["sae"]["k8"], p["sae"]["k32"]
    assert k8["train_recon"]["mean_l0"] == 8.0 and k32["train_recon"]["mean_l0"] == 32.0
    assert k8["train_recon"]["explained_var"] == pytest.approx(0.668339, abs=1e-6)
    assert k32["train_recon"]["explained_var"] == pytest.approx(0.755393, abs=1e-6)
    assert k8["holdout_recon"]["explained_var"] == pytest.approx(0.498932, abs=1e-6)
    assert k32["holdout_recon"]["explained_var"] == pytest.approx(0.60036, abs=1e-6)
    assert k8["train_recon"]["dead_features"] == 54
    assert k32["train_recon"]["dead_features"] == 0
    assert k8["selection"]["feature_index"] == 1850
    assert k32["selection"]["feature_index"] == 19
    assert k8["selection"]["train_auroc_oriented"] == pytest.approx(0.687562, abs=1e-6)
    assert k32["selection"]["train_auroc_oriented"] == pytest.approx(0.73635, abs=1e-6)
    assert k8["selection"]["eligible_features"] == 21
    assert k32["selection"]["eligible_features"] == 75
    assert len(k8["random_features"]) == 3 and k32["random_features"] == []


def test_k8_steering_dose_and_sign_reversal():
    p = probe()
    k8 = p["steering"]["curve"]["k8"]
    assert k8["causal_calibration"]["causal_orientation_sign"] == -1.0
    assert k8["causal_calibration"]["raw_concept_shift_at_alpha_1_train"] == pytest.approx(
        -0.010009, abs=1e-6
    )
    a = k8["per_alpha"]
    assert a["1.0"]["mean"] == pytest.approx(0.010219, abs=1e-6)
    assert a["1.0"]["ci95_low"] == pytest.approx(0.009237, abs=1e-6)
    assert a["1.0"]["ci95_high"] == pytest.approx(0.0112, abs=1e-6)
    assert a["-1.0"]["mean"] == pytest.approx(-0.010893, abs=1e-6)
    assert a["0.5"]["mean"] == pytest.approx(0.005194, abs=1e-6)
    assert a["2.0"]["mean"] == pytest.approx(0.019755, abs=1e-6)
    assert a["2.0"]["mean"] > a["1.0"]["mean"] > a["0.5"]["mean"] > 0
    assert a["1.0"]["auroc_post"] == pytest.approx(0.6803, abs=1e-4)
    assert a["1.0"]["accuracy_post"] == pytest.approx(0.655, abs=1e-3)


def test_baselines_random_and_specificity_are_reported_honestly():
    p = probe()
    c = p["steering"]["curve"]
    k8 = c["k8"]["per_alpha"]["1.0"]["mean"]
    md = c["mean_diff"]["per_alpha"]["1.0"]
    lp = c["linear_probe"]["per_alpha"]["1.0"]
    assert md["mean"] == pytest.approx(0.017991, abs=1e-6)
    assert lp["mean"] == pytest.approx(0.003619, abs=1e-6)
    assert md["ci95_low"] > 0 and lp["ci95_low"] > 0
    rs = p["steering"]["random_summary"]
    assert rs["n"] == 3
    assert rs["mean_shift_at_alpha_1"] == pytest.approx(0.016283, abs=1e-6)
    assert rs["max_abs_shift_at_alpha_1"] == pytest.approx(0.033455, abs=1e-6)
    assert k8 < rs["mean_shift_at_alpha_1"] < md["mean"]
    assert c["k8"]["control_at_alpha_1"]["mean"] == pytest.approx(0.028624, abs=1e-6)
    assert c["k8"]["selectivity_at_alpha_1"] == pytest.approx(-0.018405, abs=1e-6)
    assert c["mean_diff"]["selectivity_at_alpha_1"] == pytest.approx(0.01822, abs=1e-6)
    detail = next(
        a["detail"]
        for a in p["assertions"]
        if a["name"] == "simple_baselines_shift_and_random_direction_comparison_recorded"
    )
    assert detail["sae_k8_shift_exceeds_random_mean"] is False
    assert "no claim" in detail["note"]


def test_ppl_side_effect_baseline_matches_compression_pilot():
    p = probe()
    ppl = p["ppl_side_effect"]
    assert ppl["eval_blocks"] == 16 and ppl["eval_tokens"] == 2048
    assert ppl["baseline_ppl"] == pytest.approx(24.071733, abs=1e-6)
    assert ppl["baseline_matches_compression_pilot_abs_diff"] == pytest.approx(1e-6, abs=1e-9)
    st = ppl["steering_at_alpha_1"]
    assert st["k8"]["ppl"] == pytest.approx(24.045603, abs=1e-6)
    assert st["k32"]["ppl"] == pytest.approx(24.087598, abs=1e-6)
    assert st["mean_diff"]["ppl"] == pytest.approx(24.086868, abs=1e-6)
    assert st["linear_probe"]["ppl"] == pytest.approx(24.052318, abs=1e-6)
    for v in st.values():
        assert abs(v["ppl_delta_pct_vs_base"]) < 0.2


def test_ledger_and_docs_synced():
    d = load("outputs/vApp/anchor_verification_levels.json")
    assert d["n_anchors"] == 134
    assert d["n_probed"] == 84 and d["n_probed_unique"] == 83 and d["n_probes"] == 83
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
    assert d["domain_data_triage_counts"] == {
        "public_small_probe": 0,
        "needs_open_model": 18,
        "needs_private_or_large": 12,
    }
    assert d["probe_sources"][-1] == "outputs/vApp/paraphrase_robustness.json"
    triage = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    assert triage["anchors"][KEY]["resolved_in"] == "已进 Lab"
    domain = yaml.safe_load((ROOT / "frontier/domain_data_triage.yaml").read_text(encoding="utf-8"))
    assert KEY not in domain["anchors"]
    assert domain["counts_expected"]["needs_open_model"] == 18
    j = (ROOT / "docs/appendices/J_lab_boundary_questions.md").read_text(encoding="utf-8")
    assert "## J.8 8.4 tiny-SAE steering" in j and "第 17–23 节" in j
    schema = (ROOT / "docs/OUTPUT_SCHEMA.md").read_text(encoding="utf-8")
    assert "## 7. 前沿与公开数据实验输出" in schema and "tiny-SAE steering" in schema
    readme = (ROOT / "docs/README_DETAILED.md").read_text(encoding="utf-8")
    assert "EXPERIMENT_INDEX.md" in readme and "v2.3-E1" in readme