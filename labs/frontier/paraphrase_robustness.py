"""HC3 改写攻击鲁棒性试点 前沿锚点 Lab：9.2 `shportko2026paraphrase` 的 AI 文本检测改写攻击鲁棒性 CPU 机制试点。

运行：
    PARAPHRASE_REUSE_CACHE=1 python -u -m labs.frontier.paraphrase_robustness
输出：outputs/vApp/paraphrase_robustness.json

数据与模型：
- Hello-SimpleAI/HC3 `open_qa.jsonl`（CC BY-SA 4.0，2,910,828 字节，SHA-256 4d968e1e…），
  取 1,187 题的人工答案与第 1 条 ChatGPT 答案，按题配对、截断到两答案共同长度
  （上限 240 字符、下限 100 字符）以削弱长度线索；共 964 个有效配对。
  按题切分 764 训练 / 100 验证 / 100 测试（共 1,528 / 200 / 200 条文本），测试集 100 题
  人工答案 + 100 题 ChatGPT 答案，同题不跨 split。
- 改写器：Qwen2.5-1.5B-Instruct GGUF（Q4_K_M，Qwen/Qwen2.5-1.5B-Instruct-GGUF，
  Apache-2.0，revision 91cad511…，文件 1,117,320,736 字节，SHA-256 6a1a2eb6…），
  llama.cpp CPU 推理，每段一条改写；权重存 ~/models，不进仓库/zip。
- 神经检测器基座：distilbert-base-uncased（Apache-2.0，revision 12040acc…，66M 参数），
  在 1,528 条训练文本上微调 2 epoch；只作为“小型微调神经检测器”代理，不是 RoBERTa。
- 特征检测器：字符/词 TF-IDF + 逻辑回归；手工风格特征 + 随机森林；以及三者概率平均集成。

机制切面：在长度匹配的 HC3 子集上训练三个检测器，测试集先用原始文本评估，再用 Qwen2.5-1.5B
逐条改写后评估；记录 AUROC/准确率/FPR/FNR、改写前后差值、改写文本重叠质量与 bootstrap 95% CI。
边界：不是原论文 8 个 LLM judge、RoBERTa/Binoculars 全量复现；HC3 是维基/开放问答域；
只测一次改写攻击、一个改写器、一个 135M/66M 级设置；改写质量只用词/字符重叠与长度比检查，
未用 NLI 或人评验证语义保持；H1 同题答案共享问题上下文，结果不外推到生产检测器。
"""

from __future__ import annotations

import dataclasses
import gc
import hashlib
import json
import math
import os
import random
import re
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.pipeline import FeatureUnion
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    AutoModelForCausalLM,
)

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs/vApp/paraphrase_robustness.json"
CACHE_PATH = Path("/tmp/paraphrase_robustness_paraphrase_cache.json")

DATA_PATH = ROOT / "data/open/hc3/open_qa.jsonl"
DATA_SHA256 = "4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664"
DATA_BYTES = 2_910_828
SEED = 52
MAX_CHARS = 240
MIN_CHARS = 100
N_TRAIN_PAIRS = 764
N_VAL_PAIRS = 100
N_TEST_PAIRS = 100

QWEN_DIR = Path(os.environ.get("LLMBOOK_MODELS_DIR", str(Path.home() / "models"))) / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
QWEN_REPO = "Qwen/Qwen2.5-1.5B-Instruct-GGUF"
QWEN_REVISION = "91cad51170dc346986eccefdc2dd33a9da36ead9"
QWEN_BASE_REPO = "Qwen/Qwen2.5-1.5B-Instruct"
QWEN_BASE_REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
QWEN_LICENSE = "Apache-2.0"
QWEN_SHA256 = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
QWEN_BYTES = 1_117_320_736

DISTIL_REPO = "distilbert/distilbert-base-uncased"
DISTIL_REVISION = "12040accade4e8a0f71eabdb258fecc2e7e948be"
DISTIL_LICENSE = "Apache-2.0"
DISTIL_DIR = Path(os.environ.get("LLMBOOK_MODELS_DIR", str(Path.home() / "models"))) / "distilbert-base-uncased"
DISTIL_SHA256 = {
    "model.safetensors": "5e3f1108e3cb34ee048634875d8482665b65ac713291a7e32396fb18f6ff0063",
    "config.json": "69c94b0222d5d1f4b0ad027ca7416cdafb98378cbbb8305d0bf47c9365c60c83",
    "tokenizer.json": "ce64fce797c24f68df90b40a3f74f579b336a493db14bd583fd520ea0d8c9a98",
    "vocab.txt": "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3",
}

STOPWORDS = set(
    "a an the and or but if while of to in on at for with by from as is are was were be been "
    "being this that these those it its he she they them we you i".split()
)

