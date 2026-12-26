"""0.1 linalg 与 8.1 audit 的包级测试。"""

from __future__ import annotations

import numpy as np
import pytest

from llmbook.eval.audit import benchmark_card, contamination_report, ngram_overlap
from llmbook.foundations.linalg import lora_decompose, reconstruction_error, svd_low_rank

pytestmark = pytest.mark.fast


def test_svd_low_rank_error_monotone():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(32, 24))
    errs = []
    for r in (1, 4, 8, 16):
        U, s, Vt = svd_low_rank(X, r)
        Xhat = (U * s[None, :]) @ Vt
        errs.append(reconstruction_error(X, Xhat)["relative_fro"])
    assert all(errs[i] >= errs[i + 1] - 1e-12 for i in range(len(errs) - 1))
    assert errs[-1] < errs[0]


def test_lora_decompose_shapes_and_scaling():
    rng = np.random.default_rng(1)
    U = rng.normal(size=(16, 4))
    V = rng.normal(size=(4, 12))
    W = U @ V + 1e-3 * rng.normal(size=(16, 12))
    B4, A4 = lora_decompose(W, rank=4, alpha=4.0)  # alpha/rank=1
    assert B4.shape == (16, 4) and A4.shape == (4, 12)
    assert reconstruction_error(W, B4 @ A4)["relative_fro"] < 0.05
    B8, A8 = lora_decompose(W, rank=4, alpha=8.0)  # alpha/rank=2
    assert np.allclose(B8 @ A8, 2.0 * (B4 @ A4), atol=1e-10)


def test_ngram_overlap_and_contamination_report():
    train = ["a b c d e f g h i j k l m n"]
    test = ["a b c d e f g h i j k l m n", "x y z u v w p q r s t o"]
    assert ngram_overlap(test, train, 4) > 0
    report = contamination_report(test, train, n_values=(4, 8))
    assert "per_n" in report and "flagged" in report
    assert any(row["index"] == 0 for row in report["flagged"])


def test_benchmark_card_validation():
    card = benchmark_card("math", ["verifiable"], ["contamination"])
    assert card["scores_included"] is False
    with pytest.raises(ValueError):
        benchmark_card("unknown", [], [])