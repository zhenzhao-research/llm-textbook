"""B52：9.2 shportko2026paraphrase 的 HC3 改写攻击鲁棒性机制试点。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
KEY = "shportko2026paraphrase"


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def probe():
    return load("outputs/vApp/b52_paraphrase_robustness.json")["probes"][KEY]


def test_b52_top_level_and_seven_assertions():
    d = load("outputs/vApp/b52_paraphrase_robustness.json")
    assert d["lab"] == "b52_paraphrase_robustness"
    assert d["seed"] == 52
    assert d["n_anchors"] == 1
    assert d["chapters"] == ["9.2"]
    assert d["assertions_total"] == 7 and d["assertions_passed"] == 7
    assert set(d["probes"]) == {KEY}
    p = d["probes"][KEY]
    assert p["anchor_id"] == KEY and p["chapter"] == "9.2"
    assert p["kind"] == "cpu_mechanism_probe"
    assert all(a["passed"] for a in p["assertions"])
    assert "不是论文的 RoBERTa/Binoculars" in p["boundary"]
    assert "没有 ASR/人评语义保持验证" in p["boundary"]
    assert "不能声称 SOTA" in p["boundary"]


def test_b52_provenance_public_data_and_models():
    p = probe()
    pr = p["provenance"]
    data = pr["data"]
    assert data["license"] == "CC BY-SA 4.0"
    assert data["sha256"] == "4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664"
    assert data["bytes"] == 2910828 and data["n_questions"] == 1187
    assert data["n_valid_pairs"] == 964 and data["dropped_short_pairs"] == 223
    assert data["split_pairs"] == {"train": 764, "val": 100, "test": 100, "unused": 0}
    assert data["question_disjoint_splits"] is True
    assert data["label_counts"] == {
        "train": {"human": 764, "ai": 764},
        "val": {"human": 100, "ai": 100},
        "test": {"human": 100, "ai": 100},
    }
    for split in ("train", "val", "test"):
        assert data["length_stats"][split]["mean_abs_pair_len_diff"] < 5.0
    qm = pr["paraphrase_model"]
    assert qm["license"] == "Apache-2.0"
    assert qm["gguf_repo_id"] == "Qwen/Qwen2.5-1.5B-Instruct-GGUF"
    assert qm["gguf_revision"] == "91cad51170dc346986eccefdc2dd33a9da36ead9"
    assert qm["gguf_bytes"] == 1117320736
    assert qm["gguf_sha256"] == "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
    assert qm["temperature"] == 0.25 and qm["top_p"] == 0.9 and qm["seed"] == 52
    de = pr["detectors"]
    assert de["tfidf_logreg"]["feature_dim"] == 13000 and de["tfidf_logreg"]["alpha"] == 1.0
    assert de["stylometric_rf"]["n_features"] == 16 and de["stylometric_rf"]["n_estimators"] == 200
    assert de["distilbert_ft"]["model"] == "distilbert/distilbert-base-uncased"
    assert de["distilbert_ft"]["license"] == "Apache-2.0"
    assert de["distilbert_ft"]["n_params"] == 66955010
    assert de["distilbert_ft"]["epochs"] == 2 and de["distilbert_ft"]["max_length"] == 128
    assert de["ensemble_avg"]["members"] == ["tfidf_logreg", "stylometric_rf", "distilbert_ft"]


def test_b52_clean_detectors_are_well_above_chance():
    p = probe()
    clean = p["clean_metrics"]
    assert clean["tfidf_logreg"]["auroc"] == pytest.approx(0.8903, abs=1e-4)
    assert clean["stylometric_rf"]["auroc"] == pytest.approx(0.9434, abs=1e-4)
    assert clean["distilbert_ft"]["auroc"] == pytest.approx(0.9721, abs=1e-4)
    assert clean["ensemble_avg"]["auroc"] == pytest.approx(0.9791, abs=1e-4)
    for name, m in clean.items():
        assert m["auroc"] >= 0.80 and m["accuracy"] >= 0.70
        assert m["auroc_ci95"][0] <= m["auroc"] <= m["auroc_ci95"][1]
        assert m["threshold"] == p["thresholds_val_tuned"][name]
    assert clean["ensemble_avg"]["f1"] == pytest.approx(0.941748, abs=1e-6)
    assert clean["ensemble_avg"]["accuracy"] == pytest.approx(0.94, abs=1e-6)


def test_b52_paraphrase_is_substantive_and_not_degenerate():
    q = probe()["paraphrase_quality"]
    assert q["n"] == 200
    assert q["empty_count"] == 0 and q["exact_match_count"] == 0
    assert q["word_jaccard_mean"] == pytest.approx(0.712194, abs=1e-6)
    assert q["word_jaccard_median"] == pytest.approx(0.723011, abs=1e-6)
    assert q["word_jaccard_p10"] == pytest.approx(0.5275, abs=1e-6)
    assert q["char_3gram_jaccard_mean"] == pytest.approx(0.677568, abs=1e-6)
    assert q["char_length_ratio_mean"] == pytest.approx(1.068643, abs=1e-6)
    assert q["word_length_ratio_mean"] == pytest.approx(1.016471, abs=1e-6)
    assert q["very_short_ratio"] == 0.0
    assert len(q["examples"]) == 5
    assert all(e["orig"] and e["paraphrase"] for e in q["examples"])


def test_b52_paraphrase_degrades_all_detectors_and_changes_rank():
    p = probe()
    att = p["attacked_metrics"]
    assert att["tfidf_logreg"]["auroc"] == pytest.approx(0.7575, abs=1e-4)
    assert att["stylometric_rf"]["auroc"] == pytest.approx(0.8194, abs=1e-4)
    assert att["distilbert_ft"]["auroc"] == pytest.approx(0.8991, abs=1e-4)
    assert att["ensemble_avg"]["auroc"] == pytest.approx(0.8871, abs=1e-4)
    gaps = p["gaps"]
    assert gaps["tfidf_logreg"]["auroc_gap"] == pytest.approx(0.1328, abs=1e-4)
    assert gaps["stylometric_rf"]["auroc_gap"] == pytest.approx(0.124, abs=1e-4)
    assert gaps["distilbert_ft"]["auroc_gap"] == pytest.approx(0.073, abs=1e-4)
    assert gaps["ensemble_avg"]["auroc_gap"] == pytest.approx(0.092, abs=1e-4)
    for name, g in gaps.items():
        assert g["auroc_gap"] > 0 and g["accuracy_gap"] > 0
        assert g["paired"]["auroc_gap_ci95"][0] > 0
        assert g["paired"]["accuracy_gap_ci95"][0] > 0
        assert 0.0 <= g["attack_success_rate_conditional_on_clean_correct"] <= 1.0
    assert gaps["ensemble_avg"]["attack_success_rate_conditional_on_clean_correct"] == pytest.approx(
        0.196809, abs=1e-6
    )
    tr = p["tradeoff"]
    assert tr["clean_rank_by_auroc"] == ["ensemble_avg", "distilbert_ft", "stylometric_rf", "tfidf_logreg"]
    assert tr["attacked_rank_by_auroc"] == ["distilbert_ft", "ensemble_avg", "stylometric_rf", "tfidf_logreg"]
    assert tr["mean_auroc_gap"] == pytest.approx(0.10545, abs=1e-6)
    assert tr["mean_accuracy_gap"] == pytest.approx(0.14375, abs=1e-6)
    assert tr["strongest_clean_detector"] == "ensemble_avg"
    assert tr["weakest_clean_detector"] == "tfidf_logreg"


def test_b52_bootstrap_tail_rates_and_assertions_recorded():
    p = probe()
    for name, clean in p["clean_metrics"].items():
        att = p["attacked_metrics"][name]
        for m in (clean, att):
            for k in ("fpr_human_to_ai", "fnr_ai_to_human", "tpr_ai"):
                assert 0.0 <= m[k] <= 1.0
            assert m["auroc_ci95"][0] <= m["auroc"] <= m["auroc_ci95"][1]
        assert att["fpr_human_to_ai"] >= 0.0 and att["fnr_ai_to_human"] >= 0.0
    detail = next(
        a["detail"]
        for a in p["assertions"]
        if a["name"] == "performance_resilience_tradeoff_recorded"
    )
    assert detail["strongest_clean"] == "ensemble_avg"
    assert detail["strongest_clean_auroc_gap"] == pytest.approx(0.092, abs=1e-4)
    degraded = next(
        a["detail"] for a in p["assertions"] if a["name"] == "paraphrase_degrades_most_detectors"
    )
    assert set(degraded["degraded_detectors"]) == {
        "tfidf_logreg", "stylometric_rf", "distilbert_ft", "ensemble_avg"
    }
    assert degraded["mean_auroc_gap"] == pytest.approx(0.10545, abs=1e-6)
    prov = next(
        a["detail"]
        for a in p["assertions"]
        if a["name"] == "provenance_public_data_models_and_length_matched_split"
    )
    assert prov["n_valid_pairs"] == 964
    assert prov["split_pairs"]["test"] == 100


def test_b52_ledger_and_docs_synced():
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
    assert d["probe_sources"][-1] == "outputs/vApp/b52_paraphrase_robustness.json"
    triage = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    assert triage["anchors"][KEY]["resolved_in"] == "已进 Lab"
    domain = yaml.safe_load((ROOT / "frontier/domain_data_triage.yaml").read_text(encoding="utf-8"))
    assert KEY not in domain["anchors"]
    assert domain["counts_expected"]["needs_open_model"] == 18
    j = (ROOT / "docs/appendices/J_lab_boundary_questions.md").read_text(encoding="utf-8")
    assert "## J.9 9.2 改写攻击鲁棒性" in j and "累计 **9 道**" in j
    schema = (ROOT / "docs/OUTPUT_SCHEMA.md").read_text(encoding="utf-8")
    assert "## 7. 前沿与公开数据实验输出" in schema and "HC3 改写攻击鲁棒性" in schema
    index = (ROOT / "docs/EXPERIMENT_INDEX.md").read_text(encoding="utf-8")
    assert "HC3 改写攻击鲁棒性试点" in index and "9.2" in index
    ch = (ROOT / "docs/volumes/v09/ch02.md").read_text(encoding="utf-8")
    assert "改写实验 A" in ch and "shportko2026paraphrase" in ch