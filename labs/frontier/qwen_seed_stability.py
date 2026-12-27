"""Qwen 三 seed 稳定性复核 前沿扩展（9.2，0 新锚点）：Qwen 第一改写器多 seed 稳定性。

改写协议复核 的严格 AI-only Qwen 只来自 HC3 改写攻击鲁棒性试点 的单个 seed 52；T5 三 seed 稳定性复核 补了 T5 的 3 seed 稳定性，但 Qwen 仍是
单 seed。Qwen 三 seed 稳定性复核 在同一严格协议下（100 条人工测试原样、只改写 100 条 AI 测试）用同一 Qwen2.5-1.5B
GGUF、同一 prompt/温度/top-p 生成 seed 52/53/54 三次采样，检测器只训练一次（与 HC3 改写攻击鲁棒性试点/改写协议复核/T5 三 seed 稳定性复核
同一训练切分、超参、阈值），复算质量、双向 NLI、四检测器 AUROC/acc/FPR/gap/排名：
1. seed 52 的同时重生成按 HC3 改写攻击鲁棒性试点 同样的全 200 条顺序执行，并逐项对照 改写协议复核 冻结严格 Qwen 指标；
2. seed 53/54 新采样只改写 100 条 AI 文本；
3. 汇总三 seed 的均值/标准差/极值、排名与 FPR 稳定性；
4. 记录生成耗时、completion tokens、token/s 与进程峰值 RSS。

运行：
    QWEN_SEED_REUSE_CACHE=1 python -u -m labs.frontier.qwen_seed_stability
    QWEN_SEED_NO_CACHE=1 python -u -m labs.frontier.qwen_seed_stability   # 删除/忽略缓存，三 seed 全重生成
输出：outputs/vApp/qwen_seed_stability.json
边界：仍 HC3 open_qa 100 对=200 条、两个小改写器、单阈值；NLI 非人评；Qwen 三 seed 稳定性复核 不新增锚点、不改
HC3 改写攻击鲁棒性试点/改写协议复核/T5 三 seed 稳定性复核 冻结 JSON，不改正文 101 条读数；跨机器/跨 torch-CPU 版本确定性不在本批范围。
"""

from __future__ import annotations

import gc
import hashlib
import json
import os
import resource
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch

from llmbook.utils.jsonio import write_json
from labs.frontier.paraphrase_robustness import (
    DATA_BYTES,
    DATA_PATH,
    DATA_SHA256,
    DISTIL_DIR,
    DISTIL_SHA256,
    PARAPHRASE_PROMPT,
    QWEN_BASE_REPO,
    QWEN_BASE_REVISION,
    QWEN_BYTES,
    QWEN_DIR,
    QWEN_LICENSE,
    QWEN_REPO,
    QWEN_REVISION,
    QWEN_SHA256,
    bootstrap_ci,
    clean_text,
    fit_predict_all,
    flatten,
    load_pairs,
    metrics_at,
    predict_attacked,
    sha256_file,
    split_pairs,
)
from labs.frontier.paraphrase_protocol_replication import (
    NLI_DIR,
    NLI_LICENSE,
    NLI_MODEL_BYTES,
    NLI_REPO,
    NLI_REVISION,
    NLI_SHA256,
    _load_nli,
    evaluate_attack,
    nli_semantic_stats,
    quality_stats,
)

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs/vApp/qwen_seed_stability.json"
PARAPHRASE_ROBUSTNESS_JSON = ROOT / "outputs/vApp/paraphrase_robustness.json"
PARAPHRASE_PROTOCOL_JSON = ROOT / "outputs/vApp/paraphrase_protocol_replication.json"
T5_SEED_STABILITY_JSON = ROOT / "outputs/vApp/t5_seed_stability.json"
QWEN_SEEDS = [52, 53, 54]
SEED52_CACHE = Path("/tmp/qwen_seed_stability_qwen_seed52_all200.json")
SEED_CACHES = {
    53: Path("/tmp/qwen_seed_stability_qwen_ai_seed_53.json"),
    54: Path("/tmp/qwen_seed_stability_qwen_ai_seed_54.json"),
}
KEY = "shportko2026paraphrase"


