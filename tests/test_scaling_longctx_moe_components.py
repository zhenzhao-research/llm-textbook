"""B1.4 组件测试：Scaling Laws、长上下文/RoPE、MoE 路由。"""

from __future__ import annotations

import math
from pathlib import Path

import pytest
import torch

from llmbook.config import GPTConfig
from llmbook.nn.gpt import MiniGPT
from llmbook.nn.longctx import interpolate_pos, needle_eval, rope_apply
from llmbook.nn.moe import MoELayer, capacity_mask, load_balance_loss, route
from llmbook.nn.rope import apply_rope
from llmbook.perf.scaling import (
    bootstrap_band,
    bootstrap_fit,
    compute_allocation,
    fit_powerlaw,
    load_points,
    load_published_coefficients,
    predict_loss,
)

ROOT = Path(__file__).resolve().parents[1]


# ---------------- 2.7 Scaling Laws ----------------
def test_scaling_csv_provenance_and_loader():
    path = ROOT / "data" / "scaling_points_chinchilla.csv"
    header = path.read_text(encoding="utf-8").splitlines()[0].split(",")
    for col in ("source", "source_url", "figure", "model_params", "training_tokens", "loss"):
        assert col in header
    pts = load_points(path)
    assert len(pts) == 244
    assert min(n for n, d, loss in pts) > 0 and min(d for n, d, loss in pts) > 0
    assert 2.0 < min(loss for n, d, loss in pts) < max(loss for n, d, loss in pts) < 5.0
    coefs = load_published_coefficients(ROOT / "data" / "scaling_published_coefficients.csv")
    assert any(c["source"] == "Kaplan2020" for c in coefs)
    assert any(c["source"] == "Hoffmann2022" and c["quantity"] == "alpha" for c in coefs)


