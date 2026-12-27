"""PROTOCOL_REPLICATION：9.2 改写攻击协议纠正（严格 AI-only）、T5 第二改写器与 NLI 语义保持。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KEY = "shportko2026paraphrase"
PROTOCOL_REPLICATION = "outputs/vApp/paraphrase_protocol_replication.json"
ROBUSTNESS = "outputs/vApp/paraphrase_robustness.json"


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def probe():
    return load(PROTOCOL_REPLICATION)["probes"][KEY]


def test_top_level_and_eight_assertions():
    d = load(PROTOCOL_REPLICATION)
    assert d["lab"] == "paraphrase_protocol_replication"
    assert d["seed"] == 53 and d["paraphrase_robustness_seed"] == 52
    assert d["n_anchors"] == 0 and d["chapters"] == ["9.2"]
    assert d["assertions_total"] == 8 and d["assertions_passed"] == 8
    p = d["probes"][KEY]
    assert p["kind"] == "cpu_mechanism_probe_extension"
    assert all(a["passed"] for a in p["assertions"])
    assert "both-sides" in p["protocol_correction"]["paraphrase_robustness_actual_protocol"]
    assert p["protocol_correction"]["human_unchanged"] is True
    assert "不是论文 RoBERTa/Binoculars" in p["boundary"]
    assert "NLI" in p["boundary"]


def test_strict_ai_only_protocol_and_provenance():
    p = probe()
    pc = p["protocol_correction"]
    assert pc["human_unchanged"] is True
    assert pc["human_unchanged_count"] == 100
    assert pc["n_ai_changed"] == 100
    assert pc["paraphrase_robustness_json_sha256"] == "0f9fb6b3b47c881555f1f7884d0187cb13eec92204cebae2eb29fb593adaabea"
    pr = p["provenance"]
    assert pr["data"]["sha256"] == "4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664"
    assert pr["data"]["n_valid_pairs"] == 964 and pr["data"]["n_questions"] == 1187
    assert pr["t5"]["license"] == "MIT" and pr["t5"]["revision"] == "0cdb80ebd842247aad0359d91d953a9c6f651a93"
    assert pr["t5"]["bytes"] == 891646390
    assert pr["t5"]["sha256"]["model.safetensors"] == "f4a7d691b8add83ca47dc6da06256e97126a06095528e8fc9c7cb29d652f698a"
    assert pr["nli"]["license"] == "Apache-2.0" and pr["nli"]["revision"] == "a150876415327c80daeff35ca6f68f5ed8cf5c24"
    assert pr["nli"]["bytes"] == 283353172
    assert pr["nli"]["sha256"]["model.safetensors"] == "4e4fc4977f8d29d2a164255c8f69b9d6c158deeb309bb5e70445b94666ccd9e9"


def test_clean_metrics_reproduce_paraphrase_robustness():
    p = probe()["probes"] if "probes" in probe() else probe()
    paraphrase_robustness = load(ROBUSTNESS)["probes"][KEY]
    for det, m in p["clean_metrics"].items():
        assert m["auroc"] == pytest.approx(paraphrase_robustness["clean_metrics"][det]["auroc"], abs=1e-6)
        assert m["accuracy"] == pytest.approx(paraphrase_robustness["clean_metrics"][det]["accuracy"], abs=1e-6)
        assert m["threshold"] == paraphrase_robustness["clean_metrics"][det]["threshold"]
    assert p["provenance"]["detector_training"]["distilbert_ft"]["epochs"] == 2
    assert p["provenance"]["detector_training"]["distilbert_ft"]["n_params"] == 66955010


def test_strict_qwen_ai_only_metrics_and_rank():
    p = probe()
    q = p["strict_qwen_ai_only"]
    atk = q["attacked_metrics"]
    assert atk["tfidf_logreg"]["auroc"] == pytest.approx(0.8503, abs=1e-4)
    assert atk["stylometric_rf"]["auroc"] == pytest.approx(0.8104, abs=1e-4)
    assert atk["distilbert_ft"]["auroc"] == pytest.approx(0.8159, abs=1e-4)
    assert atk["ensemble_avg"]["auroc"] == pytest.approx(0.8657, abs=1e-4)
    assert atk["ensemble_avg"]["accuracy"] == pytest.approx(0.77, abs=1e-6)
    assert atk["ensemble_avg"]["tpr_ai"] == pytest.approx(0.63, abs=1e-6)
    gaps = q["gaps"]
    assert gaps["tfidf_logreg"]["auroc_gap"] == pytest.approx(0.04, abs=1e-4)
    assert gaps["stylometric_rf"]["auroc_gap"] == pytest.approx(0.133, abs=1e-4)
    assert gaps["distilbert_ft"]["auroc_gap"] == pytest.approx(0.1562, abs=1e-4)
    assert gaps["ensemble_avg"]["auroc_gap"] == pytest.approx(0.1134, abs=1e-4)
    for det, g in gaps.items():
        assert g["fpr_attacked"] == pytest.approx(g["fpr_clean"], abs=1e-12)
        assert g["fpr_attacked_minus_clean"] == 0.0
        assert g["paired"]["auroc_gap_ci95"][0] > 0
    assert q["tradeoff"]["mean_auroc_gap"] == pytest.approx(0.11065, abs=1e-6)
    assert q["tradeoff"]["mean_accuracy_gap"] == pytest.approx(0.14875, abs=1e-6)
    assert q["tradeoff"]["attacked_rank_by_auroc"] == [
        "ensemble_avg", "tfidf_logreg", "distilbert_ft", "stylometric_rf"
    ]


def test_t5_second_rewriter_is_lexically_closer_but_degrades_more():
    p = probe()
    qn = p["quality_ai_only"]["qwen"]
    t5 = p["quality_ai_only"]["t5"]
    assert qn["n"] == 100 and t5["n"] == 100
    assert qn["empty_count"] == 0 and qn["exact_match_count"] == 0
    assert t5["empty_count"] == 0 and t5["exact_match_count"] == 3
    assert qn["word_jaccard_mean"] == pytest.approx(0.706865, abs=1e-6)
    assert t5["word_jaccard_mean"] == pytest.approx(0.866491, abs=1e-6)
    assert t5["char_3gram_jaccard_mean"] > qn["char_3gram_jaccard_mean"]
    assert t5["char_length_ratio_mean"] == pytest.approx(1.012879, abs=1e-6)
    t5e = p["t5_ai_only"]
    atk = t5e["attacked_metrics"]
    assert atk["tfidf_logreg"]["auroc"] == pytest.approx(0.7774, abs=1e-4)
    assert atk["stylometric_rf"]["auroc"] == pytest.approx(0.7083, abs=1e-4)
    assert atk["distilbert_ft"]["auroc"] == pytest.approx(0.7445, abs=1e-4)
    assert atk["ensemble_avg"]["auroc"] == pytest.approx(0.7758, abs=1e-4)
    assert t5e["tradeoff"]["mean_auroc_gap"] == pytest.approx(0.194725, abs=1e-6)
    assert t5e["tradeoff"]["mean_accuracy_gap"] == pytest.approx(0.20125, abs=1e-6)
    assert t5e["tradeoff"]["mean_auroc_gap"] > p["strict_qwen_ai_only"]["tradeoff"]["mean_auroc_gap"]
    assert t5e["tradeoff"]["attacked_rank_by_auroc"] == [
        "tfidf_logreg", "ensemble_avg", "distilbert_ft", "stylometric_rf"
    ]


def test_nli_semantic_preservation_recorded_and_not_human_eval():
    p = probe()
    qn = p["nli_semantic_preservation"]["qwen"]
    t5 = p["nli_semantic_preservation"]["t5"]
    assert qn["n"] == 100 and t5["n"] == 100
    assert qn["min_bidirectional_entailment_mean"] == pytest.approx(0.526913, abs=1e-6)
    assert t5["min_bidirectional_entailment_mean"] == pytest.approx(0.510759, abs=1e-6)
    assert qn["min_entailment_ge_0.8_ratio"] == pytest.approx(0.48, abs=1e-6)
    assert t5["min_entailment_ge_0.8_ratio"] == pytest.approx(0.43, abs=1e-6)
    assert qn["contradiction_ge_0.5_ratio"] == 0.0
    assert t5["contradiction_ge_0.5_ratio"] == pytest.approx(0.02, abs=1e-6)
    assert qn["label_map"]["1"] == "entailment"
    assert "NLI 非人评" in p["boundary"]


def test_protocol_comparison_and_docs_synced():
    p = probe()
    comp = p["protocol_comparison"]
    assert comp["paraphrase_robustness_both_sides_qwen"]["ensemble_avg"]["fpr_attacked"] == pytest.approx(0.04, abs=1e-6)
    assert comp["protocol_replication_qwen_ai_only"]["ensemble_avg"]["fpr_attacked"] == pytest.approx(0.09, abs=1e-6)
    assert comp["paraphrase_robustness_both_sides_qwen"]["ensemble_avg"]["auroc_gap"] == pytest.approx(0.092, abs=1e-4)
    assert comp["protocol_replication_qwen_ai_only"]["ensemble_avg"]["auroc_gap"] == pytest.approx(0.1134, abs=1e-4)
    assert comp["protocol_replication_t5_ai_only"]["ensemble_avg"]["auroc_gap"] == pytest.approx(0.2033, abs=1e-4)
    ch = (ROOT / "docs/volumes/v09/ch02.md").read_text(encoding="utf-8")
    assert "实验 B" in ch and "0.8657" in ch and "0.194725" in ch
    ai = (ROOT / "docs/appendices/I_cross_chapter_problems.md").read_text(encoding="utf-8")
    assert "I.9.3" in ai and "I.9.4" in ai and "跨章加练 2 题" in ai
    schema = (ROOT / "docs/OUTPUT_SCHEMA.md").read_text(encoding="utf-8")
    index = (ROOT / "docs/EXPERIMENT_INDEX.md").read_text(encoding="utf-8")
    assert "改写协议复核（严格 AI-only）" in index and "T5 / NLI 扩展" in index