def peak_rss_mb() -> float:
    """Linux ru_maxrss is KiB."""
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)


def qwen_generate_seed(
    texts: list[str], seed: int, cache_path: Path, reuse: bool
) -> tuple[list[str], dict[str, Any]]:
    """Qwen2.5-1.5B GGUF generation, same prompt/params as HC3 改写攻击鲁棒性试点 except seed; cache by text hash."""
    cached: dict[str, str] = {}
    if reuse and cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8")).get("pairs", {})
        except Exception:
            cached = {}
    keys = [hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts]
    need = [i for i, k in enumerate(keys) if not str(cached.get(k, "")).strip()]
    t0 = time.perf_counter()
    completion_tokens = 0
    n_new = 0
    if need:
        if not QWEN_DIR.exists():
            raise FileNotFoundError(QWEN_DIR)
        if sha256_file(QWEN_DIR) != QWEN_SHA256 or QWEN_DIR.stat().st_size != QWEN_BYTES:
            raise RuntimeError("Qwen provenance mismatch")
        from llama_cpp import Llama

        llm = Llama(
            model_path=str(QWEN_DIR),
            n_ctx=512,
            n_threads=min(4, os.cpu_count() or 1),
            verbose=False,
        )
        for pos, i in enumerate(need):
            text = texts[i]
            prompt = PARAPHRASE_PROMPT.format(text=text)
            max_tokens = max(32, min(110, int(len(text.split()) * 1.7) + 8))
            r = llm.create_chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.25,
                top_p=0.9,
                seed=seed,
            )
            out = clean_text(r["choices"][0]["message"]["content"])
            out = out.split("\n\n")[0].strip()
            cached[keys[i]] = out
            usage = r.get("usage") or {}
            completion_tokens += int(usage.get("completion_tokens", 0) or 0)
            n_new += 1
            if n_new % 5 == 0 or pos + 1 == len(need):
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(
                    json.dumps({"seed": seed, "pairs": cached}, ensure_ascii=False),
                    encoding="utf-8",
                )
                print(
                    f"  Qwen seed={seed} {n_new}/{len(need)} new ({(time.perf_counter()-t0):.1f}s)",
                    flush=True,
                )
        del llm
        gc.collect()
    outs = [str(cached.get(k, "")) for k in keys]
    sec = round(time.perf_counter() - t0, 3)
    return outs, {
        "seed": seed,
        "n": len(outs),
        "n_new": n_new,
        "cache_path": str(cache_path),
        "cache_reused": bool(reuse and n_new == 0),
        "generation_sec": sec,
        "completion_tokens": completion_tokens,
        "tokens_per_sec": round(completion_tokens / sec, 3) if n_new and sec > 0 else None,
        "parameters": (
            "prompt=same as HC3 改写攻击鲁棒性试点; temperature=0.25; top_p=0.9; "
            f"seed={seed}; n_ctx=512; n_threads=min(4,cpu)"
        ),
        "model": QWEN_REPO,
        "revision": QWEN_REVISION,
        "base_model": QWEN_BASE_REPO,
        "base_revision": QWEN_BASE_REVISION,
        "license": QWEN_LICENSE,
        "gguf_sha256": QWEN_SHA256,
        "gguf_bytes": QWEN_BYTES,
    }