def test_scaling_loader_rejects_bad_rows(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("model_params,training_tokens,loss\n1,2,3\n-1,2,3\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_points(bad)
    with pytest.raises(FileNotFoundError):
        load_points(tmp_path / "missing.csv")


def test_fit_powerlaw_recovers_exact_synthetic_surface():
    true = {"l_inf": 1.5, "A": 300.0, "B": 200.0, "alpha": 0.4, "beta": 0.3}
    points = []
    for i in range(14):
        n = 10 ** (8 + 0.25 * i)
        # 让 N 与 D 不共线：若 D 只随 N 单调共变，两个幂律项在有限尺度上不可辨识，
        # 不同 BLAS 内核可能收敛到同样拟合优度但指数不同的解。
        d = 10 ** (9 + 0.27 * (i % 5) + 0.11 * (i // 5))
        points.append((n, d, predict_loss(n, d, true)))
    fit = fit_powerlaw(points, 1.5)
    assert fit["converged"] is True
    assert fit["alpha"] == pytest.approx(0.4, rel=1e-4, abs=1e-4)
    assert fit["beta"] == pytest.approx(0.3, rel=1e-4, abs=1e-4)
    assert fit["A"] == pytest.approx(300.0, rel=1e-3)
    assert fit["B"] == pytest.approx(200.0, rel=1e-3)
    assert fit["mape"] < 1e-6
    with pytest.raises(ValueError):
        fit_powerlaw(points, 10.0)  # l_inf >= min loss


def test_compute_allocation_identity_and_local_optimality():
    fit = {"l_inf": 1.5, "A": 300.0, "B": 200.0, "alpha": 0.4, "beta": 0.3}
    for budget in (1e19, 1e21, 1e23):
        a = compute_allocation(budget, fit)
        assert 6.0 * a["params"] * a["tokens"] == pytest.approx(budget, rel=1e-10)
        assert a["predicted_loss"] == pytest.approx(predict_loss(a["params"], a["tokens"], fit))
        l_left = predict_loss(a["params"] * 0.5, budget / (6.0 * a["params"] * 0.5), fit)
        l_right = predict_loss(a["params"] * 2.0, budget / (6.0 * a["params"] * 2.0), fit)
        assert a["predicted_loss"] <= l_left + 1e-12
        assert a["predicted_loss"] <= l_right + 1e-12
        assert a["exponents"]["params_on_compute"] + a["exponents"]["tokens_on_compute"] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        compute_allocation(0.0, fit)


def test_bootstrap_returns_ci_and_band():
    pts = load_points(ROOT / "data" / "scaling_points_chinchilla.csv")
    used = [p for p in pts if 1.0 <= p[1] / p[0] <= 100.0]
    boot = bootstrap_fit(used, 1.69, n_boot=4, seed=0)
    assert boot["n_success"] >= 2
    assert all(k in boot["ci"] for k in ("A", "B", "alpha", "beta"))
    assert boot["l_inf"] == 1.69
    band = bootstrap_band(boot, 1e9, 2e10)
    assert band["n"] == boot["n_success"]
    assert band["p05"] <= band["p50"] <= band["p95"]


# ---------------- 2.8 长上下文与 RoPE ----------------
def test_rope_apply_pi_and_ntk_properties():
    torch.manual_seed(0)
    x = torch.randn(1, 5, 2, 8)
    pos = torch.arange(5, dtype=torch.float32)
    y_pi = rope_apply(x, pos, factor=2.0)
    ref = apply_rope(x, positions=pos / 2.0)
    assert torch.allclose(y_pi, ref, atol=1e-6)
    assert torch.allclose(y_pi.norm(dim=-1), x.norm(dim=-1), atol=1e-5)
    d_h = 8
    base_eff = 10000.0 * 2.0 ** (d_h / (d_h - 2))
    y_ntk = rope_apply(x, pos, factor=2.0, mode="ntk")
    assert torch.allclose(y_ntk, apply_rope(x, positions=pos, base=base_eff), atol=1e-5)
    # 相对位置平移不变：同一向量在 10/13 与 100/103 的内积相同
    x2 = torch.randn(1, 2, 2, 8)
    a = rope_apply(x2, torch.tensor([10.0, 13.0]), factor=2.0)
    b = rope_apply(x2, torch.tensor([100.0, 103.0]), factor=2.0)
    dot = lambda t: (t[:, 0].reshape(-1) * t[:, 1].reshape(-1)).sum()
    assert float(dot(a)) == pytest.approx(float(dot(b)), abs=1e-5)
    with pytest.raises(ValueError):
        rope_apply(x, pos, factor=0.0)
    with pytest.raises(ValueError):
        rope_apply(x, pos[:3], factor=1.0)


def test_interpolate_pos_endpoints_monotone_and_errors():
    out = interpolate_pos(torch.arange(9, dtype=torch.float32), 64, 512)
    assert torch.allclose(out, torch.arange(9, dtype=torch.float32) * 0.125)
    out2 = interpolate_pos([0, 256, 511], 64, 512)
    assert float(out2[0]) == 0.0 and float(out2[1]) == 32.0 and float(out2[2]) == pytest.approx(63.875)
    assert torch.all(out2[1:] > out2[:-1])
    with pytest.raises(ValueError):
        interpolate_pos([0.0], 0, 10)
    with pytest.raises(ValueError):
        interpolate_pos([0.0], 10, -1)


def test_needle_eval_inserts_at_positions_and_scores():
    hay = " ".join(f"sentence{i} filler words here." for i in range(20))
    needle = "the secret code is 7."
    res = needle_eval(
        hay, needle, [0.05, 0.5, 0.95],
        query=" what is the secret code?",
        predict=lambda p: "7" if "secret code is 7" in p else "0",
        target="7",
    )
    assert res["n"] == 3
    assert [i["relative_pos"] for i in res["instances"]] == [0.05, 0.5, 0.95]
    assert res["mean_accuracy"] == 1.0
    assert all("secret code is 7" in inst["prompt"] for inst in res["instances"])
    idxs = [inst["insert_index"] for inst in res["instances"]]
    assert idxs == sorted(idxs) and len(set(idxs)) == 3
    assert hay.count("secret code") == 0  # 不修改原文本
    bare = needle_eval(hay, needle, [0.5])
    assert "mean_accuracy" not in bare and bare["n"] == 1
    with pytest.raises(ValueError):
        needle_eval(hay, needle, [1.2])


def test_minigpt_accepts_explicit_and_scaled_positions():
    torch.manual_seed(0)
    cfg = GPTConfig(vocab_size=32, n_layer=1, d_model=16, n_head=2, d_ff=32, max_seq_len=32)
    model = MiniGPT(cfg).eval()
    ids = torch.randint(0, 32, (2, 8))
    with torch.no_grad():
        default = model(ids)
        explicit = model(ids, positions=torch.arange(8, dtype=torch.float32))
        scaled = model(ids, positions=interpolate_pos(torch.arange(8), 8, 16))
    assert torch.allclose(default, explicit, atol=1e-6)
    assert not torch.allclose(default, scaled, atol=1e-4)
    with pytest.raises(ValueError):
        model(ids, positions=torch.arange(7, dtype=torch.float32))


# ---------------- 3.1 MoE ----------------
def test_route_selects_topk_and_renormalizes_only_selected():
    logits = torch.tensor([[1.0, 2.0, 3.0, 4.0], [0.0, 0.0, 0.0, 0.0]])
    idx, weight, mask = route(logits, 2)
    assert idx.tolist() == [[3, 2], [0, 1]] or idx[0].tolist() == [3, 2]
    assert torch.allclose(weight[0], torch.softmax(torch.tensor([4.0, 3.0]), dim=-1), atol=1e-6)
    assert torch.allclose(weight.sum(dim=-1), torch.ones(2), atol=1e-6)
    assert mask.sum(dim=-1).tolist() == [2, 2]
    full_slice = torch.softmax(logits, dim=-1).gather(1, idx)
    assert not torch.allclose(weight[0], full_slice[0], atol=1e-4)
    with pytest.raises(ValueError):
        route(logits, 5)
    with pytest.raises(ValueError):
        route(logits, 0)


def test_capacity_mask_is_per_expert_deterministic():
    idx = torch.tensor([[0], [0], [1], [0], [1], [2]])
    acc = capacity_mask(idx, 3, 2)
    assert acc.tolist() == [[True], [True], [True], [False], [True], [True]]
    assert torch.equal(capacity_mask(idx, 3, None), torch.ones_like(idx, dtype=torch.bool))
    assert int(capacity_mask(idx, 3, 0).sum()) == 0
    with pytest.raises(ValueError):
        capacity_mask(idx, 3, -1)


def test_load_balance_loss_uniform_and_collapsed():
    probs = torch.full((8, 4), 0.25)
    idx = torch.tensor([[0], [1], [2], [3]] * 2)
    assert float(load_balance_loss(probs, idx, 4).item()) == pytest.approx(1.0)
    collapsed = torch.zeros((8, 4))
    collapsed[:, 0] = 1.0
    idx0 = torch.zeros((8, 1), dtype=torch.long)
    assert float(load_balance_loss(collapsed, idx0, 4).item()) == pytest.approx(4.0)


def test_moe_layer_forward_stats_params_and_gradients():
    torch.manual_seed(1)
    layer = MoELayer(num_experts=4, top_k=2, d_model=8, ffn_dim=16)
    x = torch.randn(2, 5, 8, requires_grad=True)
    out, s = layer(x, capacity_factor=1.0)
    assert out.shape == x.shape and torch.isfinite(out).all()
    assert s["active_params"] == 8 * 4 + 2 * 3 * 8 * 16
    assert s["total_params"] == 8 * 4 + 4 * 3 * 8 * 16
    assert s["active_params"] < s["total_params"]
    assert s["experts_used"] <= 4 and len(s["utilization"]) == 4
    assert s["route_weight_row_sum_max_abs_dev"] < 1e-5
    assert s["kept_assignments"] + s["dropped_assignments"] == 2 * 5 * 2
    loss = out.square().mean() + 0.1 * layer.last_aux_loss
    loss.backward()
    assert layer.router.weight.grad is not None and layer.router.weight.grad.abs().sum() > 0
    assert any(p.grad is not None and p.grad.abs().sum() > 0 for p in layer.experts.parameters())
    with pytest.raises(ValueError):
        MoELayer(num_experts=4, top_k=5, d_model=8, ffn_dim=16)
    with pytest.raises(ValueError):
        layer(torch.randn(2, 5, 7))


def test_moe_capacity_truncation_drops_and_stats_consistent():
    torch.manual_seed(2)
    layer = MoELayer(num_experts=4, top_k=1, d_model=8, ffn_dim=16)
    with torch.no_grad():
        layer.router.weight.zero_()
        layer.router.weight[0].fill_(0.5)
    x = torch.ones(4, 8)
    out, s = layer(x, capacity_factor=0.5)
    # N=4,k=1,E=4 -> capacity=ceil(0.5*4*1/4)=1
    assert s["capacity"] == 1
    assert s["kept_assignments"] == 1
    assert s["dropped_assignments"] == 3
    assert s["overflow_tokens"] == 3
    assert s["experts_used"] <= 4
    assert abs(sum(s["tokens_per_expert_raw"]) - 4.0) < 1e-6
    assert abs(sum(s["tokens_per_expert_kept"]) - 1.0) < 1e-6
    assert out.shape == (4, 8) and torch.isfinite(out).all()


def test_moe_full_balance_loss_differentiable_and_capacity_none():
    layer = MoELayer(num_experts=4, top_k=2, d_model=8, ffn_dim=16, capacity_factor=None)
    x = torch.randn(6, 8, requires_grad=True)
    out, s = layer(x)
    assert s["capacity"] is None and s["dropped_assignments"] == 0
    (out.square().mean() + layer.last_aux_loss).backward()
    assert x.grad is not None and x.grad.abs().sum() > 0
    assert 0.0 < s["entropy"] <= 1.0 + 1e-9