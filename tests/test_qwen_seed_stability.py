"""QWEN_SEED_JSON：9.2 Qwen 第三 seed 稳定性扩展 + 冷启动全量复核（0 新锚点）。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KEY = "shportko2026paraphrase"
QWEN_SEED_JSON = "outputs/vApp/qwen_seed_stability.json"
T5_SEED_JSON = "outputs/vApp/t5_seed_stability.json"
PROTOCOL_REPLICATION = "outputs/vApp/paraphrase_protocol_replication.json"
ROBUSTNESS = "outputs/vApp/paraphrase_robustness.json"


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def probe():
    return load(QWEN_SEED_JSON)["probes"][KEY]


def test_top_level_and_nine_assertions():
    d = load(QWEN_SEED_JSON)
    assert d["lab"] == "qwen_seed_stability"
    assert d["seed"] == 55 and d["seeds_qwen"] == [52, 53, 54]
    assert d["n_anchors"] == 0 and d["chapters"] == ["9.2"]
    assert d["assertions_total"] == 9 and d["assertions_passed"] == 9
    p = d["probes"][KEY]
    assert p["kind"] == "cpu_mechanism_probe_seed_stability_extension"
    assert p["run_mode"] == "cold_no_cache"
    assert all(a["passed"] for a in p["assertions"])
    assert "NLI 非人评" in p["boundary"]
    assert "不改正文 101 条读数" in p["boundary"]
    assert "跨机器、跨 torch-CPU 版本的确定性不在本次实验范围" in p["boundary"]


def test_provenance_cold_repro_and_strict_protocol():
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
    assert pr["qwen"]["revision"] == "91cad51170dc346986eccefdc2dd33a9da36ead9"
    assert pr["qwen"]["gguf_sha256"] == "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
    assert pr["qwen"]["license"] == "Apache-2.0"
    assert pr["nli"]["model_sha256"] == "4e4fc4977f8d29d2a164255c8f69b9d6c158deeb309bb5e70445b94666ccd9e9"
    assert pr["paraphrase_robustness_json_sha256"] == "0f9fb6b3b47c881555f1f7884d0187cb13eec92204cebae2eb29fb593adaabea"
    assert pr["protocol_replication_json_sha256"] == "f26a3f13f990616daa7f07e480e70f8b8547f0038ce7dbf569f56f9ec847f2c8"
    assert pr["t5_seed_stability_json_sha256"] == "251b62e593ea377f2f9084c07f8493a9c0081a13556935e18570e5b404b80bdf"
    meta = pr["qwen"]["meta"]
    assert [meta[str(s)]["n_new"] for s in (52, 53, 54)] == [200, 100, 100]
    assert all(meta[str(s)]["cache_reused"] is False for s in (52, 53, 54))
    assert [meta[str(s)]["completion_tokens"] for s in (52, 53, 54)] == [8204, 4268, 4221]


def test_clean_metrics_reproduce_paraphrase_robustness_exactly():
    p = probe()
    paraphrase_robustness = load(ROBUSTNESS)["probes"][KEY]
    assert p["thresholds_val_tuned"] == paraphrase_robustness["thresholds_val_tuned"] == {
        "tfidf_logreg": 0.5,
        "stylometric_rf": 0.59,
        "distilbert_ft": 0.715,
        "ensemble_avg": 0.565,
    }
    for det, m in p["clean_metrics"].items():
        assert m["auroc"] == pytest.approx(paraphrase_robustness["clean_metrics"][det]["auroc"], abs=1e-6)
        assert m["accuracy"] == pytest.approx(paraphrase_robustness["clean_metrics"][det]["accuracy"], abs=1e-6)
    a = next(x for x in p["assertions"] if x["name"] == "clean_metrics_reproduce_paraphrase_robustness")
    assert a["detail"]["max_abs_diff_vs_paraphrase_robustness"] == 0.0


def test_qwen_seed52_reproduces_protocol_replication_and_strict_human_protocol():
    p = probe()
    cmp = p["qwen_seed52_vs_protocol_replication"]
    assert cmp["max_abs_diff"] == 0.0 and cmp["matches_protocol_replication_frozen"] is True
    assert all(v == 0.0 for v in cmp["per_field_abs_diff"].values())
    assert cmp["current_seed52_mean_auroc_gap"] == pytest.approx(0.11065, abs=1e-6)
    assert cmp["current_seed52_ensemble_auroc"] == pytest.approx(0.8657, abs=1e-4)
    assert cmp["current_seed52_ensemble_accuracy"] == pytest.approx(0.77, abs=1e-6)
    assert cmp["current_seed52_ensemble_fpr"] == pytest.approx(0.09, abs=1e-6)
    assert cmp["current_seed52_word_jaccard_mean"] == pytest.approx(0.706865, abs=1e-6)
    assert cmp["current_seed52_nli_min_entailment_mean"] == pytest.approx(0.526913, abs=1e-6)
    protocol_replication = load(PROTOCOL_REPLICATION)["probes"][KEY]
    assert protocol_replication["strict_qwen_ai_only"]["tradeoff"]["mean_auroc_gap"] == pytest.approx(0.11065, abs=1e-6)
    prot = next(x for x in p["assertions"] if x["name"] == "provenance_and_strict_ai_only_protocol")
    assert prot["detail"]["human_unchanged_count"] == 100
    assert prot["detail"]["human_unchanged_by_seed"] == {"52": True, "53": True, "54": True}


def test_three_qwen_seeds_quality_nli_and_gaps():
    p = probe()
    st = p["qwen_seed_stability"]
    rows = {r["seed"]: r for r in st["rows"]}
    assert st["seeds"] == [52, 53, 54] and st["n_seeds"] == 3
    assert rows[52]["word_jaccard_mean"] == pytest.approx(0.706865, abs=1e-6)
    assert rows[53]["word_jaccard_mean"] == pytest.approx(0.711532, abs=1e-6)
    assert rows[54]["word_jaccard_mean"] == pytest.approx(0.717113, abs=1e-6)
    assert rows[52]["nli_min_bidirectional_entailment_mean"] == pytest.approx(0.526913, abs=1e-6)
    assert rows[53]["nli_min_bidirectional_entailment_mean"] == pytest.approx(0.491812, abs=1e-6)
    assert rows[54]["nli_min_bidirectional_entailment_mean"] == pytest.approx(0.546453, abs=1e-6)
    assert rows[52]["mean_auroc_gap"] == pytest.approx(0.11065, abs=1e-6)
    assert rows[53]["mean_auroc_gap"] == pytest.approx(0.11525, abs=1e-6)
    assert rows[54]["mean_auroc_gap"] == pytest.approx(0.117425, abs=1e-6)
    assert rows[52]["ensemble_auroc"] == pytest.approx(0.8657, abs=1e-4)
    assert rows[53]["ensemble_auroc"] == pytest.approx(0.8592, abs=1e-4)
    assert rows[54]["ensemble_auroc"] == pytest.approx(0.8583, abs=1e-4)
    assert [rows[s]["exact_match_count"] for s in (52, 53, 54)] == [0, 0, 1]
    assert st["mean_auroc_gap"] == {"mean": 0.114442, "sd": 0.003459, "min": 0.11065, "max": 0.117425}
    assert st["mean_accuracy_gap"] == {"mean": 0.155417, "sd": 0.007638, "min": 0.14875, "max": 0.16375}
    assert st["ensemble_auroc_gap"] == {"mean": 0.118033, "sd": 0.004038, "min": 0.1134, "max": 0.1208}
    assert st["ensemble_auroc"] == {"mean": 0.861067, "sd": 0.004038, "min": 0.8583, "max": 0.8657}
    assert st["word_jaccard_mean"] == {"mean": 0.711837, "sd": 0.005131, "min": 0.706865, "max": 0.717113}
    assert st["nli_min_bidirectional_entailment_mean"] == {
        "mean": 0.521726, "sd": 0.027687, "min": 0.491812, "max": 0.546453
    }
    assert st["nli_min_entailment_ge_0.8_ratio"]["mean"] == pytest.approx(0.493333, abs=1e-6)
    assert st["exact_match_count"]["mean"] == pytest.approx(0.333333, abs=1e-6)


def test_qwen_vs_t5_and_qwen_rank_instability_recorded():
    p = probe()
    cmp = p["qwen_vs_t5_seed_stability"]
    assert cmp["qwen_mean_auroc_gap"]["max"] == pytest.approx(0.117425, abs=1e-6)
    assert cmp["t5_mean_auroc_gap_from_t5_seed_stability"]["min"] == pytest.approx(0.194725, abs=1e-6)
    assert cmp["qwen_mean_auroc_gap"]["max"] < cmp["t5_mean_auroc_gap_from_t5_seed_stability"]["min"]
    assert cmp["qwen_word_jaccard_mean"]["max"] < 0.72
    assert cmp["t5_word_jaccard_mean_from_t5_seed_stability"]["min"] > 0.86
    st = p["qwen_seed_stability"]
    assert st["tfidf_rank1_count"] == 1 and st["ensemble_rank1_count"] == 2
    assert st["all_seeds_fpr_unchanged"] is True
    rows = {r["seed"]: r for r in st["rows"]}
    assert rows[52]["attacked_rank_by_auroc"] == [
        "ensemble_avg", "tfidf_logreg", "distilbert_ft", "stylometric_rf"
    ]
    assert rows[53]["attacked_rank_by_auroc"] == [
        "tfidf_logreg", "ensemble_avg", "distilbert_ft", "stylometric_rf"
    ]
    assert rows[54]["attacked_rank_by_auroc"] == [
        "ensemble_avg", "tfidf_logreg", "distilbert_ft", "stylometric_rf"
    ]
    for r in st["rows"]:
        assert r["fpr_unchanged_all"] is True
        assert r["mean_auroc_gap"] < 0.12
        assert r["nli_min_bidirectional_entailment_mean"] < 0.55


def test_cold_system_observation_recorded():
    p = probe()
    so = p["system_observation"]
    assert so["run_mode"] == "cold_no_cache" and so["cpu_count"] == 4 and so["torch_num_threads"] == 4
    assert so["peak_rss_mb"] == pytest.approx(2979.1, abs=0.2)
    assert so["checkpoints_rss_mb"]["start"] == pytest.approx(749.0, abs=0.2)
    assert so["checkpoints_rss_mb"]["after_qwen_seed_52"] == pytest.approx(2612.3, abs=0.2)
    assert so["checkpoints_rss_mb"]["after_detector_training"] == pytest.approx(2979.1, abs=0.2)
    assert so["part_runtime_sec"] == {
        "qwen_generation": 582.498,
        "nli": 44.059,
        "train_clean": 375.384,
        "attack_eval": 38.25,
        "total": 1044.812,
    }
    qg = so["qwen_generation"]
    assert [qg[s]["completion_tokens"] for s in ("52", "53", "54")] == [8204, 4268, 4221]
    assert [qg[s]["generation_sec"] for s in ("52", "53", "54")] == [276.309, 142.502, 163.687]
    assert [qg[s]["tokens_per_sec"] for s in ("52", "53", "54")] == pytest.approx(
        [29.691, 29.95, 25.787], abs=1e-3
    )
    assert p["runtime_sec"] == 1044.812


def test_docs_and_counts_synced():
    ch = (ROOT / "docs/volumes/v09/ch02.md").read_text(encoding="utf-8")
    assert "Qwen 多 seed 稳定性复核" in ch and "0.1144" in ch and "1044.81" in ch
    schema = (ROOT / "docs/OUTPUT_SCHEMA.md").read_text(encoding="utf-8")
    assert "## 7. 前沿与公开数据实验输出" in schema
    index = (ROOT / "docs/EXPERIMENT_INDEX.md").read_text(encoding="utf-8")
    assert "Qwen 三 seed 稳定性复核" in index
    dopen = (ROOT / "data/open/README.md").read_text(encoding="utf-8")
    card = (ROOT / "data/open/hc3/DATA_CARD.md").read_text(encoding="utf-8")
    assert "HC3" in dopen and "seed 52/53/54" in card
    ai = (ROOT / "docs/appendices/I_cross_chapter_problems.md").read_text(encoding="utf-8")
    assert "实验 B" in ai
    val = (ROOT / "docs/validation/README.md").read_text(encoding="utf-8")
    assert "0/1000" in val and "0 家联系" in val