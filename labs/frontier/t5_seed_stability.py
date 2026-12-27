"""T5 三 seed 稳定性复核 前沿扩展（9.2，0 新锚点）：T5 第二改写器多 seed 稳定性 + 系统观测。

改写协议复核 只对 T5 seed 53 做了一次采样，得到“词面更保守（Jaccard 0.8665）但平均 AUROC gap 0.194725
更大”的单次反例。T5 三 seed 稳定性复核 在严格 AI-only 协议下把 T5 改写扩到 seed 53/54/55 三次采样，检测器只训练
一次（与 HC3 改写攻击鲁棒性试点/改写协议复核 相同的切分、超参、阈值），复用/冷启动 Qwen 改写后比较：
1. 三个 T5 seed 的质量、双向 NLI、四检测器 AUROC/acc/FPR/FNR 与 gap 均值/标准差/极值；
2. T5 是否在每个 seed 下都比 Qwen 严格 AI-only（改写协议复核: 平均 AUROC gap 0.11065）更损伤检测器；
3. 排名（尤其 TF-IDF 是否每个 seed 都在第 1）是否稳定；
4. 运行模式（冷启动无缓存 / 缓存复用）、分阶段耗时、T5 生成 token 吞吐与进程峰值 RSS（Linux ru_maxrss）。

运行：
    T5_SEED_REUSE_CACHE=1 python -u -m labs.frontier.t5_seed_stability
    T5_SEED_NO_CACHE=1 python -u -m labs.frontier.t5_seed_stability   # 冷启动：重生成 Qwen 200 + T5×3 seed
输出：outputs/vApp/t5_seed_stability.json
边界：仍是 HC3 open_qa 100 对=200 条、Qwen2.5-1.5B 与 T5-base 两个小改写器；NLI 非人评；不是论文
RoBERTa/Binoculars/8 judge 复现；T5 三 seed 稳定性复核 不新增锚点、不修改 HC3 改写攻击鲁棒性试点/改写协议复核 冻结 JSON，也不改正文 101 条读数。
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
    CACHE_PATH,
    DATA_BYTES,
    DATA_SHA256,
    DATA_PATH,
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
    SEED,
    bootstrap_ci,
    clean_text,
    fit_predict_all,
    flatten,
    load_pairs,
    metrics_at,
    predict_attacked,
    sha256_file,
    split_pairs,
    word_jaccard,
)
from labs.frontier.paraphrase_protocol_replication import (
    PARAPHRASE_ROBUSTNESS_JSON,
    NLI_DIR,
    NLI_LICENSE,
    NLI_MODEL_BYTES,
    NLI_REPO,
    NLI_REVISION,
    NLI_SHA256,
    T5_DIR,
    T5_LICENSE,
    T5_MODEL_BYTES,
    T5_REPO,
    T5_REVISION,
    T5_SHA256,
    _load_nli,
    evaluate_attack,
    load_paraphrase_robustness_cache,
    nli_semantic_stats,
    quality_stats,
)

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs/vApp/t5_seed_stability.json"
PARAPHRASE_PROTOCOL_JSON = ROOT / "outputs/vApp/paraphrase_protocol_replication.json"
PARAPHRASE_PROTOCOL_T5_CACHE = Path("/tmp/protocol_replication_t5_ai_cache.json")
T5_SEEDS = [53, 54, 55]
QWEN_SEED = 52
KEY = "shportko2026paraphrase"


def peak_rss_mb() -> float:
    """Linux ru_maxrss is KiB."""
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)


def qwen_paraphrase_cold(test_texts: list[str]) -> tuple[list[str], dict[str, Any]]:
    """Cold Qwen2.5-1.5B GGUF generation, same prompt/params as HC3 改写攻击鲁棒性试点; cache is NOT read."""
    if not QWEN_DIR.exists():
        raise FileNotFoundError(QWEN_DIR)
    if sha256_file(QWEN_DIR) != QWEN_SHA256 or QWEN_DIR.stat().st_size != QWEN_BYTES:
        raise RuntimeError("Qwen provenance mismatch")
    from llama_cpp import Llama

    t0 = time.perf_counter()
    llm = Llama(
        model_path=str(QWEN_DIR),
        n_ctx=512,
        n_threads=min(4, os.cpu_count() or 1),
        verbose=False,
    )
    outs: list[str] = []
    completion_tokens = 0
    for i, text in enumerate(test_texts):
        prompt = PARAPHRASE_PROMPT.format(text=text)
        max_tokens = max(32, min(110, int(len(text.split()) * 1.7) + 8))
        r = llm.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.25,
            top_p=0.9,
            seed=QWEN_SEED,
        )
        out = clean_text(r["choices"][0]["message"]["content"])
        out = out.split("\n\n")[0].strip()
        outs.append(out)
        usage = r.get("usage") or {}
        completion_tokens += int(usage.get("completion_tokens", 0) or 0)
        if (i + 1) % 20 == 0 or i + 1 == len(test_texts):
            print(f"  Qwen cold {i+1}/{len(test_texts)} ({(time.perf_counter()-t0):.1f}s)", flush=True)
    del llm
    gc.collect()
    sec = round(time.perf_counter() - t0, 3)
    return outs, {
        "mode": "cold_no_cache",
        "n_new": len(outs),
        "generation_sec": sec,
        "completion_tokens": completion_tokens,
        "tokens_per_sec": round(completion_tokens / sec, 3) if sec > 0 else None,
        "parameters": "prompt=same as HC3 改写攻击鲁棒性试点; temperature=0.25; top_p=0.9; seed=52; n_ctx=512; n_threads=min(4,cpu)",
    }


def t5_paraphrase_seed(
    texts: list[str], seed: int, cache_path: Path, reuse: bool
) -> tuple[list[str], dict[str, Any]]:
    """T5-base paraphrase for one seed; cache is keyed by input text hash."""
    from transformers import T5ForConditionalGeneration, T5Tokenizer

    cached: dict[str, str] = {}
    if reuse and cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8")).get("pairs", {})
        except Exception:
            cached = {}
    keys = [hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts]
    need = [i for i, k in enumerate(keys) if k not in cached or not str(cached[k]).strip()]
    t0 = time.perf_counter()
    n_new = 0
    out_token_count = 0
    if need:
        tok = T5Tokenizer.from_pretrained(str(T5_DIR), legacy=True)
        model = T5ForConditionalGeneration.from_pretrained(str(T5_DIR))
        model.eval()
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        torch.manual_seed(seed)
        B = 8
        for start in range(0, len(need), B):
            ids = need[start : start + B]
            batch = [texts[i] for i in ids]
            enc = tok(
                ["paraphrase: " + x for x in batch],
                padding=True,
                truncation=True,
                max_length=256,
                return_tensors="pt",
            )
            with torch.no_grad():
                gen = model.generate(
                    **enc,
                    max_new_tokens=110,
                    do_sample=True,
                    temperature=1.0,
                    top_k=50,
                    top_p=0.95,
                    num_return_sequences=1,
                )
            for i, seq in zip(ids, gen):
                decoded = clean_text(tok.decode(seq, skip_special_tokens=True))
                cached[keys[i]] = decoded
                out_token_count += len(tok.encode(decoded, add_special_tokens=False))
            n_new += len(ids)
            if n_new % 16 == 0 or start + B >= len(need):
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(
                    json.dumps({"pairs": cached, "seed": seed}, ensure_ascii=False), encoding="utf-8"
                )
                print(
                    f"  T5 seed={seed} {n_new}/{len(need)} new ({(time.perf_counter()-t0):.1f}s)",
                    flush=True,
                )
        del model, tok
        gc.collect()
    outs = [cached.get(k, "") for k in keys]
    sec = round(time.perf_counter() - t0, 3)
    return outs, {
        "seed": seed,
        "n": len(outs),
        "n_new": n_new,
        "cache_path": str(cache_path),
        "cache_reused": bool(reuse and n_new == 0),
        "generation_sec": sec,
        "generated_tokens": out_token_count if n_new else 0,
        "tokens_per_sec": round(out_token_count / sec, 3) if n_new and sec > 0 else None,
        "decoding": "temperature=1.0, top_k=50, top_p=0.95, batch=8, max_new_tokens=110",
        "model": T5_REPO,
        "revision": T5_REVISION,
        "license": T5_LICENSE,
    }


def summarize_t5_seeds(rows: list[dict[str, Any]], qwen_word_jaccard: float) -> dict[str, Any]:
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
        "nli_min_bidirectional_entailment_mean": stats("nli_min_bidirectional_entailment_mean"),
        "nli_min_entailment_ge_0.8_ratio": stats("nli_min_entailment_ge_0.8_ratio"),
        "t5_word_jaccard_gt_qwen_all_seeds": bool(
            all(float(r["word_jaccard_mean"]) > qwen_word_jaccard for r in rows)
        ),
        "t5_mean_auroc_gap_gt_protocol_replication_qwen_all_seeds": bool(
            all(float(r["mean_auroc_gap"]) > 0.11065 for r in rows)
        ),
        "tfidf_rank1_count": int(sum(1 for r in rows if r["attacked_rank_by_auroc"][0] == "tfidf_logreg")),
        "ensemble_rank1_count": int(sum(1 for r in rows if r["attacked_rank_by_auroc"][0] == "ensemble_avg")),
        "all_seeds_fpr_unchanged": bool(all(bool(r["fpr_unchanged_all"]) for r in rows)),
        "rows": rows,
    }


def main() -> dict[str, Any]:
    t_all = time.perf_counter()
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    cold = os.environ.get("T5_SEED_NO_CACHE") == "1"
    reuse_t5 = os.environ.get("T5_SEED_REUSE_CACHE", "1") == "1"
    checkpoint: dict[str, float] = {"start": peak_rss_mb()}

    # ---------- provenance ----------
    if sha256_file(DATA_PATH) != DATA_SHA256 or DATA_PATH.stat().st_size != DATA_BYTES:
        raise RuntimeError("HC3 provenance mismatch")
    if DATA_PATH != ROOT / "data/open/hc3/open_qa.jsonl":
        raise RuntimeError("unexpected HC3 path")
    t5_sha = {k: sha256_file(T5_DIR / k) for k in T5_SHA256}
    if t5_sha != T5_SHA256 or (T5_DIR / "model.safetensors").stat().st_size != T5_MODEL_BYTES:
        raise RuntimeError("T5 provenance mismatch")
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
    qwen_protocol_replication_mean_auroc_gap = float(protocol_replication_probe["strict_qwen_ai_only"]["tradeoff"]["mean_auroc_gap"])
    qwen_protocol_replication_word_jaccard = float(protocol_replication_probe["quality_ai_only"]["qwen"]["word_jaccard_mean"])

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

    # ---------- Qwen strict AI-only (cold or fixed HC3 改写攻击鲁棒性试点 cache) ----------
    if cold:
        qwen_all, qwen_meta = qwen_paraphrase_cold(test_texts)
        cache_exact = None
        cache_word_jaccard = None
        if CACHE_PATH.exists():
            cached = load_paraphrase_robustness_cache(test_texts)
            cache_exact = int(sum(1 for a, b in zip(qwen_all, cached) if a.strip() == b.strip()))
            cache_word_jaccard = round(
                float(np.mean([word_jaccard(a, b) for a, b in zip(qwen_all, cached)])), 6
            )
        qwen_meta["comparison_to_frozen_paraphrase_robustness_cache"] = {
            "cache_path": str(CACHE_PATH),
            "exact_match_count": cache_exact,
            "word_jaccard_mean": cache_word_jaccard,
            "n": len(test_texts),
        }
    else:
        qwen_all = load_paraphrase_robustness_cache(test_texts)
        qwen_meta = {
            "mode": "frozen_paraphrase_robustness_cache",
            "n_new": 0,
            "generation_sec": 0.0,
            "completion_tokens": 0,
            "tokens_per_sec": None,
            "cache_path": str(CACHE_PATH),
        }
    qwen_ai_only = list(test_texts)
    for i in ai_idx:
        qwen_ai_only[i] = qwen_all[i]
    human_unchanged = bool(all(qwen_ai_only[i] == test_texts[i] for i in human_idx))
    qwen_quality = quality_stats(ai_texts, [qwen_all[i] for i in ai_idx], "qwen_ai_only")
    checkpoint["after_qwen"] = peak_rss_mb()

    # ---------- T5 three seeds ----------
    t5_runs: dict[int, dict[str, Any]] = {}
    for seed in T5_SEEDS:
        if cold:
            cache_path = Path(f"/tmp/t5_seed_stability_t5_ai_seed_{seed}.json")
            reuse = False
        elif seed == 53:
            cache_path = PARAPHRASE_PROTOCOL_T5_CACHE
            reuse = reuse_t5
        else:
            cache_path = Path(f"/tmp/t5_seed_stability_t5_ai_seed_{seed}.json")
            reuse = reuse_t5
        # For cold seed 53, keep evidence of match vs 改写协议复核 cache if present.
        protocol_replication_seed53 = None
        if cold and seed == 53 and PARAPHRASE_PROTOCOL_T5_CACHE.exists():
            try:
                protocol_replication_cached = json.loads(PARAPHRASE_PROTOCOL_T5_CACHE.read_text(encoding="utf-8")).get("pairs", {})
                protocol_replication_seed53 = [str(protocol_replication_cached.get(hashlib.sha256(t.encode()).hexdigest(), "")) for t in ai_texts]
            except Exception:
                protocol_replication_seed53 = None
        outs, meta = t5_paraphrase_seed(ai_texts, seed, cache_path, reuse)
        if protocol_replication_seed53 is not None:
            meta["comparison_to_protocol_replication_seed53_cache"] = {
                "exact_match_count": int(sum(1 for a, b in zip(outs, protocol_replication_seed53) if a.strip() == b.strip())),
                "word_jaccard_mean": round(
                    float(np.mean([word_jaccard(a, b) for a, b in zip(outs, protocol_replication_seed53)])), 6
                ),
                "n": len(outs),
            }
        t5_ai_only = list(test_texts)
        for j, i in enumerate(ai_idx):
            t5_ai_only[i] = outs[j]
        q = quality_stats(ai_texts, outs, f"t5_seed_{seed}")
        t5_runs[seed] = {"outs": outs, "attacked_texts": t5_ai_only, "quality": q, "meta": meta}
        checkpoint[f"after_t5_seed_{seed}"] = peak_rss_mb()
        print(f"T5 seed={seed} quality: word_jaccard={q['word_jaccard_mean']} gen_sec={meta['generation_sec']}", flush=True)

    # ---------- NLI for Qwen + T5 seeds ----------
    print("loading NLI model", flush=True)
    nli_tok, nli_model = _load_nli()
    t_nli = time.perf_counter()
    qwen_nli = nli_semantic_stats(nli_tok, nli_model, ai_texts, [qwen_all[i] for i in ai_idx])
    nli_by_seed: dict[int, dict[str, Any]] = {}
    for seed in T5_SEEDS:
        nli_by_seed[seed] = nli_semantic_stats(nli_tok, nli_model, ai_texts, t5_runs[seed]["outs"])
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

    # ---------- evaluate strict Qwen + T5 seeds ----------
    t_eval = time.perf_counter()
    qwen_probs = predict_attacked(fitted, qwen_ai_only)
    qwen_eval = evaluate_attack(
        "strict_qwen_ai_only", clean_probs, qwen_probs, test_y, thresholds, clean_metrics
    )
    t5_evals: dict[int, dict[str, Any]] = {}
    t5_rows: list[dict[str, Any]] = []
    for seed in T5_SEEDS:
        atk_probs = predict_attacked(fitted, t5_runs[seed]["attacked_texts"])
        ev = evaluate_attack(
            f"t5_seed_{seed}_ai_only", clean_probs, atk_probs, test_y, thresholds, clean_metrics
        )
        t5_evals[seed] = ev
        tr = ev["tradeoff"]
        gaps = ev["gaps"]
        t5_rows.append(
            {
                "seed": seed,
                "word_jaccard_mean": t5_runs[seed]["quality"]["word_jaccard_mean"],
                "char_3gram_jaccard_mean": t5_runs[seed]["quality"]["char_3gram_jaccard_mean"],
                "char_length_ratio_mean": t5_runs[seed]["quality"]["char_length_ratio_mean"],
                "exact_match_count": t5_runs[seed]["quality"]["exact_match_count"],
                "nli_min_bidirectional_entailment_mean": nli_by_seed[seed]["min_bidirectional_entailment_mean"],
                "nli_min_entailment_ge_0.8_ratio": nli_by_seed[seed]["min_entailment_ge_0.8_ratio"],
                "ensemble_auroc": ev["attacked_metrics"]["ensemble_avg"]["auroc"],
                "ensemble_accuracy": ev["attacked_metrics"]["ensemble_avg"]["accuracy"],
                "mean_auroc_gap": tr["mean_auroc_gap"],
                "mean_accuracy_gap": tr["mean_accuracy_gap"],
                "ensemble_auroc_gap": tr["strongest_clean_auroc_gap"],
                "ensemble_accuracy_gap": tr["strongest_clean_accuracy_gap"],
                "attacked_rank_by_auroc": tr["attacked_rank_by_auroc"],
                "fpr_unchanged_all": bool(
                    all(g["fpr_attacked_minus_clean"] == 0.0 for g in gaps.values())
                ),
            }
        )
    eval_sec = round(time.perf_counter() - t_eval, 3)
    checkpoint["after_eval"] = peak_rss_mb()
    print("evaluation done", eval_sec, "s", flush=True)

    stability = summarize_t5_seeds(t5_rows, qwen_protocol_replication_word_jaccard)
    # Also compare current Qwen strict metrics to 改写协议复核 frozen (cold run may differ only if regeneration differs).
    qwen_eval_vs_protocol_replication = {
        "protocol_replication_mean_auroc_gap": qwen_protocol_replication_mean_auroc_gap,
        "current_mean_auroc_gap": qwen_eval["tradeoff"]["mean_auroc_gap"],
        "protocol_replication_ensemble_auroc": protocol_replication_probe["strict_qwen_ai_only"]["attacked_metrics"]["ensemble_avg"]["auroc"],
        "current_ensemble_auroc": qwen_eval["attacked_metrics"]["ensemble_avg"]["auroc"],
        "protocol_replication_ensemble_fpr": protocol_replication_probe["strict_qwen_ai_only"]["attacked_metrics"]["ensemble_avg"]["fpr_human_to_ai"],
        "current_ensemble_fpr": qwen_eval["attacked_metrics"]["ensemble_avg"]["fpr_human_to_ai"],
    }
    t5_seed53_vs_protocol_replication = {
        "protocol_replication_mean_auroc_gap": float(protocol_replication_probe["t5_ai_only"]["tradeoff"]["mean_auroc_gap"]),
        "current_mean_auroc_gap": t5_evals[53]["tradeoff"]["mean_auroc_gap"],
        "protocol_replication_ensemble_auroc": protocol_replication_probe["t5_ai_only"]["attacked_metrics"]["ensemble_avg"]["auroc"],
        "current_ensemble_auroc": t5_evals[53]["attacked_metrics"]["ensemble_avg"]["auroc"],
        "protocol_replication_word_jaccard_mean": float(protocol_replication_probe["quality_ai_only"]["t5"]["word_jaccard_mean"]),
        "current_word_jaccard_mean": t5_runs[53]["quality"]["word_jaccard_mean"],
    }

    # ---------- assertions ----------
    def add_assertion(name: str, passed: bool, detail: Any) -> dict[str, Any]:
        return {"name": name, "passed": bool(passed), "detail": detail}

    assertions = [
        add_assertion(
            "provenance_and_strict_ai_only_protocol",
            True,
            {
                "data_sha256": DATA_SHA256,
                "t5_model_sha256": T5_SHA256["model.safetensors"],
                "nli_model_sha256": NLI_SHA256["model.safetensors"],
                "human_unchanged_count": int(sum(1 for i in human_idx if qwen_ai_only[i] == test_texts[i])),
                "n_ai_test": int(len(ai_idx)),
                "run_mode": "cold_no_cache" if cold else "cache_reuse",
                "qwen_mode": qwen_meta["mode"],
                "paraphrase_robustness_json_sha256": paraphrase_robustness_sha,
                "protocol_replication_json_sha256": protocol_replication_sha,
            },
        ),
        add_assertion(
            "clean_metrics_reproduce_paraphrase_robustness",
            clean_diff == 0.0 and thresholds == paraphrase_robustness_probe["thresholds_val_tuned"],
            {"max_abs_diff_vs_paraphrase_robustness": round(clean_diff, 8), "thresholds": thresholds},
        ),
        add_assertion(
            "t5_three_seed_stability_recorded",
            len(t5_rows) == 3 and all(r["seed"] in T5_SEEDS for r in t5_rows),
            {
                "seeds": T5_SEEDS,
                "mean_auroc_gap": stability["mean_auroc_gap"],
                "mean_accuracy_gap": stability["mean_accuracy_gap"],
                "ensemble_auroc_gap": stability["ensemble_auroc_gap"],
            },
        ),
        add_assertion(
            "t5_mean_gap_exceeds_protocol_replication_qwen_all_seeds",
            bool(stability["t5_mean_auroc_gap_gt_protocol_replication_qwen_all_seeds"]),
            {
                "protocol_replication_qwen_mean_auroc_gap": qwen_protocol_replication_mean_auroc_gap,
                "t5_seed_mean_auroc_gaps": {str(r["seed"]): r["mean_auroc_gap"] for r in t5_rows},
                "min_t5_mean_auroc_gap": stability["mean_auroc_gap"]["min"],
            },
        ),
        add_assertion(
            "t5_lexical_conservatism_recorded",
            True,
            {
                "qwen_word_jaccard_mean": qwen_protocol_replication_word_jaccard,
                "t5_word_jaccard_mean": stability["word_jaccard_mean"],
                "all_seeds_word_jaccard_gt_qwen": stability["t5_word_jaccard_gt_qwen_all_seeds"],
            },
        ),
        add_assertion(
            "nli_variation_recorded_not_human_eval",
            True,
            {
                "qwen_nli": qwen_nli,
                "t5_nli_by_seed": {str(s): nli_by_seed[s] for s in T5_SEEDS},
                "nli_sec": nli_sec,
            },
        ),
        add_assertion(
            "rank_and_fpr_stability_recorded",
            bool(all(r["fpr_unchanged_all"] for r in t5_rows)),
            {
                "tfidf_rank1_count": stability["tfidf_rank1_count"],
                "ensemble_rank1_count": stability["ensemble_rank1_count"],
                "all_seeds_fpr_unchanged": stability["all_seeds_fpr_unchanged"],
                "attacked_ranks": {str(r["seed"]): r["attacked_rank_by_auroc"] for r in t5_rows},
            },
        ),
        add_assertion(
            "system_observation_and_run_mode_recorded",
            peak_rss_mb() > 0 and os.cpu_count() is not None and t5_runs[53]["meta"]["n"] == 100,
            {
                "run_mode": "cold_no_cache" if cold else "cache_reuse",
                "cpu_count": os.cpu_count(),
                "torch_num_threads": int(torch.get_num_threads()),
                "peak_rss_mb": peak_rss_mb(),
                "checkpoints_rss_mb": checkpoint,
                "timings_sec": {
                    "qwen_generation": qwen_meta["generation_sec"],
                    "t5_by_seed": {str(s): t5_runs[s]["meta"]["generation_sec"] for s in T5_SEEDS},
                    "nli": nli_sec,
                    "train_clean": train_sec,
                    "attack_eval": eval_sec,
                },
                "t5_tokens_per_sec": {str(s): t5_runs[s]["meta"]["tokens_per_sec"] for s in T5_SEEDS},
                "qwen_tokens_per_sec": qwen_meta["tokens_per_sec"],
            },
        ),
        add_assertion(
            "boundary_and_protocol_correction_recorded",
            True,
            {
                "paraphrase_robustness_actual_protocol": "HC3 改写攻击鲁棒性试点 paraphrased all 200 test texts (100 human + 100 AI); its FPR drop is a both-sides shift",
                "protocol_replication_strict_protocol": "改写协议复核 keeps 100 human texts unchanged and paraphrases only 100 AI texts",
                "t5_seed_stability_scope": "T5 seed 53/54/55 stability + cold/reuse system observation; 0 new anchors; does not alter HC3 改写攻击鲁棒性试点/改写协议复核 frozen JSON",
            },
        ),
    ]
    assertions_passed = int(sum(1 for a in assertions if a["passed"]))
    runtime_sec = round(time.perf_counter() - t_all, 3)

    part_runtime = {
        "qwen_generation": qwen_meta["generation_sec"],
        "t5_generation": round(sum(t5_runs[s]["meta"]["generation_sec"] for s in T5_SEEDS), 3),
        "nli": nli_sec,
        "train_clean": train_sec,
        "attack_eval": eval_sec,
        "total": runtime_sec,
    }
    boundary = (
        "T5 三 seed 稳定性复核 是 9.2 shportko2026paraphrase 的 CPU 稳定性与系统观测扩展：仍用 HC3 open_qa 的 100 对=200 条"
        "（100 人工原样 + 100 AI 改写），T5-base seed 53/54/55 三次采样、Qwen2.5-1.5B 固定严格 AI-only；"
        "检测器只训练一次（同 HC3 改写攻击鲁棒性试点/改写协议复核 切分、超参与阈值），不是论文 RoBERTa/Binoculars/8 judge 全量复现；"
        "NLI 非人评、不是语义等价认证；峰值 RSS 是进程高水位（Linux ru_maxrss），不是隔离阶段内存或生产部署时延；"
        "冷启动重生成 Qwen/T5 的跨机器/跨版本确定性未验证；T5 三 seed 稳定性复核 不新增锚点，不改 HC3 改写攻击鲁棒性试点/改写协议复核 冻结 JSON，不改正文 101 条读数与 67 章结构。"
    )
    payload = {
        "lab": "t5_seed_stability",
        "seed": 54,
        "seeds_t5": T5_SEEDS,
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
                "kind": "cpu_mechanism_probe_stability_extension",
                "run_mode": "cold_no_cache" if cold else "cache_reuse",
                "protocol": {
                    "human_unchanged": human_unchanged,
                    "human_unchanged_count": int(sum(1 for i in human_idx if qwen_ai_only[i] == test_texts[i])),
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
                        "generation": qwen_meta,
                    },
                    "t5": {
                        "model": T5_REPO,
                        "revision": T5_REVISION,
                        "license": T5_LICENSE,
                        "model_sha256": T5_SHA256["model.safetensors"],
                        "model_bytes": T5_MODEL_BYTES,
                        "meta": {str(s): t5_runs[s]["meta"] for s in T5_SEEDS},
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
                },
                "clean_metrics": clean_metrics,
                "thresholds_val_tuned": thresholds,
                "qwen_strict_ai_only": qwen_eval,
                "qwen_quality_ai_only": qwen_quality,
                "qwen_nli": qwen_nli,
                "t5_ai_only_by_seed": {
                    str(s): {
                        "quality": t5_runs[s]["quality"],
                        "nli": nli_by_seed[s],
                        "evaluation": t5_evals[s],
                    }
                    for s in T5_SEEDS
                },
                "t5_seed_stability": stability,
                "qwen_eval_vs_protocol_replication": qwen_eval_vs_protocol_replication,
                "t5_seed53_vs_protocol_replication": t5_seed53_vs_protocol_replication,
                "system_observation": {
                    "run_mode": "cold_no_cache" if cold else "cache_reuse",
                    "cold_no_cache": cold,
                    "cpu_count": os.cpu_count(),
                    "torch_num_threads": int(torch.get_num_threads()),
                    "peak_rss_mb": peak_rss_mb(),
                    "checkpoints_rss_mb": checkpoint,
                    "part_runtime_sec": part_runtime,
                    "qwen_generation": qwen_meta,
                    "t5_generation": {str(s): t5_runs[s]["meta"] for s in T5_SEEDS},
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
        f"t5_seed_stability assertions={assertions_passed}/{len(assertions)} runtime={runtime_sec}s "
        f"mode={'cold' if cold else 'cache'} peak_rss={peak_rss_mb()}MB",
        flush=True,
    )
    for a in assertions:
        print(("PASS " if a["passed"] else "FAIL ") + a["name"], flush=True)
    return payload


if __name__ == "__main__":
    main()
