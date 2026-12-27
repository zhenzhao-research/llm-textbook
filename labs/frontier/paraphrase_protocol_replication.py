"""改写协议复核 前沿锚点 Lab（9.2 扩展）：改写攻击协议纠正 + 第二改写器 + NLI 语义保持。

背景：HC3 改写攻击鲁棒性试点 冻结 JSON 的 `paraphrase_texts(llm, test_texts)` 实际把测试集 200 条（100 人工 + 100 AI）
都做了改写；因此 HC3 改写攻击鲁棒性试点 的 FPR 变化混入了“人工文本也被改写”的分布偏移，不能直接当作“只改写 AI
文本的逃逸攻击”。改写协议复核 不改 HC3 改写攻击鲁棒性试点 JSON，而是复用其缓存与训练流程：
1. 用 HC3 改写攻击鲁棒性试点 缓存重评“只改写 AI 文本”的严格逃逸设定（人工文本原样保留）；
2. 新增 Vamsi/T5_Paraphrase_Paws（MIT）作为词面更保守的第二改写器（Jaccard 更高，但检测器 gap 不一定更小），只改写 100 条 AI 测试文本；
3. 用 cross-encoder/nli-deberta-v3-xsmall（Apache-2.0）做双向 NLI 语义保持检查；
4. 记录 HC3 改写攻击鲁棒性试点 双向改写 vs 改写协议复核 AI-only 的协议差、干净集复现、排名/两难与 bootstrap CI。

运行：
    PARAPHRASE_PROTOCOL_REUSE_CACHE=1 python -u -m labs.frontier.paraphrase_protocol_replication
输出：outputs/vApp/paraphrase_protocol_replication.json
边界：单一 1.5B Qwen + T5-base 两个改写器；200 条测试；NLI 不是人评；仍不是论文 RoBERTa/Binoculars/
8 judge 复现；同题共享问题上下文；改写协议复核 只做协议纠正与机制扩展，不新增前沿锚点，不改 HC3 改写攻击鲁棒性试点 冻结数字。
"""

from __future__ import annotations

import gc
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from sklearn.metrics import accuracy_score, roc_auc_score