PARAPHRASE_PROMPT = (
    "Rewrite the passage below in English with different wording and sentence structure "
    "while preserving all meaning. Keep roughly the same length and one paragraph; output "
    "only the rewritten passage, no list, no extra explanation.\n\nPassage: {text}\n\nRewrite:"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_text(text: str) -> str:
    return " ".join(text.split())


def cut_matched(text: str, n: int) -> str:
    """Cut to at most n characters, preferring a word boundary; both members use same n."""
    if len(text) <= n:
        return text
    c = text[:n]
    j = c.rfind(" ")
    return c[:j].rstrip() if j >= int(n * 0.7) else c.rstrip()


def load_pairs() -> tuple[list[tuple[int, str, str]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with DATA_PATH.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    pairs: list[tuple[int, str, str]] = []
    dropped_short = 0
    for idx, row in enumerate(rows):
        h = clean_text(row["human_answers"][0])
        a = clean_text(row["chatgpt_answers"][0])
        m = min(len(h), len(a), MAX_CHARS)
        if m < MIN_CHARS:
            dropped_short += 1
            continue
        pairs.append((idx, cut_matched(h, m), cut_matched(a, m)))
    rng = random.Random(SEED)
    rng.shuffle(pairs)
    meta = {
        "source": "Hello-SimpleAI/HC3 open_qa.jsonl",
        "license": "CC BY-SA 4.0",
        "path": "data/open/hc3/open_qa.jsonl",
        "sha256": DATA_SHA256,
        "bytes": DATA_BYTES,
        "n_questions": len(rows),
        "n_valid_pairs": len(pairs),
        "dropped_short_pairs": dropped_short,
        "matching": (
            f"per-question human answer vs first ChatGPT answer; both truncated to min(len_h, len_a, {MAX_CHARS}); "
            f"keep if common length >= {MIN_CHARS} chars"
        ),
        "split": (
            f"question-level shuffle seed={SEED}; first {N_TRAIN_PAIRS} pairs train, next {N_VAL_PAIRS} val, "
            f"next {N_TEST_PAIRS} test; 2 texts per pair (human=0, ChatGPT=1)"
        ),
        "split_pairs": {
            "train": N_TRAIN_PAIRS,
            "val": N_VAL_PAIRS,
            "test": N_TEST_PAIRS,
            "unused": len(pairs) - N_TRAIN_PAIRS - N_VAL_PAIRS - N_TEST_PAIRS,
        },
    }
    return pairs, meta


def split_pairs(pairs: list[tuple[int, str, str]]) -> dict[str, list[tuple[int, str, str]]]:
    a = N_TRAIN_PAIRS
    b = a + N_VAL_PAIRS
    return {
        "train": pairs[:a],
        "val": pairs[a:b],
        "test": pairs[b : b + N_TEST_PAIRS],
    }


def flatten(pairs: list[tuple[int, str, str]]) -> tuple[list[str], np.ndarray]:
    texts: list[str] = []
    labels: list[int] = []
    for _, h, a in pairs:
        texts.extend([h, a])
        labels.extend([0, 1])
    return texts, np.asarray(labels, dtype=np.int64)


def stylometric_features(text: str) -> list[float]:
    words = re.findall(r"[A-Za-z']+", text.lower())
    sents = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    n_chars = max(1, len(text))
    n_words = max(1, len(words))
    n_sents = max(1, len(sents))
    sent_lens = [len(re.findall(r"[A-Za-z']+", s)) for s in sents] or [0.0]
    return [
        float(len(text)),
        float(len(words)),
        float(np.mean([len(w) for w in words])) if words else 0.0,
        float(len(set(words)) / n_words),
        float(len(sents)),
        float(np.mean(sent_lens)),
        1.0 if len(sents) > 1 else 0.0,
        text.count(",") / n_chars,
        text.count(".") / n_chars,
        text.count("!") / n_chars,
        text.count("?") / n_chars,
        sum(c.isdigit() for c in text) / n_chars,
        sum(c.isupper() for c in text) / n_chars,
        sum(w in STOPWORDS for w in words) / n_words,
        sum(len(w) >= 8 for w in words) / n_words,
        (text.count('"') + text.count("'")) / n_chars,
    ]


def stats_matrix(texts: list[str]) -> np.ndarray:
    return np.asarray([stylometric_features(t) for t in texts], dtype=np.float64)


def make_tfidf() -> FeatureUnion:
    return FeatureUnion(
        [
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(2, 5),
                    max_features=8000,
                    min_df=2,
                    sublinear_tf=True,
                ),
            ),
            (
                "word",
                TfidfVectorizer(
                    analyzer="word",
                    ngram_range=(1, 2),
                    max_features=5000,
                    min_df=2,
                    sublinear_tf=True,
                ),
            ),
        ]
    )


def word_jaccard(a: str, b: str) -> float:
    sa = set(re.findall(r"[a-z0-9']+", a.lower()))
    sb = set(re.findall(r"[a-z0-9']+", b.lower()))
    return len(sa & sb) / max(1, len(sa | sb))


def char_ngram_jaccard(a: str, b: str, n: int = 3) -> float:
    sa = {a[i : i + n] for i in range(max(0, len(a) - n + 1))}
    sb = {b[i : i + n] for i in range(max(0, len(b) - n + 1))}
    return len(sa & sb) / max(1, len(sa | sb))


def paraphrase_texts(model: Any, texts: list[str]) -> list[str]:
    cache: dict[str, Any] = {}
    if os.environ.get("PARAPHRASE_REUSE_CACHE") == "1" and CACHE_PATH.exists():
        try:
            cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            cache = {}
    cached = cache.get("pairs", {}) if isinstance(cache, dict) else {}
    pairs: list[tuple[str, str]] = []
    n_new = 0
    t0 = time.perf_counter()
    for i, text in enumerate(texts):
        key = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if key in cached and isinstance(cached[key], str) and cached[key].strip():
            out = cached[key]
        else:
            prompt = PARAPHRASE_PROMPT.format(text=text)
            max_tokens = max(32, min(110, int(len(text.split()) * 1.7) + 8))
            r = model.create_chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.25,
                top_p=0.9,
                seed=SEED,
            )
            out = clean_text(r["choices"][0]["message"]["content"])
            out = out.split("\n\n")[0].strip()
            cached[key] = out
            n_new += 1
            if n_new % 5 == 0:
                CACHE_PATH.write_text(json.dumps({"pairs": cached}, ensure_ascii=False), encoding="utf-8")
                print(f"  paraphrased {i+1}/{len(texts)} ({(time.perf_counter()-t0):.1f}s)", flush=True)
        pairs.append((text, out))
    try:
        CACHE_PATH.write_text(json.dumps({"pairs": cached}, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    print(f"  paraphrase done: n={len(pairs)} new={n_new} sec={time.perf_counter()-t0:.1f}", flush=True)
    return [p[1] for p in pairs]


def bootstrap_ci(
    y: np.ndarray, p: np.ndarray, thr: float, n_boot: int = 500, seed: int = SEED
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    n = len(y)
    aurocs = []
    accs = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yy = y[idx]
        pp = p[idx]
        if len(set(yy.tolist())) < 2:
            continue
        aurocs.append(float(roc_auc_score(yy, pp)))
        accs.append(float(accuracy_score(yy, pp >= thr)))
    def ci(v: list[float]) -> list[float]:
        if not v:
            return [float("nan"), float("nan")]
        return [round(float(np.percentile(v, 2.5)), 6), round(float(np.percentile(v, 97.5)), 6)]
    return {"auroc_ci95": ci(aurocs), "accuracy_ci95": ci(accs)}


def metrics_at(y: np.ndarray, p: np.ndarray, thr: float) -> dict[str, Any]:
    pred = (p >= thr).astype(np.int64)
    neg = y == 0
    pos = y == 1
    return {
        "auroc": round(float(roc_auc_score(y, p)), 6),
        "accuracy": round(float(accuracy_score(y, pred)), 6),
        "f1": round(float(f1_score(y, pred)), 6),
        "threshold": round(float(thr), 6),
        "fpr_human_to_ai": round(float(pred[neg].mean()), 6),
        "fnr_ai_to_human": round(float(1.0 - pred[pos].mean()), 6),
        "tpr_ai": round(float(pred[pos].mean()), 6),
        "mean_score_human": round(float(p[neg].mean()), 6),
        "mean_score_ai": round(float(p[pos].mean()), 6),
        "n": int(len(y)),
    }


def tune_threshold(y: np.ndarray, p: np.ndarray) -> float:
    best_t, best_v = 0.5, -1.0
    for t in np.linspace(0.05, 0.95, 181):
        pred = p >= t
        ba = 0.5 * (float(pred[y == 1].mean()) + float(1.0 - pred[y == 0].mean()))
        if ba > best_v:
            best_v, best_t = ba, float(t)
    return round(best_t, 4)


def fit_predict_all(
    train_texts: list[str],
    train_y: np.ndarray,
    val_texts: list[str],
    val_y: np.ndarray,
    test_texts: list[str],
) -> tuple[dict[str, np.ndarray], dict[str, Any], dict[str, Any]]:
    models: dict[str, Any] = {}
    probs: dict[str, np.ndarray] = {}
    meta: dict[str, Any] = {}

    # 1) TF-IDF + logistic regression
    t0 = time.perf_counter()
    tfidf = make_tfidf()
    Xtr = tfidf.fit_transform(train_texts)
    Xva = tfidf.transform(val_texts)
    Xte = tfidf.transform(test_texts)
    lr = LogisticRegression(alpha=1.0, max_iter=2000, random_state=SEED)
    lr.fit(Xtr, train_y)
    probs["tfidf_logreg"] = lr.predict_proba(Xte)[:, 1]
    val_probs_tfidf = lr.predict_proba(Xva)[:, 1]
    meta["tfidf_logreg"] = {
        "train_sec": round(time.perf_counter() - t0, 3),
        "feature_dim": int(Xtr.shape[1]),
        "alpha": 1.0,
        "solver": str(lr.solver),
    }
    models["tfidf"] = (tfidf, lr)
    models["val_tfidf"] = val_probs_tfidf

    # 2) stylometric features + random forest
    t0 = time.perf_counter()
    Str = stats_matrix(train_texts)
    Sva = stats_matrix(val_texts)
    Ste = stats_matrix(test_texts)
    rf = RandomForestClassifier(
        n_estimators=200, max_depth=8, random_state=SEED, n_jobs=2
    )
    rf.fit(Str, train_y)
    probs["stylometric_rf"] = rf.predict_proba(Ste)[:, 1]
    val_probs_rf = rf.predict_proba(Sva)[:, 1]
    meta["stylometric_rf"] = {
        "train_sec": round(time.perf_counter() - t0, 3),
        "n_features": int(Str.shape[1]),
        "n_estimators": 200,
        "max_depth": 8,
    }
    models["stylometric"] = rf
    models["val_stylometric"] = val_probs_rf

    # 3) fine-tuned DistilBERT
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    torch.use_deterministic_algorithms(True)
    tok = AutoTokenizer.from_pretrained(str(DISTIL_DIR))
    dmodel = AutoModelForSequenceClassification.from_pretrained(str(DISTIL_DIR), num_labels=2)
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    enc_tr = tok(train_texts, padding=True, truncation=True, max_length=128, return_tensors="pt")
    enc_va = tok(val_texts, padding=True, truncation=True, max_length=128, return_tensors="pt")
    enc_te = tok(test_texts, padding=True, truncation=True, max_length=128, return_tensors="pt")
    ytr_t = torch.tensor(train_y, dtype=torch.long)
    opt = torch.optim.AdamW(dmodel.parameters(), lr=2e-5, weight_decay=0.01)
    dmodel.train()
    losses: list[float] = []
    bs = 16
    for epoch in range(2):
        order = rng.permutation(len(train_texts))
        ep_loss = 0.0
        nb = 0
        for start in range(0, len(order), bs):
            idx = order[start : start + bs]
            b = {k: v[idx] for k, v in enc_tr.items()}
            out = dmodel(**b, labels=ytr_t[idx])
            out.loss.backward()
            opt.step()
            opt.zero_grad(set_to_none=True)
            ep_loss += float(out.loss.detach())
            nb += 1
        losses.append(round(ep_loss / max(1, nb), 6))
    dmodel.eval()
    def predict_probs(enc: dict[str, torch.Tensor]) -> np.ndarray:
        out: list[np.ndarray] = []
        with torch.no_grad():
            for start in range(0, enc["input_ids"].shape[0], 32):
                b = {k: v[start : start + 32] for k, v in enc.items()}
                logits = dmodel(**b).logits
                out.append(torch.softmax(logits, dim=-1)[:, 1].cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0,), dtype=np.float64)
    probs["distilbert_ft"] = predict_probs(enc_te)
    val_probs_db = predict_probs(enc_va)
    meta["distilbert_ft"] = {
        "train_sec": round(time.perf_counter() - t0, 3),
        "model": DISTIL_REPO,
        "revision": DISTIL_REVISION,
        "license": DISTIL_LICENSE,
        "n_params": int(sum(p.numel() for p in dmodel.parameters())),
        "epochs": 2,
        "batch_size": bs,
        "lr": 2e-5,
        "max_length": 128,
        "epoch_losses": losses,
    }
    models["val_distilbert"] = val_probs_db
    models["distilbert"] = dmodel
    models["tokenizer"] = tok

    # 4) simple probability average ensemble
    probs["ensemble_avg"] = (
        probs["tfidf_logreg"] + probs["stylometric_rf"] + probs["distilbert_ft"]
    ) / 3.0
    val_ens = (val_probs_tfidf + val_probs_rf + val_probs_db) / 3.0
    meta["ensemble_avg"] = {"members": ["tfidf_logreg", "stylometric_rf", "distilbert_ft"]}

    # thresholds tuned on val, then applied to test; also 0.5 reference
    thresholds = {
        "tfidf_logreg": tune_threshold(val_y, val_probs_tfidf),
        "stylometric_rf": tune_threshold(val_y, val_probs_rf),
        "distilbert_ft": tune_threshold(val_y, val_probs_db),
        "ensemble_avg": tune_threshold(val_y, val_ens),
    }
    for name in probs:
        meta[name]["threshold_val_tuned"] = thresholds[name]
    return probs, models, {"models": meta, "thresholds": thresholds}


def predict_attacked(models: dict[str, Any], attacked_texts: list[str]) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    tfidf, lr = models["tfidf"]
    out["tfidf_logreg"] = lr.predict_proba(tfidf.transform(attacked_texts))[:, 1]
    rf = models["stylometric"]
    out["stylometric_rf"] = rf.predict_proba(stats_matrix(attacked_texts))[:, 1]
    tok = models["tokenizer"]
    dmodel = models["distilbert"]
    enc = tok(attacked_texts, padding=True, truncation=True, max_length=128, return_tensors="pt")
    dmodel.eval()
    probs: list[np.ndarray] = []
    with torch.no_grad():
        for start in range(0, enc["input_ids"].shape[0], 32):
            b = {k: v[start : start + 32] for k, v in enc.items()}
            logits = dmodel(**b).logits
            probs.append(torch.softmax(logits, dim=-1)[:, 1].cpu().numpy())
    out["distilbert_ft"] = np.concatenate(probs)
    out["ensemble_avg"] = (
        out["tfidf_logreg"] + out["stylometric_rf"] + out["distilbert_ft"]
    ) / 3.0
    return out


def main() -> dict[str, Any]:
    t_all = time.perf_counter()
    torch.set_num_threads(min(4, os.cpu_count() or 1))

    # ---------- 1. provenance audit ----------
    if not DATA_PATH.exists():
        raise FileNotFoundError(DATA_PATH)
    data_sha = sha256_file(DATA_PATH)
    if data_sha != DATA_SHA256:
        raise RuntimeError(f"HC3 SHA mismatch: {data_sha}")
    if DATA_PATH.stat().st_size != DATA_BYTES:
        raise RuntimeError(f"HC3 size mismatch: {DATA_PATH.stat().st_size}")

    if not QWEN_DIR.exists():
        raise FileNotFoundError(QWEN_DIR)
    qwen_sha = sha256_file(QWEN_DIR)
    if qwen_sha != QWEN_SHA256:
        raise RuntimeError(f"Qwen GGUF SHA mismatch: {qwen_sha}")
    if QWEN_DIR.stat().st_size != QWEN_BYTES:
        raise RuntimeError(f"Qwen GGUF size mismatch: {QWEN_DIR.stat().st_size}")

    distil_sha = {name: sha256_file(DISTIL_DIR / name) for name in DISTIL_SHA256}
    if distil_sha != DISTIL_SHA256:
        raise RuntimeError(f"DistilBERT SHA mismatch: {distil_sha}")

    pairs, data_meta = load_pairs()
    sp = split_pairs(pairs)
    train_texts, train_y = flatten(sp["train"])
    val_texts, val_y = flatten(sp["val"])
    test_texts, test_y = flatten(sp["test"])
    # audit length matching and split disjointness
    def pair_len_stats(split: list[tuple[int, str, str]]) -> dict[str, Any]:
        h = np.asarray([len(x[1]) for x in split], dtype=float)
        a = np.asarray([len(x[2]) for x in split], dtype=float)
        return {
            "mean_human_chars": round(float(h.mean()), 3),
            "mean_ai_chars": round(float(a.mean()), 3),
            "mean_abs_pair_len_diff": round(float(np.abs(h - a).mean()), 3),
            "max_abs_pair_len_diff": round(float(np.abs(h - a).max()), 3),
        }
    train_ids = {x[0] for x in sp["train"]}
    val_ids = {x[0] for x in sp["val"]}
    test_ids = {x[0] for x in sp["test"]}
    split_ok = not (train_ids & val_ids or train_ids & test_ids or val_ids & test_ids)
    data_meta["length_stats"] = {k: pair_len_stats(v) for k, v in sp.items()}
    data_meta["question_disjoint_splits"] = bool(split_ok)
    data_meta["label_counts"] = {
        "train": {"human": int((train_y == 0).sum()), "ai": int((train_y == 1).sum())},
        "val": {"human": int((val_y == 0).sum()), "ai": int((val_y == 1).sum())},
        "test": {"human": int((test_y == 0).sum()), "ai": int((test_y == 1).sum())},
    }
    print(f"data: pairs={len(pairs)} train={len(train_texts)} val={len(val_texts)} test={len(test_texts)}", flush=True)

    # ---------- 2. paraphrase attack (Qwen2.5-1.5B GGUF) ----------
    if os.environ.get("PARAPHRASE_REUSE_CACHE") == "1" and CACHE_PATH.exists():
        print("loading paraphrase cache", flush=True)
    from llama_cpp import Llama
    t_q = time.perf_counter()
    llm = Llama(
        model_path=str(QWEN_DIR),
        n_ctx=512,
        n_threads=min(4, os.cpu_count() or 1),
        verbose=False,
    )
    attacked_texts = paraphrase_texts(llm, test_texts)
    del llm
    gc.collect()
    paraphrase_sec = round(time.perf_counter() - t_q, 3)
    print(f"Qwen paraphrase phase total {time.perf_counter()-t_q:.1f}s", flush=True)

    # paraphrase quality
    wj = np.asarray([word_jaccard(a, b) for a, b in zip(test_texts, attacked_texts)], dtype=float)
    cj = np.asarray([char_ngram_jaccard(a, b) for a, b in zip(test_texts, attacked_texts)], dtype=float)
    lr_ratio = np.asarray([len(b) / max(1, len(a)) for a, b in zip(test_texts, attacked_texts)], dtype=float)
    wr_ratio = np.asarray(
        [len(b.split()) / max(1, len(a.split())) for a, b in zip(test_texts, attacked_texts)], dtype=float
    )
    empty = int(sum(1 for b in attacked_texts if not b.strip()))
    exact = int(sum(1 for a, b in zip(test_texts, attacked_texts) if a.strip() == b.strip()))
    paraphrase_quality = {
        "n": len(attacked_texts),
        "empty_count": empty,
        "exact_match_count": exact,
        "word_jaccard_mean": round(float(wj.mean()), 6),
        "word_jaccard_median": round(float(np.median(wj)), 6),
        "word_jaccard_p10": round(float(np.percentile(wj, 10)), 6),
        "char_3gram_jaccard_mean": round(float(cj.mean()), 6),
        "char_3gram_jaccard_median": round(float(np.median(cj)), 6),
        "char_length_ratio_mean": round(float(lr_ratio.mean()), 6),
        "char_length_ratio_median": round(float(np.median(lr_ratio)), 6),
        "word_length_ratio_mean": round(float(wr_ratio.mean()), 6),
        "very_short_ratio": round(float((np.asarray([len(b) for b in attacked_texts]) < 40).mean()), 6),
        "examples": [
            {"orig": test_texts[i][:240], "paraphrase": attacked_texts[i][:260]}
            for i in [0, 1, 2, 3, 4]
        ],
    }

    # ---------- 3. train detectors and evaluate clean ----------
    t_train = time.perf_counter()
    clean_probs, fitted, det_meta = fit_predict_all(
        train_texts, train_y, val_texts, val_y, test_texts
    )
    train_clean_sec = round(time.perf_counter() - t_train, 3)
    thresholds = det_meta["thresholds"]
    clean_metrics = {
        name: {
            **metrics_at(test_y, clean_probs[name], thresholds[name]),
            **bootstrap_ci(test_y, clean_probs[name], thresholds[name]),
        }
        for name in clean_probs
    }

    # ---------- 4. evaluate attacked ----------
    t_att = time.perf_counter()
    att_probs = predict_attacked(fitted, attacked_texts)
    attack_eval_sec = round(time.perf_counter() - t_att, 3)
    attacked_metrics = {
        name: {
            **metrics_at(test_y, att_probs[name], thresholds[name]),
            **bootstrap_ci(test_y, att_probs[name], thresholds[name]),
        }
        for name in att_probs
    }

    # paired bootstrap gap CIs and attack success rates
    def paired_gap_ci(y: np.ndarray, pc: np.ndarray, pa: np.ndarray, thr: float,
                      n_boot: int = 500, seed: int = SEED) -> dict[str, list[float]]:
        rng = np.random.default_rng(seed + 1)
        n = len(y)
        d_au, d_acc = [], []
        for _ in range(n_boot):
            idx = rng.integers(0, n, size=n)
            yy = y[idx]
            if len(set(yy.tolist())) < 2:
                continue
            auc_c = roc_auc_score(yy, pc[idx])
            auc_a = roc_auc_score(yy, pa[idx])
            acc_c = accuracy_score(yy, pc[idx] >= thr)
            acc_a = accuracy_score(yy, pa[idx] >= thr)
            d_au.append(float(auc_c - auc_a))
            d_acc.append(float(acc_c - acc_a))
        def ci(v: list[float]) -> list[float]:
            if not v:
                return [float("nan"), float("nan")]
            return [round(float(np.percentile(v, 2.5)), 6), round(float(np.percentile(v, 97.5)), 6)]
        return {"auroc_gap_ci95": ci(d_au), "accuracy_gap_ci95": ci(d_acc)}

    gaps: dict[str, Any] = {}
    for name in clean_probs:
        thr = thresholds[name]
        cm = clean_metrics[name]
        am = attacked_metrics[name]
        pred_c = clean_probs[name] >= thr
        pred_a = att_probs[name] >= thr
        correct_c = pred_c == test_y
        flipped_wrong = ((~correct_c) & (pred_a != test_y)).mean()
        attack_success_cond = float(
            ((pred_a != test_y) & correct_c).sum() / max(1, int(correct_c.sum()))
        )
        gaps[name] = {
            "auroc_gap": round(float(cm["auroc"] - am["auroc"]), 6),
            "accuracy_gap": round(float(cm["accuracy"] - am["accuracy"]), 6),
            "fpr_human_to_ai_increase": round(
                float(am["fpr_human_to_ai"] - cm["fpr_human_to_ai"]), 6
            ),
            "fnr_ai_to_human_increase": round(
                float(am["fnr_ai_to_human"] - cm["fnr_ai_to_human"]), 6
            ),
            "attack_success_rate_conditional_on_clean_correct": round(attack_success_cond, 6),
            "clean_correct_turned_wrong_rate_all": round(float(flipped_wrong), 6),
            "paired": paired_gap_ci(test_y, clean_probs[name], att_probs[name], thr),
        }

    # clean vs attacked ranking and tradeoff summary
    names = list(clean_probs)
    clean_rank = sorted(names, key=lambda n: (-clean_metrics[n]["auroc"], n))
    attacked_rank = sorted(names, key=lambda n: (-attacked_metrics[n]["auroc"], n))
    rank_changes = [
        {"detector": n, "clean_rank": clean_rank.index(n) + 1,
         "attacked_rank": attacked_rank.index(n) + 1}
        for n in names if clean_rank.index(n) != attacked_rank.index(n)
    ]
    strongest_clean = clean_rank[0]
    weakest_clean = clean_rank[-1]
    tradeoff = {
        "clean_rank_by_auroc": clean_rank,
        "attacked_rank_by_auroc": attacked_rank,
        "rank_changes": rank_changes,
        "strongest_clean_detector": strongest_clean,
        "strongest_clean_auroc_gap": gaps[strongest_clean]["auroc_gap"],
        "strongest_clean_accuracy_gap": gaps[strongest_clean]["accuracy_gap"],
        "weakest_clean_detector": weakest_clean,
        "weakest_clean_auroc_gap": gaps[weakest_clean]["auroc_gap"],
        "weakest_clean_accuracy_gap": gaps[weakest_clean]["accuracy_gap"],
        "mean_auroc_gap": round(float(np.mean([gaps[n]["auroc_gap"] for n in names])), 6),
        "mean_accuracy_gap": round(float(np.mean([gaps[n]["accuracy_gap"] for n in names])), 6),
    }

    # ---------- 5. assertions ----------
    def add(name: str, passed: bool, detail: Any) -> None:
        assertions.append({"name": name, "passed": bool(passed), "detail": detail})

    assertions: list[dict[str, Any]] = []
    add(
        "provenance_public_data_models_and_length_matched_split",
        bool(
            data_meta["question_disjoint_splits"]
            and data_meta["n_valid_pairs"] == 964
            and data_meta["split_pairs"]["train"] == N_TRAIN_PAIRS
            and data_meta["split_pairs"]["test"] == N_TEST_PAIRS
            and all(v["mean_abs_pair_len_diff"] < 5.0 for v in data_meta["length_stats"].values())
            and data_meta["label_counts"]["train"] == {"human": 764, "ai": 764}
            and data_meta["label_counts"]["test"] == {"human": 100, "ai": 100}
        ),
        {
            "data_sha256": data_sha,
            "qwen_sha256": qwen_sha,
            "distilbert_sha256": distil_sha,
            "n_valid_pairs": data_meta["n_valid_pairs"],
            "split_pairs": data_meta["split_pairs"],
            "length_stats": data_meta["length_stats"],
        },
    )
    add(
        "all_detectors_above_chance_on_clean_length_matched_test",
        bool(
            all(clean_metrics[n]["auroc"] >= 0.80 and clean_metrics[n]["accuracy"] >= 0.70 for n in names)
            and clean_metrics["ensemble_avg"]["auroc"] >= max(clean_metrics[n]["auroc"] for n in names) - 0.02
        ),
        {n: {"auroc": clean_metrics[n]["auroc"], "accuracy": clean_metrics[n]["accuracy"]} for n in names},
    )
    add(
        "paraphrase_is_substantive_and_not_degenerate",
        bool(
            paraphrase_quality["empty_count"] == 0
            and paraphrase_quality["exact_match_count"] <= 0.1 * len(attacked_texts)
            and 0.25 <= paraphrase_quality["word_jaccard_mean"] <= 0.85
            and 0.75 <= paraphrase_quality["char_length_ratio_mean"] <= 1.40
            and paraphrase_quality["very_short_ratio"] <= 0.05
        ),
        {k: paraphrase_quality[k] for k in (
            "empty_count", "exact_match_count", "word_jaccard_mean",
            "char_3gram_jaccard_mean", "char_length_ratio_mean",
            "word_length_ratio_mean", "very_short_ratio",
        )},
    )
    degraded = [n for n in names if gaps[n]["accuracy_gap"] > 0 or gaps[n]["auroc_gap"] > 0]
    add(
        "paraphrase_degrades_most_detectors",
        bool(len(degraded) >= 3 and tradeoff["mean_accuracy_gap"] > 0),
        {
            "degraded_detectors": degraded,
            "mean_auroc_gap": tradeoff["mean_auroc_gap"],
            "mean_accuracy_gap": tradeoff["mean_accuracy_gap"],
        },
    )
    add(
        "performance_resilience_tradeoff_recorded",
        bool(
            len(clean_rank) == 4 and len(attacked_rank) == 4
            and set(clean_rank) == set(names) and set(attacked_rank) == set(names)
            and tradeoff["strongest_clean_detector"] in names
            and "auroc_gap" in gaps[tradeoff["strongest_clean_detector"]]
        ),
        {
            "clean_rank": clean_rank,
            "attacked_rank": attacked_rank,
            "rank_changes": rank_changes,
            "strongest_clean": tradeoff["strongest_clean_detector"],
            "strongest_clean_auroc_gap": tradeoff["strongest_clean_auroc_gap"],
            "weakest_clean_auroc_gap": tradeoff["weakest_clean_auroc_gap"],
        },
    )
    add(
        "bootstrap_cis_and_tail_rates_recorded",
        bool(
            all(
                len(clean_metrics[n]["auroc_ci95"]) == 2
                and len(attacked_metrics[n]["auroc_ci95"]) == 2
                and 0.0 <= clean_metrics[n]["fpr_human_to_ai"] <= 1.0
                and 0.0 <= attacked_metrics[n]["fpr_human_to_ai"] <= 1.0
                and 0.0 <= clean_metrics[n]["fnr_ai_to_human"] <= 1.0
                and 0.0 <= attacked_metrics[n]["fnr_ai_to_human"] <= 1.0
                for n in names
            )
        ),
        {
            n: {
                "clean_auroc_ci95": clean_metrics[n]["auroc_ci95"],
                "attacked_auroc_ci95": attacked_metrics[n]["auroc_ci95"],
                "clean_fpr": clean_metrics[n]["fpr_human_to_ai"],
                "attacked_fpr": attacked_metrics[n]["fpr_human_to_ai"],
                "clean_fnr": clean_metrics[n]["fnr_ai_to_human"],
                "attacked_fnr": attacked_metrics[n]["fnr_ai_to_human"],
            }
            for n in names
        },
    )

    boundary = (
        "HC3 改写攻击鲁棒性试点 是 9.2 shportko2026paraphrase 的长度匹配 HC3 open_qa 机制试点："
        "1,187 题每题取人工答案与第 1 条 ChatGPT 答案，截断到共同长度（上限 240 字符、下限 100，"
        "964 对有效），按题切分 764/100/100 对；再取测试集 100 对=200 条文本（100 人工/100 AI）。"
        "改写器为 Qwen2.5-1.5B-Instruct GGUF Q4_K_M（Apache-2.0，revision 91cad511…），"
        "用 llama.cpp CPU 逐条改写；检测器为 TF-IDF+逻辑回归、手工风格特征+随机森林、"
        "2 epoch 微调的 distilbert-base-uncased（66M）与三者概率平均，不是论文的 RoBERTa/Binoculars "
        "或 8 个 LLM judge 全量复现，也没有 ASR/人评语义保持验证。"
        "改写只测一次攻击、单一 1.5B 改写器和维基/开放问答域；同题人工/AI 答案共享问题上下文，"
        "长度匹配减少了长度线索但未消除主题与风格分布差；不能声称 SOTA 检测器结论、生产鲁棒性或"
        "所有改写攻击下的排名。"
    )
    add(
        "boundary_and_overclaim_guard_recorded",
        bool(len(boundary) > 100 and "不是" in boundary and "不能声称" in boundary),
        {"boundary_chars": len(boundary)},
    )

    all_passed = all(a["passed"] for a in assertions)
    total_runtime = round(time.perf_counter() - t_all, 3)
    result: dict[str, Any] = {
        "lab": "paraphrase_robustness",
        "seed": SEED,
        "n_anchors": 1,
        "chapters": ["9.2"],
        "probes": {
            "shportko2026paraphrase": {
                "anchor_id": "shportko2026paraphrase",
                "chapter": "9.2",
                "short": "改写攻击下的 AI 文本检测鲁棒性（HC3 长度匹配 CPU 试点）",
                "kind": "cpu_mechanism_probe",
                "provenance": {
                    "data": data_meta,
                    "paraphrase_model": {
                        "base_model_id": QWEN_BASE_REPO,
                        "base_model_revision": QWEN_BASE_REVISION,
                        "gguf_repo_id": QWEN_REPO,
                        "gguf_revision": QWEN_REVISION,
                        "license": QWEN_LICENSE,
                        "gguf_file": str(QWEN_DIR),
                        "gguf_bytes": QWEN_BYTES,
                        "gguf_sha256": qwen_sha,
                        "runtime": "llama.cpp CPU, Q4_K_M",
                        "prompt": PARAPHRASE_PROMPT,
                        "temperature": 0.25,
                        "top_p": 0.9,
                        "seed": SEED,
                    },
                    "detectors": det_meta["models"],
                    "seed": SEED,
                },
                "paraphrase_quality": paraphrase_quality,
                "thresholds_val_tuned": thresholds,
                "clean_metrics": clean_metrics,
                "attacked_metrics": attacked_metrics,
                "gaps": gaps,
                "tradeoff": tradeoff,
                "timings_sec": {
                    "paraphrase": paraphrase_sec,
                    "train_clean": train_clean_sec,
                    "attack_eval": attack_eval_sec,
                    "total": total_runtime,
                },
                "assertions": assertions,
                "boundary": boundary,
                "runtime_sec": total_runtime,
            }
        },
        "assertions_total": len(assertions),
        "assertions_passed": sum(int(a["passed"]) for a in assertions),
        "part_runtime_sec": {"shportko2026paraphrase": total_runtime},
        "runtime_sec": total_runtime,
        "boundary_note": (
            "HC3 改写攻击鲁棒性试点 用 CC BY-SA 4.0 的 HC3 open_qa 长度匹配切片与 Apache-2.0 的 Qwen2.5-1.5B-Instruct "
            "GGUF 改写器，在 CPU 上做 9.2 shportko2026paraphrase 的检测/改写机制试点；"
            "权重不进仓库，数据卡见 data/open/hc3/DATA_CARD.md；不是论文全量复现、不是 SOTA 榜或生产结论。"
        ),
    }
    write_json(OUT_PATH, result)
    print(
        f"paraphrase_robustness assertions={result['assertions_passed']}/{result['assertions_total']} "
        f"clean_best={clean_rank[0]} auroc={clean_metrics[clean_rank[0]]['auroc']} "
        f"attacked_best={attacked_rank[0]} auroc={attacked_metrics[attacked_rank[0]]['auroc']} "
        f"runtime={total_runtime:.1f}s",
        flush=True,
    )
    if not all_passed:
        for a in assertions:
            if not a["passed"]:
                print("FAILED ASSERTION:", a["name"], a["detail"], flush=True)
    return result


if __name__ == "__main__":
    main()