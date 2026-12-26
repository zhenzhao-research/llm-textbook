"""B54：9.2 T5 第二改写器三 seed 稳定性 + 冷启动系统观测（0 新锚点）。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KEY = "shportko2026paraphrase"
B54 = "outputs/vApp/b54_t5_seed_stability.json"
B53 = "outputs/vApp/b53_paraphrase_protocol_replication.json"
B52 = "outputs/vApp/b52_paraphrase_robustness.json"


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def probe():
    return load(B54)["probes"][KEY]


def test_b54_top_level_and_nine_assertions():
    d = load(B54)
    assert d["lab"] == "b54_t5_seed_stability"
    assert d["seed"] == 54 and d["seeds_t5"] == [53, 54, 55]
    assert d["n_anchors"] == 0 and d["chapters"] == ["9.2"]
    assert d["assertions_total"] == 9 and d["assertions_passed"] == 9
    p = d["probes"][KEY]
    assert p["kind"] == "cpu_mechanism_probe_stability_extension"
    assert p["run_mode"] == "cold_no_cache"
    assert all(a["passed"] for a in p["assertions"])
    assert "ru_maxrss" in p["boundary"]
    assert "NLI 非人评" in p["boundary"]
    assert "不改正文 101 条读数" in p["boundary"]


def test_b54_provenance_cold_repro_and_strict_protocol():
    p = probe()
    assert p["protocol"] == {
        "human_unchanged": True,
        "human_unchanged_count": 100,
        "n_ai_changed": 100,
        "clean_test_n": 200,
    }
    pr = p["provenance"]
    assert pr["data"]["sha256"] == "4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664"
    assert pr["data"]["n_valid_pairs"] == 964 and pr["data"]["n_questions"] == 1187
    assert pr["t5"]["model_sha256"] == "f4a7d691b8add83ca47dc6da06256e97126a06095528e8fc9c7cb29d652f698a"
    assert pr["nli"]["model_sha256"] == "4e4fc4977f8d29d2a164255c8f69b9d6c158deeb309bb5e70445b94666ccd9e9"
    assert pr["b52_json_sha256"] == "4d1624b285c81e962264ea4239afc2b11247b783c46a489d11be0fbdbf3b1b0f"
    assert pr["b53_json_sha256"] == "9ebfc4fd36614fcfaba2a7f1919da2a7cb90bf87c7b26aa6dc52c8edb3123410"
    qg = pr["qwen"]["generation"]
    assert qg["mode"] == "cold_no_cache" and qg["n_new"] == 200
    assert qg["completion_tokens"] == 8204
    assert qg["comparison_to_frozen_b52_cache"] == {
        "cache_path": "/tmp/b52_paraphrase_cache.json",
        "exact_match_count": 200,
        "word_jaccard_mean": 1.0,
        "n": 200,
    }
    t5m = pr["t5"]["meta"]
    assert all(t5m[str(s)]["n_new"] == 100 and t5m[str(s)]["cache_reused"] is False for s in (53, 54, 55))
    assert t5m["53"]["comparison_to_b53_seed53_cache"] == {
        "exact_match_count": 100,
        "word_jaccard_mean": 1.0,
        "n": 100,
    }


def test_b54_clean_metrics_reproduce_b52_exactly():
    p = probe()
    b52 = load(B52)["probes"][KEY]
    assert p["thresholds_val_tuned"] == b52["thresholds_val_tuned"] == {
        "tfidf_logreg": 0.5,
        "stylometric_rf": 0.59,
        "distilbert_ft": 0.715,
        "ensemble_avg": 0.565,
    }
    for det, m in p["clean_metrics"].items():
        assert m["auroc"] == pytest.approx(b52["clean_metrics"][det]["auroc"], abs=1e-6)
        assert m["accuracy"] == pytest.approx(b52["clean_metrics"][det]["accuracy"], abs=1e-6)
    assert p["clean_metrics"]["ensemble_avg"]["auroc"] == pytest.approx(0.9791, abs=1e-4)
    a = next(x for x in p["assertions"] if x["name"] == "clean_metrics_reproduce_b52")
    assert a["detail"]["max_abs_diff_vs_b52"] == 0.0


def test_b54_three_t5_seeds_quality_nli_and_gaps():
    p = probe()
    rows = {r["seed"]: r for r in p["t5_seed_stability"]["rows"]}
    assert set(rows) == {53, 54, 55}
    assert rows[53]["word_jaccard_mean"] == pytest.approx(0.866491, abs=1e-6)
    assert rows[54]["word_jaccard_mean"] == pytest.approx(0.87276, abs=1e-6)
    assert rows[55]["word_jaccard_mean"] == pytest.approx(0.870316, abs=1e-6)
    assert rows[53]["mean_auroc_gap"] == pytest.approx(0.194725, abs=1e-6)
    assert rows[54]["mean_auroc_gap"] == pytest.approx(0.204475, abs=1e-6)
    assert rows[55]["mean_auroc_gap"] == pytest.approx(0.2219, abs=1e-6)
    assert rows[53]["nli_min_bidirectional_entailment_mean"] == pytest.approx(0.510759, abs=1e-6)
    assert rows[54]["nli_min_bidirectional_entailment_mean"] == pytest.approx(0.518121, abs=1e-6)
    assert rows[55]["nli_min_bidirectional_entailment_mean"] == pytest.approx(0.542692, abs=1e-6)
    st = p["t5_seed_stability"]
    assert st["n_seeds"] == 3 and st["seeds"] == [53, 54, 55]
    assert st["mean_auroc_gap"] == {"mean": 0.207033, "sd": 0.013767, "min": 0.194725, "max": 0.2219}
    assert st["mean_accuracy_gap"] == {"mean": 0.21625, "sd": 0.013919, "min": 0.20125, "max": 0.22875}
    assert st["ensemble_auroc_gap"] == {"mean": 0.214533, "sd": 0.011509, "min": 0.2033, "max": 0.2263}
    assert st["word_jaccard_mean"]["mean"] == pytest.approx(0.869856, abs=1e-6)
    assert st["nli_min_bidirectional_entailment_mean"]["mean"] == pytest.approx(0.523857, abs=1e-6)


def test_b54_t5_conservatism_and_rank_are_stable_across_seeds():
    p = probe()
    st = p["t5_seed_stability"]
    assert st["t5_word_jaccard_gt_qwen_all_seeds"] is True
    assert st["t5_mean_auroc_gap_gt_b53_qwen_all_seeds"] is True
    assert st["tfidf_rank1_count"] == 3 and st["ensemble_rank1_count"] == 0
    assert st["all_seeds_fpr_unchanged"] is True
    for r in st["rows"]:
        assert r["attacked_rank_by_auroc"] == [
            "tfidf_logreg", "ensemble_avg", "distilbert_ft", "stylometric_rf"
        ]
        assert r["mean_auroc_gap"] > 0.11065
        assert r["fpr_unchanged_all"] is True
    for s in ("53", "54", "55"):
        ev = p["t5_ai_only_by_seed"][s]["evaluation"]
        assert all(g["fpr_attacked_minus_clean"] == 0.0 for g in ev["gaps"].values())
    assert p["qwen_eval_vs_b53"] == {
        "b53_mean_auroc_gap": 0.11065,
        "current_mean_auroc_gap": 0.11065,
        "b53_ensemble_auroc": 0.8657,
        "current_ensemble_auroc": 0.8657,
        "b53_ensemble_fpr": 0.09,
        "current_ensemble_fpr": 0.09,
    }
    assert p["t5_seed53_vs_b53"] == {
        "b53_mean_auroc_gap": 0.194725,
        "current_mean_auroc_gap": 0.194725,
        "b53_ensemble_auroc": 0.7758,
        "current_ensemble_auroc": 0.7758,
        "b53_word_jaccard_mean": 0.866491,
        "current_word_jaccard_mean": 0.866491,
    }


def test_b54_qwen_strict_metrics_still_match_b53():
    p = probe()
    q = p["qwen_strict_ai_only"]
    assert q["attacked_metrics"]["ensemble_avg"]["auroc"] == pytest.approx(0.8657, abs=1e-4)
    assert q["attacked_metrics"]["ensemble_avg"]["accuracy"] == pytest.approx(0.77, abs=1e-6)
    assert q["attacked_metrics"]["ensemble_avg"]["fpr_human_to_ai"] == pytest.approx(0.09, abs=1e-6)
    assert q["attacked_metrics"]["ensemble_avg"]["fnr_ai_to_human"] == pytest.approx(0.37, abs=1e-6)
    assert q["tradeoff"]["mean_auroc_gap"] == pytest.approx(0.11065, abs=1e-6)
    assert q["tradeoff"]["mean_accuracy_gap"] == pytest.approx(0.14875, abs=1e-6)
    assert p["qwen_quality_ai_only"]["word_jaccard_mean"] == pytest.approx(0.706865, abs=1e-6)
    assert p["qwen_nli"]["min_bidirectional_entailment_mean"] == pytest.approx(0.526913, abs=1e-6)
    b53 = load(B53)["probes"][KEY]
    assert q["tradeoff"]["mean_auroc_gap"] == b53["strict_qwen_ai_only"]["tradeoff"]["mean_auroc_gap"]


def test_b54_cold_system_observation_recorded():
    p = probe()
    so = p["system_observation"]
    assert so["run_mode"] == "cold_no_cache" and so["cold_no_cache"] is True
    assert so["cpu_count"] == 4 and so["torch_num_threads"] == 4
    assert so["peak_rss_mb"] == pytest.approx(3053.2, abs=0.2)
    assert so["checkpoints_rss_mb"]["after_qwen"] == pytest.approx(2614.2, abs=0.2)
    assert so["checkpoints_rss_mb"]["after_detector_training"] == pytest.approx(3053.2, abs=0.2)
    assert so["part_runtime_sec"] == {
        "qwen_generation": 442.011,
        "t5_generation": 126.092,
        "nli": 19.848,
        "train_clean": 256.82,
        "attack_eval": 52.096,
        "total": 903.57,
    }
    qg = so["qwen_generation"]
    assert qg["completion_tokens"] == 8204 and qg["tokens_per_sec"] == pytest.approx(18.561, abs=1e-3)
    t5m = so["t5_generation"]
    assert [t5m[s]["generated_tokens"] for s in ("53", "54", "55")] == [4143, 4190, 4025]
    assert [t5m[s]["tokens_per_sec"] for s in ("53", "54", "55")] == pytest.approx(
        [100.791, 97.817, 95.488], abs=1e-3
    )
    assert so["nli_sec"] == 19.848 and so["train_clean_sec"] == 256.82 and so["attack_eval_sec"] == 52.096


def test_b54_docs_and_counts_synced():
    ch = (ROOT / "docs/volumes/v09/ch02.md").read_text(encoding="utf-8")
    assert "T5 三 seed 稳定性与冷启动复核" in ch and "0.2070" in ch and "903.57" in ch
    schema = (ROOT / "docs/OUTPUT_SCHEMA.md").read_text(encoding="utf-8")
    assert "## 25. B54" in schema
    readme = (ROOT / "docs/README_DETAILED.md").read_text(encoding="utf-8")
    assert "B55" in readme and "120 个 JSON" in readme and "55 个测试文件" in readme and "391 项" in readme
    dopen = (ROOT / "data/open/README.md").read_text(encoding="utf-8")
    card = (ROOT / "data/open/hc3/DATA_CARD.md").read_text(encoding="utf-8")
    assert "B54" in dopen and "B54" in card
    ai = (ROOT / "docs/appendices/I_cross_chapter_problems.md").read_text(encoding="utf-8")
    assert "T5" in ai
