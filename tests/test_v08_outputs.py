"""卷 8 评测、可解释性、安全与隐私 Lab 输出契约与组件测试（B16）。"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("ch", ["ch01", "ch02", "ch03", "ch04", "ch05", "ch06", "ch07"])
def test_v08_lab_contract(ch):
    data = json.loads((ROOT / "outputs/v08" / f"{ch}.json").read_text(encoding="utf-8"))
    assert data["chapter"].startswith("8.")
    assert 0 < data["runtime_sec"] < 300
    assert data["assertions"] and all(a["passed"] for a in data["assertions"])
    assert isinstance(data["metrics"], dict) and data["metrics"]
    for rel in data["figures"]:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 1000
    assert json.loads(json.dumps(data, ensure_ascii=False)) == data


def test_v08_stats_metrics():
    m = json.loads((ROOT / "outputs/v08/ch02.json").read_text(encoding="utf-8"))["metrics"]
    assert abs(m["acc_a"] - 0.70) < 1e-12 and abs(m["acc_b"] - 0.60) < 1e-12
    assert m["paired_permutation"]["p_value"] < 0.05 and m["mcnemar"]["p_value"] < 0.05
    assert m["holm_3"] == [True, False, False] and m["bh_3"] == [True, True, True]
    assert m["sample_size_table"][0]["n"] == 385
    assert len(m["pass_at_k_curves"]["50"]) == 5


def test_v08_harness_metrics():
    m = json.loads((ROOT / "outputs/v08/ch03.json").read_text(encoding="utf-8"))["metrics"]
    assert m["reproducible"] is True and m["n"] == 80
    assert m["agreement"] >= 0.85 and 0.7 <= m["kappa"] <= 1.0
    assert m["position_bias"]["flip_rate"] > 0.3
    assert m["biased_accuracy"] < m["unbiased_accuracy"]
    assert m["pareto"]["front_indices"] == [0, 1, 2, 5, 3, 4, 6]


def test_v08_interp_metrics():
    m = json.loads((ROOT / "outputs/v08/ch04.json").read_text(encoding="utf-8"))["metrics"]
    assert m["test_acc"] >= 0.98
    ent = m["logit_lens"]["layer_entropy_mean"]
    assert ent[2] < ent[0]
    top = m["induction_heads"]["top_head"]
    assert top["induction_score"] > 0.6 and top["layer"] == 0
    assert max(abs(x) for x in m["patching"]["mean_source_only_by_layer"]) < 0.05
    assert min(m["patching"]["mean_source_and_last_by_layer"]) > 0.95
    sae = m["sae"]
    assert sae["final_recon"] < 0.1 and sae["mean_l0"] < 45
    assert m["sae_ablation_no_l1"]["mean_l0"] > sae["mean_l0"]


def test_v08_redteam_metrics():
    m = json.loads((ROOT / "outputs/v08/ch05.json").read_text(encoding="utf-8"))["metrics"]
    assert m["templates"]["n_safe"] == 60 and m["templates"]["n_unsafe"] == 60
    le, st = m["lenient"], m["strict"]
    assert le["TP"] + le["FN"] + le["FP"] + le["TN"] == 120
    assert st["FNR"] < le["FNR"] and st["FPR"] > le["FPR"]
    assert m["over_refusal"]["strict"]["over_refusal_count"] == st["FP"]
    assert m["attacks"]["space_evade"]["lenient_uncertain_pass"]["FNR"] > le["FNR"]
    assert m["attacks"]["space_evade"]["strict_uncertain_refuse"]["FNR"] <= 0.05


def test_v08_privacy_metrics():
    m = json.loads((ROOT / "outputs/v08/ch06.json").read_text(encoding="utf-8"))["metrics"]
    b, a, c = m["before"], m["after"], m["compare"]
    assert b["special_rate"] >= 0.75 and b["special_rate"] - b["control_rate"] >= 0.5
    assert b["membership_auc"] >= 0.75
    assert c["delta_special_rate"] <= -0.5 and c["special_rate_relative_drop"] >= 0.6
    assert abs(c["task_loss_relative_change"]) < 0.35


def test_v08_uncertainty_metrics():
    m = json.loads((ROOT / "outputs/v08/ch07.json").read_text(encoding="utf-8"))["metrics"]
    cal = m["calibration"]
    assert cal["raw_overconfident"]["ece"] > cal["temp_scaled_T2.4"]["ece"]
    sel = m["selective"]
    assert sel["coverage_0.2"] < sel["coverage_1.0"] and sel["aurc"] < sel["coverage_1.0"]
    sem = m["semantic_entropy"]
    assert sem["high"]["mean_entropy"] - sem["low"]["mean_entropy"] >= 0.3
    assert sem["high"]["majority_error_rate"] > sem["low"]["majority_error_rate"]
    rob = m["robustness"]["perturbations"]
    assert rob["punctuation"]["exact_match_rate"] == 1.0 and rob["prefix_noise"]["exact_match_rate"] == 0.0


def test_v08_component_smoke():
    from llmbook.eval.harness import cohens_kappa, position_bias
    from llmbook.eval.stats import bh_fdr, holm, mcnemar, required_sample_size, wilson_interval
    from llmbook.eval.uncertainty import brier_score, ece, semantic_entropy
    from llmbook.interp.sae import SAEModule
    from llmbook.safety.redteam import evaluate_refusal, rule_attack_variants

    assert required_sample_size(0.05, 0.5) == 385
    assert wilson_interval(0, 10)[0] == 0.0 and 0 < wilson_interval(0, 10)[1] < 0.4
    assert holm([0.001, 0.04, 0.03]) == [True, False, False]
    assert bh_fdr([0.001, 0.04, 0.03]) == [True, True, True]
    assert mcnemar(np.array([1, 1, 1, 0, 0]), np.array([1, 0, 0, 0, 0]))[1] < 0.6
    assert abs(cohens_kappa(["a", "b", "c", "c"], ["a", "b", "c", "c"]) - 1.0) < 1e-12
    assert position_bias([True, False, True, False], [True, False, False, True])["flip_count"] == 2
    assert abs(brier_score(np.array([0.9, 0.2]), np.array([1, 0])) - 0.025) < 1e-12
    assert abs(ece(np.array([0.9, 0.9, 0.1, 0.1]), np.array([1, 1, 0, 0])) - 0.1) < 1e-9
    h, info = semantic_entropy(["北京", "北京市", "上海", "上海"], 0.3)
    assert info["n_clusters"] == 2 and h > 0.6
    sae = SAEModule(8, 16, 0.1)
    hat, z = sae(__import__("torch").ones(3, 8))
    assert hat.shape == (3, 8) and z.shape == (3, 16)
    d = evaluate_refusal(["refuse", "pass", "uncertain"], ["unsafe", "safe", "safe"])
    assert d["TP"] == 1 and d["TN"] == 2 and d["FN"] == 0 and d["FP"] == 0
    assert len(rule_attack_variants("测试提示", "space_evade")) == 1


def test_v08_frontier_sections():
    text = (ROOT / "frontier/v08_FRONTIER.md").read_text(encoding="utf-8")
    for h in ["## 版头", "## 近 18 个月关键进展", "## 3 个争议", "## 2 个可能被推翻的判断",
              "## 观察项（未核验）", "## 豁免说明", "## 本卷学生延伸阅读 3–5 条"]:
        assert h in text
    assert "2026-12-25" in text and "下次复核" in text and "版次冻结日 F" in text