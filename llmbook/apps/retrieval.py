"""6.2 检索基础：倒排索引、BM25、随机投影稠密检索、RRF 与指标。"""

from __future__ import annotations

import hashlib
import math
import re
from collections import defaultdict
from typing import Callable, Iterable, Sequence

import numpy as np

_TOKEN = re.compile(r"[a-z0-9_]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class InvertedIndex:
    def __init__(self) -> None:
        self.postings: dict[str, dict[str, int]] = defaultdict(dict)
        self.doc_len: dict[str, int] = {}

    def add(self, doc_id: str, tokens: Sequence[str]) -> None:
        toks = list(tokens)
        self.doc_len[doc_id] = len(toks)
        tf: dict[str, int] = defaultdict(int)
        for t in toks:
            tf[t] += 1
        for t, c in tf.items():
            self.postings[t][doc_id] = c

    def query(self, tokens: Sequence[str]) -> dict[str, int]:
        """返回并集命中文档及词项命中数。"""
        hits: dict[str, int] = defaultdict(int)
        for t in set(tokens):
            for d in self.postings.get(t, {}):
                hits[d] += 1
        return dict(hits)

    @property
    def n_docs(self) -> int:
        return len(self.doc_len)


class BM25:
    def __init__(self, index: InvertedIndex, k1: float = 1.5, b: float = 0.75):
        if k1 < 0 or not 0 <= b <= 1:
            raise ValueError("k1>=0 且 0<=b<=1")
        self.index, self.k1, self.b = index, k1, b
        self.n = index.n_docs
        self.avgdl = float(np.mean(list(index.doc_len.values()))) if self.n else 0.0

    def idf(self, term: str) -> float:
        df = len(self.index.postings.get(term, {}))
        # Lucene-style 平滑，保证非负
        return math.log(1.0 + (self.n - df + 0.5) / (df + 0.5))

    def score(self, query: Sequence[str], doc_id: str) -> float:
        dl = self.index.doc_len[doc_id]
        s = 0.0
        for t in query:
            tf = self.index.postings.get(t, {}).get(doc_id, 0)
            if tf:
                denom = tf + self.k1 * (1 - self.b + self.b * dl / max(1e-9, self.avgdl))
                s += self.idf(t) * tf * (self.k1 + 1) / denom
        return s

    def rank(self, query: Sequence[str], topk: int = 10) -> list[tuple[str, float]]:
        cands = self.index.query(query)
        scored = [(d, self.score(query, d)) for d in cands]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored[:topk]


class DenseRetriever:
    """确定性随机投影双塔：字符三元组哈希 -> 固定随机矩阵 -> 归一化向量。"""

    def __init__(self, dim: int = 64, n_features: int = 4096, seed: int = 42):
        # count sketch：随机哈希把字符 n-gram 投到固定维度，等价于稀疏随机投影
        self.dim, self.n_features, self.seed = dim, n_features, seed
        self.doc_vecs: dict[str, np.ndarray] = {}

    def features(self, tokens: Iterable[str]) -> list[tuple[int, float]]:
        out: list[tuple[int, float]] = []
        for t in tokens:
            out.append((int(hashlib.md5(f"{self.seed}:{t}".encode()).hexdigest()[:8], 16) % self.dim, 3.0))
            padded = f"^{t}$"
            for i in range(max(1, len(padded) - 2)):
                g = padded[i:i + 3]
                out.append((int(hashlib.md5(f"{self.seed}:{g}".encode()).hexdigest()[:8], 16) % self.dim, 1.0))
        return out

    def embed(self, tokens: Sequence[str]) -> np.ndarray:
        v = np.zeros(self.dim)
        for idx, w in self.features(tokens):
            v[idx] += w
        n = np.linalg.norm(v)
        return v / n if n > 0 else v

    def add(self, doc_id: str, tokens: Sequence[str]) -> None:
        self.doc_vecs[doc_id] = self.embed(tokens)

    def score(self, query: Sequence[str]) -> dict[str, float]:
        qv = self.embed(query)
        return {d: float(np.dot(qv, v)) for d, v in self.doc_vecs.items()}

    def rank(self, query: Sequence[str], topk: int = 10) -> list[tuple[str, float]]:
        sc = self.score(query)
        out = sorted(sc.items(), key=lambda x: (-x[1], x[0]))
        return out[:topk]


def hybrid_rrf(sparse: list[tuple[str, float]], dense: list[tuple[str, float]],
               k: int = 60, c: int = 0) -> list[tuple[str, float]]:
    """Reciprocal Rank Fusion：只看名次，避开稀疏分与余弦分的量纲冲突。"""
    scores: dict[str, float] = defaultdict(float)
    for ranking in (sparse, dense):
        for rank, (doc, _) in enumerate(ranking, 1):
            scores[doc] += 1.0 / (rank + k + c)
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))


def recall_at_k(qrels: dict[str, set[str]], ranking: list[tuple[str, float]], k: int) -> float:
    if not qrels:
        return 0.0
    got = {d for d, _ in ranking[:k]}
    return len(got & qrels) / len(qrels)


def mrr_at_k(qrels: dict[str, set[str]], ranking: list[tuple[str, float]], k: int) -> float:
    for i, (d, _) in enumerate(ranking[:k], 1):
        if d in qrels:
            return 1.0 / i
    return 0.0


def ndcg_at_k(qrels: dict[str, float] | set[str], ranking: list[tuple[str, float]], k: int) -> float:
    """qrels 可为相关集合（二值）或 {doc: grade}。"""
    gains = {d: 1.0 for d in qrels} if isinstance(qrels, (set, list, tuple)) else dict(qrels)
    dcg = 0.0
    for i, (d, _) in enumerate(ranking[:k], 1):
        rel = gains.get(d, 0.0)
        dcg += (2 ** rel - 1) / math.log2(i + 1)
    ideal = sorted(gains.values(), reverse=True)[:k]
    idcg = sum((2 ** g - 1) / math.log2(i + 1) for i, g in enumerate(ideal, 1))
    return dcg / idcg if idcg > 0 else 0.0