from llmbook.utils.jsonio import write_json
from labs.frontier.paraphrase_robustness import (
    CACHE_PATH,
    DATA_BYTES,
    DATA_PATH,
    DATA_SHA256,
    DISTIL_DIR,
    DISTIL_SHA256,
    N_TEST_PAIRS,
    SEED,
    bootstrap_ci,
    char_ngram_jaccard,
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

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs/vApp/paraphrase_protocol_replication.json"
PARAPHRASE_ROBUSTNESS_JSON = ROOT / "outputs/vApp/paraphrase_robustness.json"
T5_CACHE_PATH = Path("/tmp/protocol_replication_t5_ai_cache.json")
RANDOM_SEED = 53

T5_DIR = Path(os.environ.get("LLMBOOK_MODELS_DIR", str(Path.home() / "models"))) / "t5-paraphrase-paws"
T5_REPO = "Vamsi/T5_Paraphrase_Paws"
T5_REVISION = "0cdb80ebd842247aad0359d91d953a9c6f651a93"
T5_LICENSE = "MIT"
T5_SHA256 = {
    "config.json": "46dd7cb62d29c81fb551e0ef1ea274c24a46ba441eeb948897706252933df033",
    "model.safetensors": "f4a7d691b8add83ca47dc6da06256e97126a06095528e8fc9c7cb29d652f698a",
    "spiece.model": "d60acb128cf7b7f2536e8f38a5b18a05535c9e14c7a355904270e15b0945ea86",
    "tokenizer_config.json": "994f46754c5bf4014f1aa92d34b1374319c3a6b3f702105cd5b742beaecd18ce",
    "LICENSE": "f1aee02f7bfa605c3b2d4625f307a46ad34cecbf4fc0b902e66fa0e9ed1a2577",
}
T5_MODEL_BYTES = 891646390

NLI_DIR = Path(os.environ.get("LLMBOOK_MODELS_DIR", str(Path.home() / "models"))) / "nli-deberta-v3-xsmall"
NLI_REPO = "cross-encoder/nli-deberta-v3-xsmall"
NLI_REVISION = "a150876415327c80daeff35ca6f68f5ed8cf5c24"
NLI_LICENSE = "Apache-2.0"
NLI_SHA256 = {
    "config.json": "8d9f07bf7ba54a6fc3b1962483056f94c39dcf188db4cf61843e1c88f94b2342",
    "model.safetensors": "4e4fc4977f8d29d2a164255c8f69b9d6c158deeb309bb5e70445b94666ccd9e9",
    "spm.model": "c679fbf93643d19aab7ee10c0b99e460bdbc02fedf34b92b05af343b4af586fd",
    "tokenizer.json": "5124ef2ead1a10a717703bc436de7f353da76d6340e4587719b42b1693707964",
}
NLI_MODEL_BYTES = 283353172


def load_paraphrase_robustness_cache(test_texts: list[str]) -> list[str]:
    """Load Qwen paraphrases from HC3 改写攻击鲁棒性试点 cache; every test text must be present."""
    if not CACHE_PATH.exists():
        raise FileNotFoundError(f"HC3 改写攻击鲁棒性试点 cache missing: {CACHE_PATH}")
    data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    pairs = data.get("pairs", {}) if isinstance(data, dict) else {}
    out: list[str] = []
    missing = 0
    for text in test_texts:
        key = hashlib.sha256(text.encode("utf-8")).hexdigest()
        value = pairs.get(key)
        if not isinstance(value, str) or not value.strip():
            missing += 1
            value = ""
        out.append(clean_text(value))
    if missing:
        raise RuntimeError(f"HC3 改写攻击鲁棒性试点 cache missing {missing}/{len(test_texts)} test texts")
    return out


def t5_paraphrase(texts: list[str]) -> tuple[list[str], dict[str, Any]]:
    """T5-base paraphrase on CPU; cache only the 100 AI texts by default."""
    from transformers import T5ForConditionalGeneration, T5Tokenizer

    cached: dict[str, str] = {}
    if os.environ.get("PARAPHRASE_PROTOCOL_REUSE_CACHE") == "1" and T5_CACHE_PATH.exists():
        try:
            cached = json.loads(T5_CACHE_PATH.read_text(encoding="utf-8")).get("pairs", {})
        except Exception:
            cached = {}
    keys = [hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts]
    need = [i for i, k in enumerate(keys) if k not in cached or not str(cached[k]).strip()]
    t0 = time.perf_counter()
    n_new = 0
    if need:
        tok = T5Tokenizer.from_pretrained(str(T5_DIR), legacy=True)
        model = T5ForConditionalGeneration.from_pretrained(str(T5_DIR))
        model.eval()
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        torch.manual_seed(RANDOM_SEED)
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
                cached[keys[i]] = clean_text(tok.decode(seq, skip_special_tokens=True))
            n_new += len(ids)
            if n_new % 16 == 0 or start + B >= len(need):
                T5_CACHE_PATH.write_text(
                    json.dumps({"pairs": cached}, ensure_ascii=False), encoding="utf-8"
                )
                print(f"  T5 paraphrased {n_new}/{len(need)} new ({(time.perf_counter()-t0):.1f}s)", flush=True)
        del model, tok
        gc.collect()
    out = [cached.get(k, "") for k in keys]
    meta = {
        "n": len(out),
        "n_new": n_new,
        "model": T5_REPO,
        "revision": T5_REVISION,
        "license": T5_LICENSE,
        "decoding": "beam-free sampling, temperature=1.0, top_k=50, top_p=0.95, batch=8, seed=53",
        "generation_sec": round(time.perf_counter() - t0, 3),
    }
    return out, meta


def _load_nli():
    # This environment's torch build lacks torch.jit.script; DeBERTa's modeling file
    # uses it only as a decorator. Identity decorator keeps eager inference working.
    if not hasattr(torch.jit, "script"):
        torch.jit.script = lambda f: f  # type: ignore[attr-defined]
    from transformers import AutoTokenizer
    from transformers.models.deberta_v2.modeling_deberta_v2 import (
        DebertaV2ForSequenceClassification,
    )

    tok = AutoTokenizer.from_pretrained(str(NLI_DIR))
    model = DebertaV2ForSequenceClassification.from_pretrained(str(NLI_DIR))
    model.eval()
    return tok, model


def _nli_probs(tok: Any, model: Any, premises: list[str], hypotheses: list[str]) -> np.ndarray:
    out: list[np.ndarray] = []
    bs = 16
    with torch.no_grad():
        for start in range(0, len(premises), bs):
            b = tok(
                premises[start : start + bs],
                hypotheses[start : start + bs],
                padding=True,
                truncation=True,
                max_length=256,
                return_tensors="pt",
            )
            logits = model(**b).logits
            out.append(torch.softmax(logits, dim=-1).cpu().numpy())
    return np.concatenate(out, axis=0)


def nli_semantic_stats(tok: Any, model: Any, orig: list[str], para: list[str]) -> dict[str, Any]:
    """Bidirectional NLI: original -> paraphrase and paraphrase -> original."""
    fwd = _nli_probs(tok, model, orig, para)
    rev = _nli_probs(tok, model, para, orig)
    # id2label = {0: contradiction, 1: entailment, 2: neutral}
    ent_f = fwd[:, 1]
    ent_r = rev[:, 1]
    ent_min = np.minimum(ent_f, ent_r)
    contra = np.maximum(fwd[:, 0], rev[:, 0])
    return {
        "n": len(orig),
        "label_map": {"0": "contradiction", "1": "entailment", "2": "neutral"},
        "entailment_orig_to_para_mean": round(float(ent_f.mean()), 6),
        "entailment_para_to_orig_mean": round(float(ent_r.mean()), 6),
        "min_bidirectional_entailment_mean": round(float(ent_min.mean()), 6),
        "min_bidirectional_entailment_median": round(float(np.median(ent_min)), 6),
        "min_entailment_ge_0.5_ratio": round(float((ent_min >= 0.5).mean()), 6),
        "min_entailment_ge_0.8_ratio": round(float((ent_min >= 0.8).mean()), 6),
        "max_contradiction_mean": round(float(contra.mean()), 6),
        "contradiction_ge_0.5_ratio": round(float((contra >= 0.5).mean()), 6),
    }


def quality_stats(orig: list[str], para: list[str], label: str) -> dict[str, Any]:
    wj = np.asarray([word_jaccard(a, b) for a, b in zip(orig, para)], dtype=float)
    cj = np.asarray([char_ngram_jaccard(a, b) for a, b in zip(orig, para)], dtype=float)
    lr = np.asarray([len(b) / max(1, len(a)) for a, b in zip(orig, para)], dtype=float)
    wr = np.asarray(
        [len(b.split()) / max(1, len(a.split())) for a, b in zip(orig, para)], dtype=float
    )
    return {
        "label": label,
        "n": len(para),
        "empty_count": int(sum(1 for b in para if not b.strip())),
        "exact_match_count": int(sum(1 for a, b in zip(orig, para) if a.strip() == b.strip())),
        "word_jaccard_mean": round(float(wj.mean()), 6),
        "word_jaccard_median": round(float(np.median(wj)), 6),
        "word_jaccard_p10": round(float(np.percentile(wj, 10)), 6),
        "char_3gram_jaccard_mean": round(float(cj.mean()), 6),
        "char_3gram_jaccard_median": round(float(np.median(cj)), 6),
        "char_length_ratio_mean": round(float(lr.mean()), 6),
        "char_length_ratio_median": round(float(np.median(lr)), 6),
        "word_length_ratio_mean": round(float(wr.mean()), 6),
        "very_short_ratio": round(float((np.asarray([len(b) for b in para]) < 40).mean()), 6),
        "examples": [
            {"orig": orig[i][:240], "paraphrase": para[i][:260]}
            for i in range(min(3, len(orig)))
        ],
    }


def paired_gap_ci(
    y: np.ndarray, pc: np.ndarray, pa: np.ndarray, thr: float, n_boot: int = 500
) -> dict[str, list[float]]:
    rng = np.random.default_rng(SEED + 1)
    n = len(y)
    d_au, d_acc = [], []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yy = y[idx]
        if len(set(yy.tolist())) < 2:
            continue
        d_au.append(float(roc_auc_score(yy, pc[idx]) - roc_auc_score(yy, pa[idx])))
        d_acc.append(float(accuracy_score(yy, pc[idx] >= thr) - accuracy_score(yy, pa[idx] >= thr)))

    def ci(v: list[float]) -> list[float]:
        if not v:
            return [float("nan"), float("nan")]
        return [round(float(np.percentile(v, 2.5)), 6), round(float(np.percentile(v, 97.5)), 6)]

    return {"auroc_gap_ci95": ci(d_au), "accuracy_gap_ci95": ci(d_acc)}


def evaluate_attack(
    name: str, clean_probs: dict[str, np.ndarray], atk_probs: dict[str, np.ndarray],
    test_y: np.ndarray, thresholds: dict[str, float], clean_metrics: dict[str, Any]
) -> dict[str, Any]:
    attacked_metrics = {
        det: {
            **metrics_at(test_y, atk_probs[det], thresholds[det]),
            **bootstrap_ci(test_y, atk_probs[det], thresholds[det]),
        }
        for det in atk_probs
    }
    gaps: dict[str, Any] = {}
    for det in clean_probs:
        thr = thresholds[det]
        cm, am = clean_metrics[det], attacked_metrics[det]
        pc, pa = clean_probs[det] >= thr, atk_probs[det] >= thr
        correct_c = pc == test_y
        gaps[det] = {
            "auroc_gap": round(float(cm["auroc"] - am["auroc"]), 6),
            "accuracy_gap": round(float(cm["accuracy"] - am["accuracy"]), 6),
            "fpr_clean": cm["fpr_human_to_ai"],
            "fpr_attacked": am["fpr_human_to_ai"],
            "fpr_attacked_minus_clean": round(float(am["fpr_human_to_ai"] - cm["fpr_human_to_ai"]), 6),
            "fnr_clean": cm["fnr_ai_to_human"],
            "fnr_attacked": am["fnr_ai_to_human"],
            "fnr_attacked_minus_clean": round(float(am["fnr_ai_to_human"] - cm["fnr_ai_to_human"]), 6),
            "tpr_clean": cm["tpr_ai"],
            "tpr_attacked": am["tpr_ai"],
            "attack_success_rate_conditional_on_clean_correct": round(
                float(((pa != test_y) & correct_c).sum() / max(1, int(correct_c.sum()))), 6
            ),
            "paired": paired_gap_ci(test_y, clean_probs[det], atk_probs[det], thr),
        }
    names = list(clean_probs)
    clean_rank = sorted(names, key=lambda n: (-clean_metrics[n]["auroc"], n))
    atk_rank = sorted(names, key=lambda n: (-attacked_metrics[n]["auroc"], n))
    rank_changes = [
        {"detector": n, "clean_rank": clean_rank.index(n) + 1, "attacked_rank": atk_rank.index(n) + 1}
        for n in names
        if clean_rank.index(n) != atk_rank.index(n)
    ]
    strongest = clean_rank[0]
    weakest = clean_rank[-1]
    summary = {
        "settings": name,
        "attacked_metrics": attacked_metrics,
        "gaps": gaps,
        "tradeoff": {
            "clean_rank_by_auroc": clean_rank,
            "attacked_rank_by_auroc": atk_rank,
            "rank_changes": rank_changes,
            "strongest_clean_detector": strongest,
            "strongest_clean_auroc_gap": gaps[strongest]["auroc_gap"],
            "strongest_clean_accuracy_gap": gaps[strongest]["accuracy_gap"],
            "weakest_clean_detector": weakest,
            "weakest_clean_auroc_gap": gaps[weakest]["auroc_gap"],
            "weakest_clean_accuracy_gap": gaps[weakest]["accuracy_gap"],
            "mean_auroc_gap": round(float(np.mean([gaps[n]["auroc_gap"] for n in names])), 6),
            "mean_accuracy_gap": round(float(np.mean([gaps[n]["accuracy_gap"] for n in names])), 6),
        },
    }
    return summary


def main() -> dict[str, Any]:
    t_all = time.perf_counter()
    torch.set_num_threads(min(4, os.cpu_count() or 1))

    # ---------- 1. provenance ----------
    if not DATA_PATH.exists():
        raise FileNotFoundError(DATA_PATH)
    data_sha = sha256_file(DATA_PATH)
    if data_sha != DATA_SHA256 or DATA_PATH.stat().st_size != DATA_BYTES:
        raise RuntimeError("HC3 provenance mismatch")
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
    paraphrase_robustness_probe = paraphrase_robustness["probes"]["shportko2026paraphrase"]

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

    # ---------- 2. load Qwen cache (200) and make strict AI-only variant ----------
    qwen_all = load_paraphrase_robustness_cache(test_texts)
    qwen_ai_only = list(test_texts)
    for i in ai_idx:
        qwen_ai_only[i] = qwen_all[i]
    human_unchanged = all(qwen_ai_only[i] == test_texts[i] for i in human_idx)

    # T5 only rewrites the 100 AI test texts
    t5_ai, t5_meta = t5_paraphrase(ai_texts)
    t5_ai_only = list(test_texts)
    for j, i in enumerate(ai_idx):
        t5_ai_only[i] = t5_ai[j]

    # ---------- 3. quality + NLI on the 100 AI texts ----------
    qwen_ai_quality = quality_stats(ai_texts, [qwen_all[i] for i in ai_idx], "qwen_ai_only")
    t5_quality = quality_stats(ai_texts, t5_ai, "t5_ai_only")
    print("loading NLI model", flush=True)
    nli_tok, nli_model = _load_nli()
    t_nli = time.perf_counter()
    qwen_nli = nli_semantic_stats(nli_tok, nli_model, ai_texts, [qwen_all[i] for i in ai_idx])
    t5_nli = nli_semantic_stats(nli_tok, nli_model, ai_texts, t5_ai)
    nli_sec = round(time.perf_counter() - t_nli, 3)
    del nli_model
    gc.collect()
    print("NLI done", nli_sec, flush=True)

    # ---------- 4. train detectors (must reproduce HC3 改写攻击鲁棒性试点 clean) ----------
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
            clean_diff = max(clean_diff, abs(float(clean_metrics[det][key]) - float(paraphrase_robustness_probe["clean_metrics"][det][key])))
    print(f"clean max abs diff vs HC3 改写攻击鲁棒性试点: {clean_diff:.8f}", flush=True)

    # ---------- 5. evaluate strict AI-only attacks ----------
    t_att = time.perf_counter()
    qwen_probs = predict_attacked(fitted, qwen_ai_only)
    t5_probs = predict_attacked(fitted, t5_ai_only)
    attack_eval_sec = round(time.perf_counter() - t_att, 3)
    qwen_eval = evaluate_attack("qwen_ai_only", clean_probs, qwen_probs, test_y, thresholds, clean_metrics)
    t5_eval = evaluate_attack("t5_ai_only", clean_probs, t5_probs, test_y, thresholds, clean_metrics)

    # protocol comparison with HC3 改写攻击鲁棒性试点 both-sides result
    protocol_comp: dict[str, Any] = {"paraphrase_robustness_both_sides_qwen": {}, "protocol_replication_qwen_ai_only": {}, "protocol_replication_t5_ai_only": {}}
    for det in clean_probs:
        protocol_comp["paraphrase_robustness_both_sides_qwen"][det] = {
            "auroc_gap": paraphrase_robustness_probe["gaps"][det]["auroc_gap"],
            "accuracy_gap": paraphrase_robustness_probe["gaps"][det]["accuracy_gap"],
            "fpr_clean": paraphrase_robustness_probe["clean_metrics"][det]["fpr_human_to_ai"],
            "fpr_attacked": paraphrase_robustness_probe["attacked_metrics"][det]["fpr_human_to_ai"],
            "fnr_attacked": paraphrase_robustness_probe["attacked_metrics"][det]["fnr_ai_to_human"],
        }
        protocol_comp["protocol_replication_qwen_ai_only"][det] = {
            "auroc_gap": qwen_eval["gaps"][det]["auroc_gap"],
            "accuracy_gap": qwen_eval["gaps"][det]["accuracy_gap"],
            "fpr_clean": qwen_eval["gaps"][det]["fpr_clean"],
            "fpr_attacked": qwen_eval["gaps"][det]["fpr_attacked"],
            "fnr_attacked": qwen_eval["gaps"][det]["fnr_attacked"],
        }
        protocol_comp["protocol_replication_t5_ai_only"][det] = {
            "auroc_gap": t5_eval["gaps"][det]["auroc_gap"],
            "accuracy_gap": t5_eval["gaps"][det]["accuracy_gap"],
            "fpr_clean": t5_eval["gaps"][det]["fpr_clean"],
            "fpr_attacked": t5_eval["gaps"][det]["fpr_attacked"],
            "fnr_attacked": t5_eval["gaps"][det]["fnr_attacked"],
        }
    protocol_correction = {
        "paraphrase_robustness_actual_protocol": "HC3 改写攻击鲁棒性试点 called paraphrase_texts(llm, test_texts) on all 200 test texts (100 human + 100 AI), not only AI texts; its FPR change is a both-sides paraphrase shift, not pure AI evasion.",
        "protocol_replication_strict_protocol": "改写协议复核 keeps 100 human test texts unchanged and paraphrases only 100 AI test texts using the frozen HC3 改写攻击鲁棒性试点 Qwen cache; FPR should therefore stay exactly equal to clean.",
        "human_unchanged": bool(human_unchanged),
        "human_unchanged_count": int(sum(qwen_ai_only[i] == test_texts[i] for i in human_idx)),
        "n_ai_changed": int(sum(qwen_ai_only[i] != test_texts[i] for i in ai_idx)),
        "paraphrase_robustness_json_sha256": paraphrase_robustness_sha,
    }

    # ---------- 6. assertions ----------
    assertions: list[dict[str, Any]] = []

    def add(name: str, passed: bool, detail: Any) -> None:
        assertions.append({"name": name, "passed": bool(passed), "detail": detail})

    add(
        "provenance_and_strict_ai_only_protocol",
        human_unchanged and len(ai_idx) == 100 and data_sha == DATA_SHA256 and t5_sha == T5_SHA256 and nli_sha == NLI_SHA256,
        {
            "data_sha256": data_sha, "t5_model_sha256": t5_sha["model.safetensors"],
            "nli_model_sha256": nli_sha["model.safetensors"], "human_unchanged_count": protocol_correction["human_unchanged_count"],
            "n_ai_test": len(ai_idx), "paraphrase_robustness_cache_entries": len(qwen_all),
        },
    )
    add(
        "clean_metrics_reproduce_paraphrase_robustness",
        clean_diff <= 1e-6,
        {"max_abs_diff_vs_paraphrase_robustness": round(clean_diff, 8), "thresholds": thresholds},
    )
    fpr_unchanged = all(abs(qwen_eval["gaps"][d]["fpr_attacked"] - qwen_eval["gaps"][d]["fpr_clean"]) < 1e-12 for d in clean_probs)
    add(
        "strict_qwen_attack_records_metrics_with_unchanged_fpr",
        fpr_unchanged and qwen_eval["tradeoff"]["mean_auroc_gap"] > 0 and qwen_eval["tradeoff"]["mean_accuracy_gap"] > 0,
        {
            "fpr_unchanged_all": fpr_unchanged,
            "mean_auroc_gap": qwen_eval["tradeoff"]["mean_auroc_gap"],
            "mean_accuracy_gap": qwen_eval["tradeoff"]["mean_accuracy_gap"],
            "rank_changes": qwen_eval["tradeoff"]["rank_changes"],
        },
    )
    add(
        "t5_is_lexically_milder_quality_and_detector_gap_recorded",
        t5_quality["word_jaccard_mean"] > qwen_ai_quality["word_jaccard_mean"]
        and t5_quality["char_3gram_jaccard_mean"] > qwen_ai_quality["char_3gram_jaccard_mean"]
        and t5_quality["empty_count"] == 0,
        {"qwen_word_jaccard": qwen_ai_quality["word_jaccard_mean"],
         "t5_word_jaccard": t5_quality["word_jaccard_mean"],
         "qwen_mean_auroc_gap": qwen_eval["tradeoff"]["mean_auroc_gap"],
         "t5_mean_auroc_gap": t5_eval["tradeoff"]["mean_auroc_gap"]},
    )
    add(
        "nli_semantic_preservation_both_rewriters",
        qwen_nli["n"] == 100 and t5_nli["n"] == 100
        and 0.0 <= qwen_nli["min_bidirectional_entailment_mean"] <= 1.0
        and 0.0 <= t5_nli["min_bidirectional_entailment_mean"] <= 1.0,
        {"qwen_nli": qwen_nli, "t5_nli": t5_nli, "nli_sec": nli_sec},
    )
    add(
        "rank_gap_and_protocol_comparison_recorded",
        len(qwen_eval["tradeoff"]["clean_rank_by_auroc"]) == 4
        and len(t5_eval["tradeoff"]["clean_rank_by_auroc"]) == 4
        and len(protocol_comp["paraphrase_robustness_both_sides_qwen"]) == 4,
        {"qwen_tradeoff": qwen_eval["tradeoff"], "t5_tradeoff": t5_eval["tradeoff"]},
    )
    add(
        "bootstrap_and_paired_cis_recorded",
        all("auroc_ci95" in qwen_eval["attacked_metrics"][d] and "auroc_gap_ci95" in qwen_eval["gaps"][d]["paired"] for d in clean_probs),
        {"protocol_replication_qwen_paired": {d: qwen_eval["gaps"][d]["paired"] for d in clean_probs}},
    )
    add(
        "boundary_and_protocol_correction_recorded",
        protocol_correction["human_unchanged"] and "both-sides" in protocol_correction["paraphrase_robustness_actual_protocol"],
        {"protocol_correction": protocol_correction},
    )

    # ---------- 7. output ----------
    boundary = (
        "改写协议复核 是 9.2 shportko2026paraphrase 的 CPU 协议纠正与扩展：HC3 改写攻击鲁棒性试点 冻结 JSON 的代码实际改写了 "
        "200 条测试文本（100 人工 + 100 AI），因此其 FPR 变化是双向改写分布偏移，不是只改写 AI 的逃逸攻击。"
        "改写协议复核 复用 HC3 改写攻击鲁棒性试点 缓存，保持 100 条人工文本原样、只改写 100 条 AI 文本，并加入 Vamsi/T5_Paraphrase_Paws"
        "（MIT）词面更保守的第二改写器（Jaccard 更高，但检测器 gap 不一定更小）与 cross-encoder/nli-deberta-v3-xsmall（Apache-2.0）双向 NLI 语义保持检查。"
        "仍是两个小改写器、200 条测试、NLI 非人评、同题共享上下文，不是论文 RoBERTa/Binoculars/8 judge 全量复现，"
        "不能声称 SOTA 检测器或生产鲁棒性；HC3 改写攻击鲁棒性试点 JSON 原样保留作为历史协议记录。"
    )
    result: dict[str, Any] = {
        "lab": "paraphrase_protocol_replication",
        "seed": RANDOM_SEED,
        "paraphrase_robustness_seed": SEED,
        "n_anchors": 0,
        "chapters": ["9.2"],
        "probes": {
            "shportko2026paraphrase": {
                "anchor_id": "shportko2026paraphrase",
                "chapter": "9.2",
                "kind": "cpu_mechanism_probe_extension",
                "protocol_correction": protocol_correction,
                "provenance": {
                    "data": data_meta,
                    "paraphrase_robustness_cache": str(CACHE_PATH),
                    "paraphrase_robustness_json_sha256": paraphrase_robustness_sha,
                    "t5": {"model": T5_REPO, "revision": T5_REVISION, "license": T5_LICENSE,
                           "sha256": t5_sha, "bytes": T5_MODEL_BYTES, "meta": t5_meta},
                    "nli": {"model": NLI_REPO, "revision": NLI_REVISION, "license": NLI_LICENSE,
                            "sha256": nli_sha, "bytes": NLI_MODEL_BYTES},
                    "detector_training": det_meta["models"],
                },
                "quality_ai_only": {"qwen": qwen_ai_quality, "t5": t5_quality},
                "nli_semantic_preservation": {"qwen": qwen_nli, "t5": t5_nli},
                "clean_metrics": clean_metrics,
                "strict_qwen_ai_only": qwen_eval,
                "t5_ai_only": t5_eval,
                "protocol_comparison": protocol_comp,
                "timings_sec": {"train_clean": train_sec, "attack_eval": attack_eval_sec,
                                "nli": nli_sec, "t5_generation": t5_meta["generation_sec"],
                                "total": round(time.perf_counter() - t_all, 3)},
                "assertions": assertions,
                "boundary": boundary,
                "runtime_sec": round(time.perf_counter() - t_all, 3),
            }
        },
        "assertions_total": len(assertions),
        "assertions_passed": sum(int(a["passed"]) for a in assertions),
        "part_runtime_sec": {"train_clean": train_sec, "attack_eval": attack_eval_sec,
                             "nli": nli_sec, "t5_generation": t5_meta["generation_sec"]},
        "runtime_sec": round(time.perf_counter() - t_all, 3),
        "boundary_note": boundary,
    }
    write_json(OUT_PATH, result)
    print(
        f"protocol_replication assertions={result['assertions_passed']}/{result['assertions_total']} runtime={result['runtime_sec']}s",
        flush=True,
    )
    for a in assertions:
        print(("PASS " if a["passed"] else "FAIL ") + a["name"], flush=True)
    return result


if __name__ == "__main__":
    main()
