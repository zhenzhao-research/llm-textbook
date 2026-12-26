"""2.2 字符级近重复去重：n-gram MinHash 签名 + LSH 分桶 + 精确 Jaccard 复核。

纯标准库实现；`hashlib.blake2b` 与固定 splitmix 置换保证跨进程可复现。
"""

from __future__ import annotations

import hashlib

_P = (1 << 61) - 1
_MASK64 = (1 << 64) - 1


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def shingles(text: str, n: int = 5) -> set[str]:
    """字符 n-gram 集合；n 大于文本长度时退化为整串单元素集合。"""
    if n < 1:
        raise ValueError("n 必须 >=1")
    s = _normalize(text)
    if len(s) <= n:
        return {s} if s else set()
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def jaccard(a: str, b: str, n: int = 5) -> float:
    """两文本字符 n-gram 集合的 Jaccard 相似度。"""
    sa, sb = shingles(a, n), shingles(b, n)
    if not sa and not sb:
        return 1.0
    union = sa | sb
    return len(sa & sb) / len(union) if union else 0.0


def _splitmix64(x: int) -> int:
    x = (x + 0x9E3779B97F4A7C15) & _MASK64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & _MASK64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & _MASK64
    return (x ^ (x >> 31)) & _MASK64


def _permutations(num_perm: int, seed: int) -> list[tuple[int, int]]:
    out = []
    state = seed & _MASK64
    for _ in range(num_perm):
        state = _splitmix64(state)
        a = 1 + state % (_P - 1)
        state = _splitmix64(state)
        b = state % _P
        out.append((a, b))
    return out


def _hash_shingle(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "big") % _P


def minhash_signature(text: str, num_perm: int = 64, n: int = 5, seed: int = 0) -> tuple[int, ...]:
    """对字符 n-gram 集合计算 MinHash 签名（长度 num_perm）。"""
    if num_perm < 1:
        raise ValueError("num_perm 必须 >=1")
    sh = shingles(text, n)
    if not sh:
        return tuple([0] * num_perm)
    hs = [_hash_shingle(s) for s in sh]
    sig = []
    for a, b in _permutations(num_perm, seed):
        sig.append(min((a * h + b) % _P for h in hs))
    return tuple(sig)


def _lsh_candidates(sigs: list[tuple[int, ...]], bands: int, rows: int) -> set[tuple[int, int]]:
    buckets: dict[tuple[int, ...], list[int]] = {}
    pairs: set[tuple[int, int]] = set()
    for idx, sig in enumerate(sigs):
        for b in range(bands):
            start = b * rows
            key = sig[start:start + rows]
            if len(key) < rows:
                continue
            bucket = buckets.setdefault(key, [])
            for prev in bucket:
                pairs.add((prev, idx) if prev < idx else (idx, prev))
            bucket.append(idx)
    return pairs


def minhash_groups(
    texts: list[str],
    *,
    num_perm: int = 64,
    threshold: float = 0.8,
    n: int = 5,
    bands: int = 16,
    seed: int = 0,
) -> list[list[int]]:
    """返回近重复组（仅含 size>=2 的组，组内索引升序，组间按首索引升序）。"""
    if not 0 < threshold <= 1:
        raise ValueError("threshold 必须在 (0,1] 内")
    if bands < 1 or num_perm % bands != 0:
        raise ValueError("num_perm 必须能被 bands 整除")
    rows = num_perm // bands
    sigs = [minhash_signature(t, num_perm=num_perm, n=n, seed=seed) for t in texts]
    pairs = _lsh_candidates(sigs, bands, rows)
    parent = list(range(len(texts)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    for i, j in sorted(pairs):
        if jaccard(texts[i], texts[j], n=n) >= threshold:
            union(i, j)
    grouped: dict[int, list[int]] = {}
    for i in range(len(texts)):
        grouped.setdefault(find(i), []).append(i)
    groups = [sorted(g) for g in grouped.values() if len(g) > 1]
    groups.sort(key=lambda g: g[0])
    return groups


def minhash_dedup(
    texts: list[str],
    num_perm: int = 64,
    threshold: float = 0.8,
    n: int = 5,
    *,
    bands: int = 16,
    seed: int = 0,
) -> list[bool]:
    """返回 keep 布尔列表：每组只保留索引最小的一篇，其余标记为重复。"""
    groups = minhash_groups(
        texts, num_perm=num_perm, threshold=threshold, n=n, bands=bands, seed=seed,
    )
    keep = [True] * len(texts)
    for group in groups:
        for idx in group[1:]:
            keep[idx] = False
    return keep


__all__ = ["jaccard", "minhash_dedup", "minhash_groups", "minhash_signature", "shingles"]