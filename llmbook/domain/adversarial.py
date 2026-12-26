"""9.2 反爬与对抗智能：统计式生成文本检测特征、改写攻击、鲁棒性差与行为序列信号。"""
from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

from llmbook.domain.risk import fit_baseline, predict_proba, roc_auc


def statistical_features(text: str) -> np.ndarray:
    """无需外部模型的文本统计特征（11 维）：
    [长度, 独特字比例, 字熵, 二元组重复率, 标点比例, 数字比例, 逗号密度,
     最高频字占比, 平均子句长度, 模板连接词计数, 话语标记顺序分]。"""
    s = text.strip()
    n = max(1, len(s))
    counts = Counter(s)
    uniq = len(counts) / n
    probs = np.array([c / n for c in counts.values()])
    ent = float(-(probs * np.log(probs + 1e-12)).sum())
    bigrams = [s[i:i + 2] for i in range(len(s) - 1)]
    b_repeat = 1.0 - (len(set(bigrams)) / max(1, len(bigrams)))
    punct = sum(1 for ch in s if ch in "，。！？；：、,.!?;:") / n
    digits = sum(1 for ch in s if ch.isdigit()) / n
    commas = s.count("，") + s.count(",")
    max_freq = max(counts.values()) / n if counts else 0.0
    clauses = [c for c in re.split(r"[，。！？；,.!?;]", s) if c]
    avg_clause = float(np.mean([len(c) for c in clauses])) if clauses else 0.0
    markers = sum(s.count(w) for w in ["首先", "其次", "最后", "综上所述", "总之", "因此", "此外", "值得注意"])
    # 话语标记顺序分：首先→其次→最后 依次出现记 +1，逆序记 −1，缺失/混记为 0
    order = 0.0
    triples = [("首先", "其次", "最后"), ("第一", "第二", "最终"), ("首先", "第二", "最后")]
    for a, b, c in triples:
        ia, ib, ic = s.find(a), s.find(b), s.find(c)
        if ia >= 0 and ib >= 0 and ic >= 0:
            order = 1.0 if ia < ib < ic else (-1.0 if ia > ib > ic else 0.0)
            break
    return np.array([math.log1p(len(s)), uniq, ent, b_repeat, punct, digits, commas / n, max_freq,
                     avg_clause, markers, order], dtype=float)


def fit_detector(X, y, l2: float = 1.0) -> dict:
    """拟合逻辑回归检测器（y=1 表示机器生成）。返回含基础模型与阈值 0.5 的字典。"""
    model = fit_baseline(np.asarray(X, dtype=float), np.asarray(y, dtype=int), l2=l2)
    return {"clf": model, "threshold": 0.5}


def detector_scores(detector: dict, X) -> np.ndarray:
    return predict_proba(detector["clf"], np.asarray(X, dtype=float))


def detector_metrics(y_true, scores, threshold: float = 0.5) -> dict:
    y = np.asarray(y_true, dtype=int); s = np.asarray(scores, dtype=float)
    pred = (s >= threshold).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"AUROC": roc_auc(y, s), "F1": f1, "accuracy": (tp + tn) / max(1, len(y)),
            "precision": precision, "recall": recall, "TP": tp, "FP": fp, "FN": fn, "TN": tn}


_SYNONYMS = [("首先", "第一"), ("其次", "第二"), ("最后", "最终"), ("综上所述", "总的来说"), ("总之", "总的看"),
             ("因此", "所以"), ("可以", "能"), ("非常", "很"), ("此外", "另外"), ("值得注意", "要注意"),
             ("我们", "大家"), ("进行", "做"), ("以及", "和"), ("但是", "不过"), ("因为", "由于")]


def paraphrase(text: str, level: str) -> str:
    """三档规则改写：synonym（同义词替换）、reorder（子句/句子重排）、noise（噪声字符插入）。"""
    s = text
    if level in ("synonym", "light"):
        for a, b in _SYNONYMS:
            s = s.replace(a, b)
        return s
    if level in ("reorder", "medium"):
        s = paraphrase(s, "synonym")
        parts = re.split(r"(?<=[。！？])", s)
        parts = [p for p in parts if p]
        if len(parts) > 1:
            parts = parts[::-1]
        out = []
        for p in parts:
            clauses = [c for c in re.split(r"(?<=[，；])", p) if c]
            if len(clauses) > 1:
                # 交换相邻子句对
                for i in range(0, len(clauses) - 1, 2):
                    clauses[i], clauses[i + 1] = clauses[i + 1], clauses[i]
            out.append("".join(clauses))
        return "".join(out)
    if level == "noise":
        s = paraphrase(s, "synonym")
        noise = "·~啊呢"
        chars = list(s)
        out = []
        for i, ch in enumerate(chars):
            out.append(ch)
            if i > 0 and i % 4 == 0:
                out.append(noise[(i // 4) % len(noise)])
        return "".join(out)
    raise ValueError("level 只支持 synonym/reorder/noise（或 light/medium）")


def robustness_gap(metrics_before: dict, metrics_after: dict) -> dict:
    """G = M0 − M1：改写前减去改写后；正数表示性能下降，另给相对降幅。"""
    keys = ["AUROC", "F1", "accuracy"]
    out = {}
    for k in keys:
        if k in metrics_before and k in metrics_after:
            gap = float(metrics_before[k] - metrics_after[k])
            out[f"gap_{k}"] = gap
            out[f"relative_gap_{k}"] = gap / metrics_before[k] if metrics_before[k] else float("nan")
    return out


def sequence_features(gaps) -> np.ndarray:
    """行为序列特征（5 维）：间隔均值、标准差、变异系数、最小间隔、极短间隔(<0.5s)比例。"""
    g = np.asarray(gaps, dtype=float)
    mean = float(g.mean()); std = float(g.std())
    return np.array([mean, std, std / (mean + 1e-9), float(g.min()), float((g < 0.5).mean())], dtype=float)


def simulate_sequence_signals(n: int = 400, seed: int = 0) -> dict:
    """合成请求到达间隔：真人（对数正态、变异大）vs 脚本（均匀短间隔、极规律），
    用序列特征拟合简单检测器并报告 ROC-AUC；用于与内容检测互补对照。"""
    rng = np.random.default_rng(seed)
    human_gaps = np.clip(rng.lognormal(mean=1.0, sigma=0.7, size=(n, 12)), 0.05, None)
    bot_gaps = np.clip(rng.normal(loc=1.2, scale=0.08, size=(n, 12)), 0.05, None)
    Xh = np.stack([sequence_features(g) for g in human_gaps]); Xb = np.stack([sequence_features(g) for g in bot_gaps])
    X = np.vstack([Xh, Xb]); y = np.concatenate([np.zeros(n), np.ones(n)]).astype(int)
    model = fit_baseline(X, y, l2=0.5)
    auc = roc_auc(y, predict_proba(model, X))
    return {"AUROC": float(auc), "human_mean_cv": float(Xh[:, 2].mean()), "bot_mean_cv": float(Xb[:, 2].mean()),
            "n_per_class": int(n)}