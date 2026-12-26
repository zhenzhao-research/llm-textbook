"""1.1 n-gram 计数、平滑与困惑度测试。"""

from __future__ import annotations

import math

import pytest

from labs.v01.ch01_ngram import build_ngram_counts, compute_ppl, smoothed_prob, zero_context_rate

pytestmark = pytest.mark.fast


def test_bigram_additive_smoothing_normalizes_and_uses_context():
    model = build_ngram_counts("abab", n=2)
    # 上下文 'a' 后出现 b 两次；'a' 未出现时全部概率由平滑给出。
    assert smoothed_prob(model, "a", "b", kind="additive", alpha=1.0) > smoothed_prob(model, "a", "a", kind="additive", alpha=1.0)
    probs = [smoothed_prob(model, ("a",), w, kind="additive", alpha=1.0) for w in model.vocab]
    assert abs(sum(probs) - 1.0) < 1e-9
    # 未出现上下文也归一化
    probs_unseen = [smoothed_prob(model, ("z",), w, kind="additive", alpha=1.0) for w in model.vocab]
    assert abs(sum(probs_unseen) - 1.0) < 1e-9


def test_backoff_positive_and_bounded():
    model = build_ngram_counts("the cat sees the cat.", n=3)
    p_seen = smoothed_prob(model, ("e", " "), "c", kind="backoff")
    p_unseen = smoothed_prob(model, ("z", "z"), "c", kind="backoff")
    assert 0 < p_seen <= 1
    assert 0 < p_unseen <= 1
    assert p_seen > p_unseen


def test_ppl_consistent_with_uniform_unigram():
    model = build_ngram_counts("ab", n=1)
    model.kind = "additive"
    model.alpha = 1.0
    # 训练文本 'ab'，V=2+；对在词表内均匀猜测时，PPL 应回到词表大小附近。
    p_ppl = compute_ppl(model, "ab")
    assert p_ppl >= 2.0
    assert math.isfinite(p_ppl)
    # 看到 3-gram 中未出现的上下文比例应可计算
    m3 = build_ngram_counts("aaaaab", n=3)
    assert 0.0 <= zero_context_rate(m3, "aaaaab") <= 1.0