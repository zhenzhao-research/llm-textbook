"""卷 9 行业与前沿 Lab 输出契约、组件与前沿章节测试（B25）。"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
CHJS = ["ch01", "ch02", "ch03", "ch04", "ch05", "ch06"]
H2 = ["## 定位与先修", "## 学习目标", "## 知识点清单", "## 核心公式与推导", "## Lab 规格", "## 常见误区",
      "## 习题", "## 论文地图（v2.3）", "## 章末验收", "## 衔接"]


@pytest.mark.parametrize("ch", CHJS)
def test_v09_lab_contract(ch):
    data = json.loads((ROOT / "outputs/v09" / f"{ch}.json").read_text(encoding="utf-8"))
    assert data["chapter"].startswith("9.")
    assert 0 < data["runtime_sec"] < 300
    assert data["assertions"] and all(a["passed"] for a in data["assertions"])
    arts = data.get("artifacts") or data["figures"]
    for rel in arts:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 50
    assert json.loads(json.dumps(data, ensure_ascii=False)) == data


@pytest.mark.parametrize("ch", CHJS)
def test_v09_chapter_markdown_contract(ch):
    text = (ROOT / "docs/volumes/v09" / f"{ch}.md").read_text(encoding="utf-8")
    for h in H2:
        assert h in text, (ch, h)
    for bad in ("[待查]", "TBD", "TODO", "待补"):
        assert bad not in text


def test_v09_risk_metrics():
    m = json.loads((ROOT / "outputs/v09/ch01.json").read_text(encoding="utf-8"))["metrics"]
    assert 0.8 < m["roc_auc"] < 0.95 and 0.25 < m["pr_auc"] < 0.55
    sc = m["sampling_calibration"]
    assert sc["ece_adjusted"] < sc["ece_raw"] - 0.05 and sc["pr_adjusted"] >= sc["pr_raw"] - 1e-12
    dl = m["label_delay_gap"]
    assert dl["true_positives_missing"] > 0 and dl["mature_only_FNR"] < dl["oracle_FNR"]
    tc = m["threshold_costs"]
    assert tc["best_cost"]["threshold"] < 0.5 and tc["best_cost"]["expected_cost"] < tc["at_0.5"]["expected_cost"]
    assert tc["best_cost"]["expected_cost"] <= tc["best_accuracy"]["expected_cost"]
    curve = m["routing_curve"]
    assert curve[-1]["miss_rate_overall"] <= curve[0]["miss_rate_overall"]
    assert curve[-1]["cost_per_item"] < curve[0]["cost_per_item"]


def test_v09_adversarial_metrics():
    d = json.loads((ROOT / "outputs/v09/ch02.json").read_text(encoding="utf-8"))
    before = d["metrics_before"]
    assert before["AUROC"] > 0.95 and before["F1"] > 0.90
    after, gaps = d["metrics_after"], d["robustness_gap"]
    assert after["synonym"]["F1"] < 0.1 and gaps["synonym"]["gap_F1"] > 0.5
    assert before["AUROC"] > after["synonym"]["AUROC"] > after["reorder"]["AUROC"] > after["noise"]["AUROC"]
    assert gaps["noise"]["gap_AUROC"] >= 0.25
    assert d["sequence_signal"]["AUROC"] > 0.9 and d["sequence_signal"]["bot_mean_cv"] < 0.2


def test_v09_codesandbox_metrics():
    d = json.loads((ROOT / "outputs/v09/ch03.json").read_text(encoding="utf-8"))
    assert len(d["per_problem"]) == 20 and d["n_candidates_total"] == 200
    assert d["pass_at_1"] < d["pass_at_10"] and abs(d["pass_at_1"] - 0.545) < 1e-9
    fb = d["failure_breakdown"]
    assert fb["passed"] > 0 and fb["failed"] > 0 and fb["timeout"] > 0 and fb["crash"] > 0 and fb["network_blocked"] > 0
    pr = {k: v["status"] for k, v in d["probes"].items()}
    assert pr["timeout"] == "timeout" and pr["crash"] == "crash" and pr["memory"] == "crash"
    assert pr["network_blocked"] == "network_blocked" and pr["forbidden"] == "forbidden"
    assert d["reference_verification"]["reference_statuses"].count("passed") == 20
    assert d["reference_verification"]["wrong_statuses"].count("failed") == 20
    assert abs(d["pass_at_k_checks"]["n10_c3_k2"] - 0.5333333333) < 1e-6
    assert d["per_problem"][-1]["c_passed"] == 0 and d["per_problem"][-1]["pass_at_k"] == 0.0


def test_v09_science_metrics():
    d = json.loads((ROOT / "outputs/v09/ch04.json").read_text(encoding="utf-8"))
    assert len(d["verified"]) == 25 and d["wrong"] == ["q16", "q23", "q27"] and d["uncertain"] == ["q29", "q30"]
    assert abs(d["verified_rate"] - 25 / 30) < 1e-12
    assert len(d["tool_trace"]) == 30 and sum(t["closed_loop"] for t in d["tool_trace"]) == 25
    assert all(t["closed_loop"] == (t["verdict"] == "对") for t in d["tool_trace"])
    assert d["unit_cases"][1]["verdict"] == "不确定" and d["unit_cases"][2]["verdict"] == "错"
    assert d["unit_cases"][3]["verdict"] == "不确定"
    assert len(d["repro_checklist"]) >= 10


def test_v09_frontier_cards():
    d = json.loads((ROOT / "outputs/v09/ch05.json").read_text(encoding="utf-8"))
    assert d["review_date"] == "截至 2026-12" and d["next_review_due"] == "2027-03"
    assert len(d["cards"]) == 8 and len(d["falsifiable_questions"]) == 8
    assert set(d["status_summary"]) == {"共识", "争议", "可能被推翻"} and all(v > 0 for v in d["status_summary"].values())
    assert all(c["verified_at"] == "截至 2026-12" and c["review_due"] == "2027-03" for c in d["cards"])
    assert all(p["rejected"] for p in d["validation_probes"].values())


def test_v09_repro_metrics():
    d = json.loads((ROOT / "outputs/v09/ch06.json").read_text(encoding="utf-8"))
    r = d["repro"]
    assert r["abs_diff"]["pass_at_1"] < 1e-12 and r["abs_diff"]["pass_at_10"] < 1e-12
    assert r["per_problem_match"] == 20 and r["status_match"] == 20 and r["within_interval"] is True
    eff = d["effect_size_ci"]
    assert eff["mean_diff"] < 0 and eff["ci_excludes_zero"] and eff["ci_high"] < 0
    assert d["ablation"]["flipped"] == 16 and d["ablation"]["changed_problems"] > 0
    sr = d["self_review"]
    assert len(sr["dimensions"]) == 5 and sr["ready_for_review"] and sr["all_have_evidence"]
    assert d["self_review_probe"]["rejected"] is True
    assert len(d["repro_checklist"]) == 8 and all(c["target_exists"] for c in d["repro_checklist"])
    for rel in ["outputs/v09/review_self_assessment.md", "outputs/v09/repro/run_repro.py", "outputs/v09/repro/repro.sh",
                "outputs/v09/repro/environment.txt", "outputs/v09/repro/seeds.json", "outputs/v09/repro/metrics.json",
                "outputs/v09/repro/README.md", "outputs/v09/repro/review_self_assessment.md"]:
        assert (ROOT / rel).is_file()


def test_v09_component_smoke():
    from llmbook.domain.adversarial import paraphrase, robustness_gap, statistical_features
    from llmbook.domain.codesandbox import pass_at_k, scan_source
    from llmbook.domain.frontier import is_falsifiable, reading_card
    from llmbook.domain.repro import effect_size_ci, repro_checklist, review_self_assessment
    from llmbook.domain.risk import prior_shift, roc_auc
    from llmbook.domain.science import verify_answer

    assert len(statistical_features("首先，明确目标；其次，制定计划；最后，评估结果。")) == 11
    assert paraphrase("首先，明确目标", "synonym").startswith("第一")
    assert robustness_gap({"AUROC": 0.9, "F1": 0.8}, {"AUROC": 0.7, "F1": 0.5})["gap_AUROC"] == pytest.approx(0.2)
    assert pass_at_k(10, 3, 2) == pytest.approx(8 / 15)
    assert pass_at_k(10, 1, 10) == 1.0 and pass_at_k(10, 0, 1) == 0.0
    assert scan_source("import socket\n")[0] == "network_blocked"
    assert scan_source("import subprocess\n")[0] == "forbidden" and scan_source("def f(x):\n    return x\n") is None
    assert verify_answer("x**2 - 5*x + 6 = 0", "[2, 3]")["verdict"] == "对"
    assert verify_answer("x**2 - 5*x + 6 = 0", "2")["verdict"] == "不确定"
    assert verify_answer("x**2", "x")["verdict"] == "错"
    assert is_falsifiable("若准确率低于基线，则该主张被削弱。")
    good = dict(title="测试卡片标题", date="2026-12", consensus_state="争议", claims=["这是一条长度足够的测试主张。"],
                evidence=[{"source": "arXiv:0000.00000"}], falsifier=["若准确率低于基线，则该主张被削弱。"])
    assert reading_card(**good)["verified_at"] == "截至 2026-12"
    with pytest.raises(ValueError):
        reading_card(**{**good, "consensus_state": "支持"})
    eff = effect_size_ci([0.5, 0.7, 0.6, 0.8], [0.4, 0.5, 0.5, 0.6])
    assert eff["mean_diff"] == pytest.approx(0.15) and eff["ci_low"] > 0
    assert len(repro_checklist()) == 8
    with pytest.raises(ValueError):
        review_self_assessment({"title": "x", "dimensions": {k: {"assessment": "效果良好，值得发表。", "score": 4, "evidence": "好"}
                                                             for k in ["novelty", "reliability", "clarity", "reproducibility", "limitations"]}})
    assert roc_auc(np.array([0, 0, 1, 1]), np.array([0.1, 0.4, 0.35, 0.8])) == pytest.approx(0.75)
    p_down = prior_shift(np.array([0.2, 0.8]), 0.3, 0.1)
    p_up = prior_shift(p_down, 0.1, 0.3)
    assert p_down[0] < 0.2 and p_down[1] < 0.8 and np.allclose(p_up, [0.2, 0.8], atol=1e-9)


def test_v09_frontier_sections():
    text = (ROOT / "frontier/v09_FRONTIER.md").read_text(encoding="utf-8")
    for h in ["## 版头", "## 近 18 个月关键进展", "## 3 个争议", "## 2 个可能被推翻的判断",
              "## 观察项（未核验）", "## 豁免说明", "## 本卷学生延伸阅读 3–5 条"]:
        assert h in text
    assert "2026-12-25" in text and "下次复核" in text and "版次冻结日 F" in text
    for key in ["cortes2026deferral", "kothandaraman2026paar", "shportko2026paraphrase", "koike2025detectormia",
                "barakat2026passk", "zhao2026cgmia", "xu2025patternaware", "hsiang2026leandojov2",
                "velasco2026ttcgames", "chen2026worldmodelroadmap", "xu2026scalingrepro", "coakley2026openairepro"]:
        assert key in text