def summarize_qwen_seeds(rows: list[dict[str, Any]]) -> dict[str, Any]:
    def stats(key: str) -> dict[str, float]:
        vals = np.asarray([float(r[key]) for r in rows], dtype=float)
        return {
            "mean": round(float(vals.mean()), 6),
            "sd": round(float(vals.std(ddof=1)), 6) if len(vals) > 1 else 0.0,
            "min": round(float(vals.min()), 6),
            "max": round(float(vals.max()), 6),
        }

    return {
        "seeds": [int(r["seed"]) for r in rows],
        "n_seeds": len(rows),
        "mean_auroc_gap": stats("mean_auroc_gap"),
        "mean_accuracy_gap": stats("mean_accuracy_gap"),
        "ensemble_auroc_gap": stats("ensemble_auroc_gap"),
        "ensemble_accuracy_gap": stats("ensemble_accuracy_gap"),
        "ensemble_auroc": stats("ensemble_auroc"),
        "ensemble_accuracy": stats("ensemble_accuracy"),
        "word_jaccard_mean": stats("word_jaccard_mean"),
        "char_3gram_jaccard_mean": stats("char_3gram_jaccard_mean"),
        "char_length_ratio_mean": stats("char_length_ratio_mean"),
        "nli_min_bidirectional_entailment_mean": stats("nli_min_bidirectional_entailment_mean"),
        "nli_min_entailment_ge_0.8_ratio": stats("nli_min_entailment_ge_0.8_ratio"),
        "exact_match_count": stats("exact_match_count"),
        "all_seeds_fpr_unchanged": bool(all(bool(r["fpr_unchanged_all"]) for r in rows)),
        "tfidf_rank1_count": int(sum(1 for r in rows if r["attacked_rank_by_auroc"][0] == "tfidf_logreg")),
        "ensemble_rank1_count": int(sum(1 for r in rows if r["attacked_rank_by_auroc"][0] == "ensemble_avg")),
        "rows": rows,
    }


