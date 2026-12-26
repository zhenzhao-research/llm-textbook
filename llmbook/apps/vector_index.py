"""6.3 向量索引：精确 KNN、IVF-PQ、HNSW-lite 与规则重排。"""

from __future__ import annotations

import heapq
from typing import Sequence

import numpy as np


def l2(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.sum((a - b) ** 2, axis=-1)


def exact_knn(queries: np.ndarray, vectors: np.ndarray, k: int = 10) -> np.ndarray:
    """暴力精确 KNN，返回 (nq, k) 索引。"""
    d = l2(queries[:, None, :], vectors[None, :, :])
    return np.argsort(d, axis=1)[:, :k]


def kmeans(x: np.ndarray, k: int, n_iter: int = 15, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if len(x) < k:
        raise ValueError("样本数小于簇数")
    # k-means++ 初始化，避免随机初值把两个簇合并
    centers = [x[rng.integers(len(x))]]
    for _ in range(1, k):
        d2 = np.min(l2(x[:, None, :], np.asarray(centers)[None, :, :]), axis=1)
        prob = d2 / max(1e-12, d2.sum())
        centers.append(x[rng.choice(len(x), p=prob)])
    centers = np.asarray(centers, dtype=np.float64).copy()
    for _ in range(n_iter):
        assign = np.argmin(l2(x[:, None, :], centers[None, :, :]), axis=1)
        for j in range(k):
            mask = assign == j
            if mask.any():
                centers[j] = x[mask].mean(axis=0)
    return centers


class IVFPQ:
    def __init__(self, dim: int, nlist: int = 8, nsub: int = 4, nbits: int = 4, seed: int = 42):
        if dim % nsub:
            raise ValueError("dim 必须能被 nsub 整除")
        self.dim, self.nlist, self.nsub, self.nbits, self.seed = dim, nlist, nsub, nbits, seed
        self.dsub = dim // nsub
        self.ksub = min(2 ** nbits, 64)
        self.coarse: np.ndarray | None = None
        self.codebooks: list[np.ndarray] = []
        self.assignments: np.ndarray | None = None
        self.codes: np.ndarray | None = None

    def fit(self, vectors: np.ndarray) -> "IVFPQ":
        self.coarse = kmeans(vectors, self.nlist, seed=self.seed)
        assign = np.argmin(l2(vectors[:, None, :], self.coarse[None, :, :]), axis=1)
        self.assignments = assign
        codes = np.zeros((len(vectors), self.nsub), dtype=np.int16)
        for s in range(self.nsub):
            sl = slice(s * self.dsub, (s + 1) * self.dsub)
            residual = vectors[:, sl] - self.coarse[assign][:, sl]
            cb = kmeans(residual, min(self.ksub, len(residual)), seed=self.seed + s + 1)
            self.codebooks.append(cb)
            codes[:, s] = np.argmin(l2(residual[:, None, :], cb[None, :, :]), axis=1)
        self.codes = codes
        return self

    def _reconstruct(self, idx: np.ndarray) -> np.ndarray:
        base = self.coarse[self.assignments[idx]]
        parts = [self.codebooks[s][self.codes[idx, s]] for s in range(self.nsub)]
        return base + np.concatenate(parts, axis=1)

    def search(self, q: np.ndarray, topk: int = 10, nprobe: int = 2) -> np.ndarray:
        if self.coarse is None or self.codes is None:
            raise RuntimeError("先 fit")
        cd = l2(self.coarse, q)
        probe = np.argsort(cd)[:nprobe]
        cand = np.where(np.isin(self.assignments, probe))[0]
        if len(cand) == 0:
            return np.zeros(0, dtype=np.int64)
        rec = self._reconstruct(cand)
        d = l2(rec, q[None, :])
        order = np.argsort(d)
        return cand[order[:topk]]

    def memory_bytes(self) -> int:
        coarse = self.coarse.nbytes if self.coarse is not None else 0
        books = sum(cb.nbytes for cb in self.codebooks)
        codes = self.codes.nbytes if self.codes is not None else 0
        return int(coarse + books + codes)


class HNSWLite:
    """单层邻居表 + 贪心束搜索（保留 HNSW 的贪心导航思想，不实现多层跳表）。"""

    def __init__(self, dim: int, m: int = 12):
        self.dim, self.m = dim, m
        self.vectors: np.ndarray | None = None
        self.graph: list[list[int]] = []
        self.entries: list[int] = [0]

    def build(self, vectors: np.ndarray) -> "HNSWLite":
        self.vectors = vectors.astype(np.float64)
        n = len(vectors)
        sq = np.sum(self.vectors * self.vectors, axis=1)
        d = sq[:, None] + sq[None, :] - 2.0 * (self.vectors @ self.vectors.T)
        np.fill_diagonal(d, np.inf)
        self.graph = [[int(j) for j in np.argsort(d[i])[: min(self.m, n - 1)]] for i in range(n)]
        # 单层图按簇天然不连通；用一组固定入口模拟 HNSW 上层入口的桥接作用
        step = max(1, n // 16)
        self.entries = list(range(0, n, step))[:16]
        return self

    def search(self, q: np.ndarray, topk: int = 10, efs: int = 16) -> np.ndarray:
        if self.vectors is None:
            raise RuntimeError("先 build")
        qd = (np.asarray(q) - self.vectors)
        dist = np.sum(qd * qd, axis=1)
        visited = set(self.entries)
        best: list[tuple[float, int]] = [(-float(dist[e]), int(e)) for e in self.entries[:efs]]
        heapq.heapify(best)
        frontier: list[tuple[float, int]] = [(float(dist[e]), int(e)) for e in self.entries]
        heapq.heapify(frontier)
        while frontier:
            dcur, cur = heapq.heappop(frontier)
            if len(best) >= efs and dcur > -best[0][0]:
                break
            for nb in self.graph[cur]:
                if nb in visited:
                    continue
                visited.add(nb)
                dn = float(dist[nb])
                if len(best) < efs or dn < -best[0][0]:
                    heapq.heappush(best, (-dn, nb))
                    heapq.heappush(frontier, (dn, nb))
                    if len(best) > efs:
                        heapq.heappop(best)
        out = sorted((-b[0], b[1]) for b in best)
        return np.asarray([i for _, i in out[:topk]], dtype=np.int64)

    def index_bytes(self) -> int:
        if self.vectors is None:
            return 0
        return int(self.vectors.nbytes + sum(len(g) for g in self.graph) * 4)


class Reranker:
    """规则重排：字面重叠 + 原检索分，对 top-k 候选重新排序。"""

    def __init__(self, alpha: float = 0.5):
        self.alpha = alpha

    def rerank(self, query: str, candidates: list[tuple[int, float, str]]) -> list[tuple[int, float]]:
        q_tokens = set(query.lower().split())
        scored = []
        for idx, base_score, text in candidates:
            overlap = len(q_tokens & set(text.lower().split())) / max(1, len(q_tokens))
            scored.append((idx, base_score + self.alpha * overlap))
        return sorted(scored, key=lambda x: (-x[1], x[0]))