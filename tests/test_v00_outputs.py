"""卷 0 基础 Lab 输出契约与组件测试（B15 补全 0.2–0.6）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("ch", ["ch01", "ch02", "ch03", "ch04", "ch05", "ch06"])
def test_v00_lab_contract(ch):
    data = json.loads((ROOT / "outputs/v00" / f"{ch}.json").read_text(encoding="utf-8"))
    assert data["chapter"].startswith("0.")
    assert data["seed"] == 42 and 0 < data["runtime_sec"] < 300
    assert data["assertions"] and all(a["passed"] for a in data["assertions"])
    for rel in data["figures"]:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 1000


def test_v00_prob_metrics():
    m = json.loads((ROOT / "outputs/v00/ch02.json").read_text(encoding="utf-8"))["metrics"]
    assert m["kl_pq"] >= 0 and m["kl_qp"] >= 0 and m["kl_pq"] != m["kl_qp"]
    assert abs(m["ce_pq"] - (m["entropy_p"] + m["kl_pq"])) < 1e-9
    assert abs(m["perplexity"] - 2.718281828 ** m["ce_pq"]) < 1e-6
    rows = m["empirical_kl_by_temp"]
    t1 = [r for r in rows if r["T"] == 1.0 and r["top_p"] == 1.0][0]
    assert t1["empirical_kl"] == min(r["empirical_kl"] for r in rows if r["top_p"] == 1.0)


def test_v00_optim_metrics():
    m = json.loads((ROOT / "outputs/v00/ch03.json").read_text(encoding="utf-8"))["metrics"]
    assert m["runs"]["AdamW"]["final_loss"] < 0.1 * m["runs"]["SGD"]["final_loss"]
    wd = m["wd_sweep"]
    assert wd[-1]["weight_norm"] < wd[0]["weight_norm"]
    assert m["rosenbrock"]["finite_diff_err"] < 1e-4
    assert m["rosenbrock"]["loss_end"] < m["rosenbrock"]["loss_start"]


def test_v00_numerics_metrics():
    m = json.loads((ROOT / "outputs/v00/ch04.json").read_text(encoding="utf-8"))["metrics"]
    assert m["naive_overflow"] is True
    assert m["max_abs_diff"] < 1e-10
    assert m["bottleneck"] in {"memory-bound", "compute-bound"}
    sweep = m["token_sweep"]
    assert sweep[0]["bottleneck"] == "memory-bound" and sweep[-1]["bottleneck"] == "compute-bound"
    assert m["total_training_bytes"] == 4 * m["param_bytes"] + m["activation_bytes"]


def test_v00_ml_basics_and_mlp_metrics():
    m = json.loads((ROOT / "outputs/v00/ch05.json").read_text(encoding="utf-8"))["metrics"]
    by_deg = {r["degree"]: r for r in m["degree_rows"]}
    assert by_deg[25]["train_mse"] < by_deg[3]["train_mse"]
    assert by_deg[25]["test_mse"] > by_deg[3]["test_mse"]
    assert m["bias_variance"]["decomp_gap"] < 1e-9
    m6 = json.loads((ROOT / "outputs/v00/ch06.json").read_text(encoding="utf-8"))["metrics"]
    assert m6["max_grad_diff"] < 1e-8
    assert m6["n_params"] == 1251 and m6["final_loss"] < 0.35 * m6["initial_loss"]
    assert m6["train_acc"] >= 0.9 and m6["test_acc"] >= 0.85


def test_v00_components():
    import numpy as np
    import torch
    from llmbook.foundations.mlp import NumpyMLP, TorchMLP, gradcheck, make_spiral
    from llmbook.foundations.ml_basics import fit_polynomial, predict_polynomial
    from llmbook.foundations.numerics import stable_cross_entropy, stable_softmax
    from llmbook.foundations.optim import AdamW, quadratic_matrix, rosenbrock
    from llmbook.foundations.prob import cross_entropy, kl_divergence, perplexity, temperature_sample
    from llmbook.perf.cost import arithmetic_intensity, flops_mlp, memory_bytes
    assert abs(cross_entropy([0.7, 0.3], [0.5, 0.5]) - np.log(2)) < 1e-9
    assert kl_divergence([0.5, 0.5], [0.5, 0.5]) == 0.0
    assert abs(perplexity(np.array([[0.5, 0.5]]), np.array([0])) - 2.0) < 1e-9
    rng = np.random.default_rng(0)
    assert temperature_sample(np.array([0.0, 0.0]), 1.0, 1.0, rng) in (0, 1)
    x = np.array([1.0, 2.0]); opt = AdamW([x], lr=0.1)
    opt.grads[0][:] = np.array([1.0, -1.0]); opt.zero_grad(); assert np.all(opt.grads[0] == 0)
    f, g = rosenbrock(np.array([1.0, 1.0])); assert f == 0.0 and np.allclose(g, 0.0)
    assert np.all(np.linalg.eigvalsh(quadratic_matrix(50.0)) > 0)
    z = np.array([[1000.0, 0.0], [0.0, 0.0]])
    assert np.isfinite(stable_softmax(z)).all()
    loss, grad = stable_cross_entropy(np.array([[50.0, 0.0], [0.0, 50.0]]), np.array([0, 1]))
    assert loss < 1e-3 and grad.shape == (2, 2)
    w = fit_polynomial(np.array([0.0, 1.0, 2.0]), np.array([0.0, 1.0, 2.0]), 1, 1e-9)
    assert np.allclose(predict_polynomial(w, np.array([3.0])), [3.0], atol=1e-6)
    mlp = NumpyMLP([2, 8, 3], seed=0); tm = TorchMLP([2, 8, 3], seed=0)
    X, y = make_spiral(5, 3, 0.05, seed=0)
    gc = gradcheck(mlp, tm, X, y, tol=1e-8)
    assert gc["passed"]
    assert flops_mlp(4, [8], 2, 10)["params"] == 4 * 8 + 8 + 8 * 2 + 2
    memo = memory_bytes(1000, 4.0, 100, 4.0)
    assert memo["total_training_bytes"] == 4 * 4000 + 400
    assert arithmetic_intensity(100, 4) == 25.0