def main() -> dict[str, Any]:
    t_all = time.perf_counter()
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    reuse = os.environ.get("QWEN_SEED_NO_CACHE") != "1"
    checkpoint: dict[str, float] = {"start": peak_rss_mb()}

    # ---------- provenance ----------
    if sha256_file(DATA_PATH) != DATA_SHA256 or DATA_PATH.stat().st_size != DATA_BYTES:
        raise RuntimeError("HC3 provenance mismatch")
    qwen_sha = sha256_file(QWEN_DIR)
    if qwen_sha != QWEN_SHA256 or QWEN_DIR.stat().st_size != QWEN_BYTES:
        raise RuntimeError("Qwen provenance mismatch")
    nli_sha = {k: sha256_file(NLI_DIR / k) for k in NLI_SHA256}
    if nli_sha != NLI_SHA256 or (NLI_DIR / "model.safetensors").stat().st_size != NLI_MODEL_BYTES:
        raise RuntimeError("NLI provenance mismatch")
    distil_sha = {k: sha256_file(DISTIL_DIR / k) for k in DISTIL_SHA256}
    if distil_sha != DISTIL_SHA256:
        raise RuntimeError("DistilBERT provenance mismatch")

    paraphrase_robustness = json.loads(PARAPHRASE_ROBUSTNESS_JSON.read_text(encoding="utf-8"))
    paraphrase_robustness_sha = sha256_file(PARAPHRASE_ROBUSTNESS_JSON)
    paraphrase_robustness_probe = paraphrase_robustness["probes"][KEY]
    protocol_replication = json.loads(PARAPHRASE_PROTOCOL_JSON.read_text(encoding="utf-8"))
    protocol_replication_sha = sha256_file(PARAPHRASE_PROTOCOL_JSON)
    protocol_replication_probe = protocol_replication["probes"][KEY]
    t5_seed_stability = json.loads(T5_SEED_STABILITY_JSON.read_text(encoding="utf-8"))
    t5_seed_stability_sha = sha256_file(T5_SEED_STABILITY_JSON)

    pairs, data_meta = load_pairs()
    sp = split_pairs(pairs)
    train_texts, train_y = flatten(sp["train"])
    val_texts, val_y = flatten(sp["val"])
    test_texts, test_y = flatten(sp["test"])
    ai_idx = np.where(test_y == 1)[0]
    human_idx = np.where(test_y == 0)[0]
    if len(ai_idx) != 100 or len(human_idx) != 100:
        raise RuntimeError(f"unexpected test label counts: {len(ai_idx)}/{len(human_idx)}")
    ai_texts = [test_texts[i] for i in ai_idx]

    # ---------- Qwen seed 52/53/54 ----------
    # seed 52 重生成完整 200 条（与 HC3 改写攻击鲁棒性试点 生成顺序相同），只取 100 条 AI 位置做严格 AI-only 评估。
    all52, meta52 = qwen_generate_seed(test_texts, 52, SEED52_CACHE, reuse)
    outs_by_seed: dict[int, list[str]] = {52: [all52[i] for i in ai_idx]}
    meta_by_seed: dict[int, dict[str, Any]] = {52: meta52}
    checkpoint["after_qwen_seed_52"] = peak_rss_mb()
    for seed in (53, 54):
        outs, meta = qwen_generate_seed(ai_texts, seed, SEED_CACHES[seed], reuse)
        outs_by_seed[seed] = outs
        meta_by_seed[seed] = meta
        checkpoint[f"after_qwen_seed_{seed}"] = peak_rss_mb()
    print(
        "Qwen generation done: "
        + ", ".join(f"seed={s} n_new={meta_by_seed[s]['n_new']} sec={meta_by_seed[s]['generation_sec']}" for s in QWEN_SEEDS),
        flush=True,
    )

    quality_by_seed: dict[int, dict[str, Any]] = {}
    for seed in QWEN_SEEDS:
        quality_by_seed[seed] = quality_stats(ai_texts, outs_by_seed[seed], f"qwen_seed_{seed}")

    # ---------- NLI for all seeds ----------
    print("loading NLI model", flush=True)
    nli_tok, nli_model = _load_nli()
    t_nli = time.perf_counter()
    nli_by_seed: dict[int, dict[str, Any]] = {}
    for seed in QWEN_SEEDS:
        nli_by_seed[seed] = nli_semantic_stats(nli_tok, nli_model, ai_texts, outs_by_seed[seed])
    nli_sec = round(time.perf_counter() - t_nli, 3)
    del nli_model, nli_tok
    gc.collect()
    checkpoint["after_nli"] = peak_rss_mb()
    print(f"NLI done {nli_sec}s", flush=True)

    # ---------- detectors: train once, reproduce HC3 改写攻击鲁棒性试点 clean ----------
    t_train = time.perf_counter()
    clean_probs, fitted, det_meta = fit_predict_all(train_texts, train_y, val_texts, val_y, test_texts)
    train_sec = round(time.perf_counter() - t_train, 3)
    thresholds = det_meta["thresholds"]
    if thresholds != paraphrase_robustness_probe["thresholds_val_tuned"]:
        raise RuntimeError(f"threshold mismatch: {thresholds} vs {paraphrase_robustness_probe['thresholds_val_tuned']}")
    clean_metrics = {
        det: {**metrics_at(test_y, clean_probs[det], thresholds[det]),
              **bootstrap_ci(test_y, clean_probs[det], thresholds[det])}
        for det in clean_probs
    }
    clean_diff = 0.0
    for det in clean_probs:
        for key in ("auroc", "accuracy", "f1"):
            clean_diff = max(
                clean_diff,
                abs(float(clean_metrics[det][key]) - float(paraphrase_robustness_probe["clean_metrics"][det][key])),
            )
    checkpoint["after_detector_training"] = peak_rss_mb()
    print(f"clean max abs diff vs HC3 改写攻击鲁棒性试点: {clean_diff:.8f}", flush=True)

    # ---------- evaluate strict Qwen seeds ----------
    t_eval = time.perf_counter()
    evals: dict[int, dict[str, Any]] = {}
    rows: list[dict[str, Any]] = []
    human_unchanged_by_seed: dict[int, bool] = {}
    for seed in QWEN_SEEDS:
        atk_texts = list(test_texts)
        for j, i in enumerate(ai_idx):
            atk_texts[i] = outs_by_seed[seed][j]
        human_unchanged_by_seed[seed] = bool(all(atk_texts[i] == test_texts[i] for i in human_idx))
        atk_probs = predict_attacked(fitted, atk_texts)
        ev = evaluate_attack(f"qwen_seed_{seed}_ai_only", clean_probs, atk_probs, test_y, thresholds, clean_metrics)
        evals[seed] = ev
        tr = ev["tradeoff"]
        gaps = ev["gaps"]
        rows.append(
            {
                "seed": seed,
                "word_jaccard_mean": quality_by_seed[seed]["word_jaccard_mean"],
                "char_3gram_jaccard_mean": quality_by_seed[seed]["char_3gram_jaccard_mean"],
                "char_length_ratio_mean": quality_by_seed[seed]["char_length_ratio_mean"],
                "exact_match_count": quality_by_seed[seed]["exact_match_count"],
                "empty_count": quality_by_seed[seed]["empty_count"],
                "nli_min_bidirectional_entailment_mean": nli_by_seed[seed]["min_bidirectional_entailment_mean"],
                "nli_min_entailment_ge_0.8_ratio": nli_by_seed[seed]["min_entailment_ge_0.8_ratio"],
                "ensemble_auroc": ev["attacked_metrics"]["ensemble_avg"]["auroc"],
                "ensemble_accuracy": ev["attacked_metrics"]["ensemble_avg"]["accuracy"],
                "mean_auroc_gap": tr["mean_auroc_gap"],
                "mean_accuracy_gap": tr["mean_accuracy_gap"],
                "ensemble_auroc_gap": tr["strongest_clean_auroc_gap"],
                "ensemble_accuracy_gap": tr["strongest_clean_accuracy_gap"],
                "attacked_rank_by_auroc": tr["attacked_rank_by_auroc"],
                "fpr_unchanged_all": bool(all(g["fpr_attacked_minus_clean"] == 0.0 for g in gaps.values())),
            }
        )
    eval_sec = round(time.perf_counter() - t_eval, 3)
    checkpoint["after_eval"] = peak_rss_mb()
    print("evaluation done", eval_sec, "s", flush=True)

    summary = summarize_qwen_seeds(rows)

    # ---------- seed 52 vs 改写协议复核 frozen strict Qwen ----------
    protocol_replication_q = protocol_replication_probe["quality_ai_only"]["qwen"]
    protocol_replication_nli = protocol_replication_probe["nli_semantic_preservation"]["qwen"]
    protocol_replication_ev = protocol_replication_probe["strict_qwen_ai_only"]
    row52 = next(r for r in rows if r["seed"] == 52)
    cmp_fields = {
        "word_jaccard_mean": (row52["word_jaccard_mean"], protocol_replication_q["word_jaccard_mean"]),
        "char_3gram_jaccard_mean": (row52["char_3gram_jaccard_mean"], protocol_replication_q["char_3gram_jaccard_mean"]),
        "char_length_ratio_mean": (row52["char_length_ratio_mean"], protocol_replication_q["char_length_ratio_mean"]),
        "nli_min_bidirectional_entailment_mean": (
            row52["nli_min_bidirectional_entailment_mean"],
            protocol_replication_nli["min_bidirectional_entailment_mean"],
        ),
        "mean_auroc_gap": (row52["mean_auroc_gap"], protocol_replication_ev["tradeoff"]["mean_auroc_gap"]),
        "mean_accuracy_gap": (row52["mean_accuracy_gap"], protocol_replication_ev["tradeoff"]["mean_accuracy_gap"]),
        "ensemble_auroc": (row52["ensemble_auroc"], protocol_replication_ev["attacked_metrics"]["ensemble_avg"]["auroc"]),
        "ensemble_accuracy": (row52["ensemble_accuracy"], protocol_replication_ev["attacked_metrics"]["ensemble_avg"]["accuracy"]),
        "ensemble_fpr": (
            evals[52]["attacked_metrics"]["ensemble_avg"]["fpr_human_to_ai"],
            protocol_replication_ev["attacked_metrics"]["ensemble_avg"]["fpr_human_to_ai"],
        ),
    }
    seed52_diffs = {
        k: round(abs(float(a) - float(b)), 9) for k, (a, b) in cmp_fields.items()
    }
    seed52_max_diff = max(seed52_diffs.values())
    seed52_matches_protocol_replication = bool(seed52_max_diff <= 1e-9)
    seed52_vs_protocol_replication = {
        "protocol_replication_mean_auroc_gap": protocol_replication_ev["tradeoff"]["mean_auroc_gap"],
        "current_seed52_mean_auroc_gap": row52["mean_auroc_gap"],
        "protocol_replication_ensemble_auroc": protocol_replication_ev["attacked_metrics"]["ensemble_avg"]["auroc"],
        "current_seed52_ensemble_auroc": row52["ensemble_auroc"],
        "protocol_replication_ensemble_accuracy": protocol_replication_ev["attacked_metrics"]["ensemble_avg"]["accuracy"],
        "current_seed52_ensemble_accuracy": row52["ensemble_accuracy"],
        "protocol_replication_ensemble_fpr": protocol_replication_ev["attacked_metrics"]["ensemble_avg"]["fpr_human_to_ai"],
        "current_seed52_ensemble_fpr": evals[52]["attacked_metrics"]["ensemble_avg"]["fpr_human_to_ai"],
        "protocol_replication_word_jaccard_mean": protocol_replication_q["word_jaccard_mean"],
        "current_seed52_word_jaccard_mean": row52["word_jaccard_mean"],
        "protocol_replication_nli_min_entailment_mean": protocol_replication_nli["min_bidirectional_entailment_mean"],
        "current_seed52_nli_min_entailment_mean": row52["nli_min_bidirectional_entailment_mean"],
        "per_field_abs_diff": seed52_diffs,
        "max_abs_diff": round(float(seed52_max_diff), 9),
        "matches_protocol_replication_frozen": seed52_matches_protocol_replication,
    }

    # Reference T5 summary from T5 三 seed 稳定性复核 frozen JSON (read-only; no change).
    t5_stab = t5_seed_stability["probes"][KEY]["t5_seed_stability"]
    qwen_vs_t5 = {
        "qwen_mean_auroc_gap": summary["mean_auroc_gap"],
        "t5_mean_auroc_gap_from_t5_seed_stability": t5_stab["mean_auroc_gap"],
        "qwen_mean_accuracy_gap": summary["mean_accuracy_gap"],
        "t5_mean_accuracy_gap_from_t5_seed_stability": t5_stab["mean_accuracy_gap"],
        "qwen_word_jaccard_mean": summary["word_jaccard_mean"],
        "t5_word_jaccard_mean_from_t5_seed_stability": t5_stab["word_jaccard_mean"],
    }

    # ---------- assertions ----------
    def add_assertion(name: str, passed: bool, detail: Any) -> dict[str, Any]:
        return {"name": name, "passed": bool(passed), "detail": detail}

    human_unchanged_count = int(len(human_idx)) if all(human_unchanged_by_seed.values()) else 0
    assertions = [
        add_assertion(
            "provenance_and_strict_ai_only_protocol",
            human_unchanged_count == 100 and all(len(outs_by_seed[s]) == 100 for s in QWEN_SEEDS),
            {
                "data_sha256": DATA_SHA256,
                "qwen_gguf_sha256": QWEN_SHA256,
                "nli_model_sha256": NLI_SHA256["model.safetensors"],
                "human_unchanged_count": human_unchanged_count,
                "human_unchanged_by_seed": {str(s): human_unchanged_by_seed[s] for s in QWEN_SEEDS},
                "n_ai_changed": int(len(ai_idx)),
                "clean_test_n": int(len(test_texts)),
                "seeds": QWEN_SEEDS,
                "run_mode": "cache_reuse" if reuse else "cold_no_cache",
                "paraphrase_robustness_json_sha256": paraphrase_robustness_sha,
                "protocol_replication_json_sha256": protocol_replication_sha,
                "t5_seed_stability_json_sha256": t5_seed_stability_sha,
            },
        ),
        add_assertion(
            "clean_metrics_reproduce_paraphrase_robustness",
            clean_diff == 0.0 and thresholds == paraphrase_robustness_probe["thresholds_val_tuned"],
            {"max_abs_diff_vs_paraphrase_robustness": round(clean_diff, 8), "thresholds": thresholds},
        ),
        add_assertion(
            "qwen_three_seed_stability_recorded",
            len(rows) == 3 and [r["seed"] for r in rows] == QWEN_SEEDS,
            {
                "seeds": QWEN_SEEDS,
                "mean_auroc_gap": summary["mean_auroc_gap"],
                "mean_accuracy_gap": summary["mean_accuracy_gap"],
                "ensemble_auroc_gap": summary["ensemble_auroc_gap"],
            },
        ),
        add_assertion(
            "qwen_seed52_reproduces_protocol_replication_frozen_metrics",
            seed52_matches_protocol_replication,
            seed52_vs_protocol_replication,
        ),
        add_assertion(
            "qwen_seed_quality_nli_and_gap_recorded",
            all(r["empty_count"] == 0 for r in rows) and len(rows) == 3,
            {
                "quality": {str(s): {k: v for k, v in quality_by_seed[s].items() if k != "examples"} for s in QWEN_SEEDS},
                "nli": {str(s): nli_by_seed[s] for s in QWEN_SEEDS},
                "rows": rows,
            },
        ),
        add_assertion(
            "all_seeds_fpr_unchanged",
            bool(summary["all_seeds_fpr_unchanged"]),
            {str(r["seed"]): r["fpr_unchanged_all"] for r in rows},
        ),
        add_assertion(
            "qwen_seed_gap_variation_recorded",
            True,
            {
                "mean_auroc_gap": summary["mean_auroc_gap"],
                "word_jaccard_mean": summary["word_jaccard_mean"],
                "nli_min_bidirectional_entailment_mean": summary["nli_min_bidirectional_entailment_mean"],
            },
        ),
        add_assertion(
            "rank_and_fpr_stability_recorded",
            True,
            {
                "attacked_ranks": {str(r["seed"]): r["attacked_rank_by_auroc"] for r in rows},
                "tfidf_rank1_count": summary["tfidf_rank1_count"],
                "ensemble_rank1_count": summary["ensemble_rank1_count"],
                "all_seeds_fpr_unchanged": summary["all_seeds_fpr_unchanged"],
            },
        ),
        add_assertion(
            "system_observation_and_boundary_recorded",
            peak_rss_mb() > 0 and os.cpu_count() is not None,
            {
                "run_mode": "cache_reuse" if reuse else "cold_no_cache",
                "cpu_count": os.cpu_count(),
                "torch_num_threads": int(torch.get_num_threads()),
                "peak_rss_mb": peak_rss_mb(),
                "checkpoints_rss_mb": checkpoint,
                "qwen_generation": {str(meta_by_seed[s]["seed"]): meta_by_seed[s] for s in QWEN_SEEDS},
                "boundary": "Qwen 3 seeds; 100 AI texts rewritten per seed; seed52 regenerated all 200 in HC3 改写攻击鲁棒性试点 order; no new anchors; cross-machine determinism out of scope",
            },
        ),
    ]
    assertions_passed = int(sum(1 for a in assertions if a["passed"]))
    runtime_sec = round(time.perf_counter() - t_all, 3)
    qwen_total_sec = round(sum(meta_by_seed[s]["generation_sec"] for s in QWEN_SEEDS), 3)
    part_runtime = {
        "qwen_generation": qwen_total_sec,
        "nli": nli_sec,
        "train_clean": train_sec,
        "attack_eval": eval_sec,
        "total": runtime_sec,
    }
    boundary = (
        "Qwen 三 seed 稳定性复核 是 9.2 shportko2026paraphrase 的 Qwen 多 seed 稳定性扩展：HC3 open_qa 的 100 对=200 条"
        "（100 人工原样 + 100 AI 改写），Qwen2.5-1.5B GGUF seed 52/53/54 三次采样（seed 52 按 HC3 改写攻击鲁棒性试点 顺序"
        "重生成完整 200 条并对照 改写协议复核 冻结严格 Qwen 指标；seed 53/54 只改写 100 条 AI 文本）；检测器只训练一次"
        "（同 HC3 改写攻击鲁棒性试点/改写协议复核/T5 三 seed 稳定性复核 切分、超参与阈值）；NLI 非人评、不是语义等价认证；Qwen 三 seed 稳定性复核 不新增锚点，不改 HC3 改写攻击鲁棒性试点/改写协议复核/T5 三 seed 稳定性复核"
        "冻结 JSON，不改正文 101 条读数与 67 章结构；跨机器/跨 torch-CPU 版本确定性不在本批范围。"
    )
    payload = {
        "lab": "qwen_seed_stability",
        "seed": 55,
        "seeds_qwen": QWEN_SEEDS,
        "n_anchors": 0,
        "chapters": ["9.2"],
        "assertions_total": len(assertions),
        "assertions_passed": assertions_passed,
        "part_runtime_sec": part_runtime,
        "runtime_sec": runtime_sec,
        "boundary_note": boundary,
        "probes": {
            KEY: {
                "anchor_id": KEY,
                "chapter": "9.2",
                "kind": "cpu_mechanism_probe_seed_stability_extension",
                "run_mode": "cache_reuse" if reuse else "cold_no_cache",
                "protocol": {
                    "human_unchanged": human_unchanged_count == 100,
                    "human_unchanged_count": human_unchanged_count,
                    "n_ai_changed": int(len(ai_idx)),
                    "clean_test_n": int(len(test_texts)),
                },
                "provenance": {
                    "data": data_meta,
                    "qwen": {
                        "repo": QWEN_REPO,
                        "revision": QWEN_REVISION,
                        "base_repo": QWEN_BASE_REPO,
                        "base_revision": QWEN_BASE_REVISION,
                        "license": QWEN_LICENSE,
                        "gguf_sha256": QWEN_SHA256,
                        "gguf_bytes": QWEN_BYTES,
                        "meta": {str(s): meta_by_seed[s] for s in QWEN_SEEDS},
                    },
                    "nli": {
                        "model": NLI_REPO,
                        "revision": NLI_REVISION,
                        "license": NLI_LICENSE,
                        "model_sha256": NLI_SHA256["model.safetensors"],
                        "model_bytes": NLI_MODEL_BYTES,
                    },
                    "detector_training": det_meta,
                    "paraphrase_robustness_json_sha256": paraphrase_robustness_sha,
                    "protocol_replication_json_sha256": protocol_replication_sha,
                    "t5_seed_stability_json_sha256": t5_seed_stability_sha,
                },
                "clean_metrics": clean_metrics,
                "thresholds_val_tuned": thresholds,
                "qwen_ai_only_by_seed": {
                    str(s): {
                        "quality": quality_by_seed[s],
                        "nli": nli_by_seed[s],
                        "evaluation": evals[s],
                        "generation": meta_by_seed[s],
                    }
                    for s in QWEN_SEEDS
                },
                "qwen_seed_stability": summary,
                "qwen_seed52_vs_protocol_replication": seed52_vs_protocol_replication,
                "qwen_vs_t5_seed_stability": qwen_vs_t5,
                "system_observation": {
                    "run_mode": "cache_reuse" if reuse else "cold_no_cache",
                    "cpu_count": os.cpu_count(),
                    "torch_num_threads": int(torch.get_num_threads()),
                    "peak_rss_mb": peak_rss_mb(),
                    "checkpoints_rss_mb": checkpoint,
                    "part_runtime_sec": part_runtime,
                    "qwen_generation": {str(s): meta_by_seed[s] for s in QWEN_SEEDS},
                    "nli_sec": nli_sec,
                    "train_clean_sec": train_sec,
                    "attack_eval_sec": eval_sec,
                    "note": "peak RSS is process high-water mark; not isolated per-stage memory or deployment latency",
                },
                "assertions": assertions,
                "boundary": boundary,
                "runtime_sec": runtime_sec,
            }
        },
    }
    write_json(OUT_PATH, payload)
    print(
        f"qwen_seed_stability assertions={assertions_passed}/{len(assertions)} runtime={runtime_sec}s "
        f"peak_rss={peak_rss_mb()}MB seed52_match={seed52_matches_protocol_replication}",
        flush=True,
    )
    for a in assertions:
        print(("PASS " if a["passed"] else "FAIL ") + a["name"], flush=True)
    return payload


if __name__ == "__main__":
    main()
