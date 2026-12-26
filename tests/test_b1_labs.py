"""B1.0 新增 Lab 的纯函数测试：0.1 lowrank、8.1 audit、4.4 两位数解析。"""

from __future__ import annotations

import numpy as np
import pytest
import torch

from labs.v00.ch01_lowrank import lowrank_audit, make_synthetic_weight
from labs.v04.ch04_rlvr import make_problem_bank, parse_answer, verify_arithmetic
from labs.v08.ch01_audit import build_synthetic_audit, per_sample_overlap
from llmbook.eval.audit import contamination_report

pytestmark = pytest.mark.fast


def test_lowrank_audit_monotone_and_lora_matches_svd():
    X = make_synthetic_weight(seed=1, shape=(24, 24), true_rank=4, noise_std=0.01)
    audit = lowrank_audit(X, [1, 4, 8], lora_alpha=4.0)
    errs = audit["relative_errors"]
    assert all(errs[i] > errs[i + 1] for i in range(len(errs) - 1))
    assert np.allclose(audit["lora_error_by_rank"], errs, atol=1e-10)
    assert audit["lora_scale_max_abs"] < 1e-10
    ev = audit["explained_variance"]
    assert all(ev[i] <= ev[i + 1] for i in range(len(ev) - 1))


def test_audit_lab_constructs_expected_groups():
    train, test, meta = build_synthetic_audit(seed=42)
    assert len(train) == 16 and len(test) == 120 and len(meta) == 120
    counts = {k: sum(1 for row in meta if row["kind"] == k) for k in ("contaminated", "near_leak", "clean")}
    assert counts == {"contaminated": 8, "near_leak": 6, "clean": 106}

    report = contamination_report(test, train, n_values=(8, 13))
    flagged_idx = {row["index"] for row in report["flagged"]}
    contaminated_idx = {i for i, row in enumerate(meta) if row["kind"] == "contaminated"}
    clean_idx = {i for i, row in enumerate(meta) if row["kind"] == "clean"}
    near_idx = {i for i, row in enumerate(meta) if row["kind"] == "near_leak"}
    assert flagged_idx == contaminated_idx
    assert not (flagged_idx & clean_idx) and not (flagged_idx & near_idx)
    assert all(per_sample_overlap(test, train, 13)[i] == 0.0 for i in near_idx)


@pytest.mark.parametrize(
    "answer,expected",
    [
        ("07", (7, True)),
        ("99", (99, True)),
        ([1, 2], (12, True)),
        (("0", "3"), None),  # 非 int 序列：格式失败
        ("7", (None, False)),
        ("100", (None, False)),
        ("-1", (None, False)),
        ([10, 2], (None, False)),
        ([], (None, False)),
    ],
)
def test_parse_answer_contract(answer, expected):
    got = parse_answer(answer)
    if expected is None:
        assert got == (None, False)
    else:
        assert got == expected


def test_verify_arithmetic_reward_and_parse_fail():
    assert verify_arithmetic("07", 7) == (True, 7)
    assert verify_arithmetic("07", 8) == (False, 7)
    assert verify_arithmetic("7", 7) == (False, None)
    assert verify_arithmetic([1, 5], 15) == (True, 15)


def test_problem_bank_disjoint_and_gold_consistent():
    train, test = make_problem_bank(n_train=20, n_test=10, seed=42)
    assert len(train["gold"]) == 20 and len(test["gold"]) == 10
    train_keys = {
        (int(a_t), int(a_o), int(op), int(b_t), int(b_o))
        for a_t, a_o, op, b_t, b_o in zip(
            train["a_tens"], train["a_ones"], train["op"], train["b_tens"], train["b_ones"]
        )
    }
    test_keys = {
        (int(a_t), int(a_o), int(op), int(b_t), int(b_o))
        for a_t, a_o, op, b_t, b_o in zip(
            test["a_tens"], test["a_ones"], test["op"], test["b_tens"], test["b_ones"]
        )
    }
    assert train_keys.isdisjoint(test_keys)
    # 两个池各半，且 gold 与 a±b 一致、答案在 0..99
    assert int((train["op"] == 0).sum()) == 10 and int((train["op"] == 1).sum()) == 10
    a = train["a_tens"] * 10 + train["a_ones"]
    b = train["b_tens"] * 10 + train["b_ones"]
    gold = torch.where(train["op"] == 0, a + b, a - b)
    assert torch.equal(gold, train["gold"])
    assert int(gold.min()) >= 0 and int(gold.max()) <= 99
    assert torch.equal(train["y_tens"] * 10 + train["y_ones"], train["gold"])