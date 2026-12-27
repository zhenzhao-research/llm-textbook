"""B1.6 组件测试：蒸馏/剪枝（3.5）、roofline/显存（3.6）与卷 3 项目输出。"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
import torch
import torch.nn.functional as F

from llmbook.config import GPTConfig, param_count
from llmbook.nn.distill import (
    PrunedRotaryMultiHeadAttention,
    count_parameters,
    distill_loss,
    prune_ffn_channels,
    prune_heads,
)
from llmbook.nn.gpt import MiniGPT
from llmbook.perf.memory import activation_bytes, count_io, kv_bytes, weight_bytes
from llmbook.perf.roofline import (
    decode_step_estimate,
    estimate_intensity,
    roofline_bound,
    training_step_estimate,
)

ROOT = Path(__file__).resolve().parents[1]


def _small_cfg(**kw):
    base = dict(vocab_size=32, n_layer=2, d_model=16, n_head=4, d_ff=32, max_seq_len=32)
    base.update(kw)
    return GPTConfig(**base)


# ---------------- 3.5 distill / prune ----------------
def test_distill_loss_analytic_ce_only_and_kl_only():
    torch.manual_seed(0)
    s = torch.randn(2, 3, 5, requires_grad=True)
    t = torch.randn(2, 3, 5)
    labels = torch.tensor([[0, 1, 2], [3, 4, 0]])
    ce = F.cross_entropy(s.reshape(-1, 5), labels.reshape(-1))
    assert float(distill_loss(s, t, labels, T=2.0, alpha=1.0).detach()) == pytest.approx(float(ce.detach()))
    kl_a0 = distill_loss(s, t, labels, T=2.0, alpha=0.0)
    mid = distill_loss(s, t, labels, T=2.0, alpha=0.5)
    assert torch.allclose(kl_a0.detach(), ((mid.detach() - 0.5 * ce.detach()) / 0.5), atol=1e-6)
    # student==teacher 时 KL 项为 0
    assert float(distill_loss(s, s.detach(), labels, T=2.0, alpha=0.0).detach()) == pytest.approx(0.0, abs=1e-7)
    # 手工 KL(student||teacher) 验证方向与 T^2 缩放
    T = 2.0
    slp = F.log_softmax(s.detach() / T, dim=-1)
    tlp = F.log_softmax(t / T, dim=-1)
    kl = (slp.exp() * (slp - tlp)).sum(dim=-1).mean()
    assert float(distill_loss(s, t, labels, T=T, alpha=0.0).detach()) == pytest.approx(float((T * T * kl).detach()))
    loss = distill_loss(s, t, labels, T=T, alpha=0.5)
    loss.backward()
    assert s.grad is not None and torch.isfinite(s.grad).all() and s.grad.abs().sum() > 0
    assert t.grad is None


def test_distill_loss_ignored_labels_and_invalid_inputs():
    torch.manual_seed(1)
    s = torch.randn(1, 2, 4, requires_grad=True)
    t = torch.randn(1, 2, 4)
    ignored = torch.full((1, 2), -100, dtype=torch.long)
    assert float(distill_loss(s, t, ignored, T=1.0, alpha=1.0).detach()) == pytest.approx(0.0)
    # labels 全 -100 只忽略 CE，KL 项仍统计；alpha=0 时只余 KL
    kl_only = distill_loss(s, t, ignored, T=2.0, alpha=0.0)
    assert float(kl_only.detach()) > 0 and torch.isfinite(kl_only.detach())
    for kw in ({"T": 0.0}, {"T": -1.0}, {"T": True}, {"alpha": -0.1}, {"alpha": 1.1}, {"alpha": True}):
        with pytest.raises(ValueError):
            distill_loss(s, t, torch.zeros(1, 2, dtype=torch.long), **kw)
    with pytest.raises(ValueError):
        distill_loss(s, torch.randn(1, 2, 3), torch.zeros(1, 2, dtype=torch.long))
    with pytest.raises(ValueError):
        distill_loss(s, t, torch.zeros(1, 3, dtype=torch.long))
    with pytest.raises(ValueError):
        distill_loss(s[0], t[0], torch.zeros(2, dtype=torch.long))


def test_prune_heads_dimensions_parameters_and_forward():
    torch.manual_seed(2)
    model = MiniGPT(_small_cfg()).eval()
    before = count_parameters(model)
    # count_parameters 计入每个 block 的两个 RMSNorm 权重（2*d*L），而 param_count 按 1.5 口径只计最终 norm
    assert before == param_count(model.cfg) + 2 * 2 * 16
    x = torch.randint(0, 32, (2, 8))
    with torch.no_grad():
        ref_shape = model(x).shape
    stat = prune_heads(model, 0.25, criterion="magnitude")
    # h=4 -> 剪 1 头，保留 3 头；每层移除 3*d_h*d + d*d_h = 4*4*16 = 256 参数
    assert [l["heads_after"] for l in stat["layers"]] == [3, 3]
    assert all(l["heads_before"] == 4 for l in stat["layers"])
    assert all(len(l["kept_heads"]) == 3 and len(l["pruned_heads"]) == 1 for l in stat["layers"])
    assert stat["params_after"] == stat["params_before"] - 512
    assert count_parameters(model) == stat["params_after"]
    assert model.cfg.n_head == 4  # cfg 不变，实际头数看 attn
    assert all(block.attn.n_heads == 3 for block in model.blocks)
    with torch.no_grad():
        out = model(x)
    assert out.shape == ref_shape and torch.isfinite(out).all()
    # ratio=0 不改变参数，且仍可用
    cfg2 = _small_cfg()
    m2 = MiniGPT(cfg2).eval()
    p2 = count_parameters(m2)
    stat0 = prune_heads(m2, 0.0)
    assert stat0["params_after"] == p2 and all(l["kept_heads"] == [0, 1, 2, 3] for l in stat0["layers"])
    # ratio 接近 1 至少保留 1 个头
    stat_hi = prune_heads(m2, 0.999)
    assert all(l["heads_after"] == 1 for l in stat_hi["layers"])


def test_prune_heads_and_ffn_errors_and_ffn_dims():
    torch.manual_seed(3)
    model = MiniGPT(_small_cfg()).eval()
    before = count_parameters(model)
    stat = prune_ffn_channels(model, 0.25)
    # d_ff=32 -> 24；每层移除 8 通道 × (3*d)=8*48=384；2 层 768
    assert [l["channels_after"] for l in stat["layers"]] == [24, 24]
    assert stat["params_after"] == before - 768
    assert count_parameters(model) == stat["params_after"]
    assert all(block.ffn.w_gate.out_features == 24 for block in model.blocks)
    assert all(block.ffn.w_up.out_features == 24 for block in model.blocks)
    assert all(block.ffn.w_down.in_features == 24 for block in model.blocks)
    with torch.no_grad():
        assert torch.isfinite(model(torch.randint(0, 32, (1, 8)))).all()
    # ratio=0 保持参数不变
    cfg2 = _small_cfg()
    m2 = MiniGPT(cfg2).eval()
    p2 = count_parameters(m2)
    assert prune_ffn_channels(m2, 0.0)["params_after"] == p2
    assert all(l["channels_before"] == 32 and l["channels_after"] >= 1 for l in prune_ffn_channels(m2, 0.999)["layers"])
    # 不支持非 RoPE 注意力 / 非 SwiGLU FFN
    with pytest.raises(ValueError):
        prune_heads(MiniGPT(_small_cfg(), use_rope=False), 0.25)
    with pytest.raises(TypeError):
        prune_ffn_channels(MiniGPT(_small_cfg(), ffn="standard"), 0.25)
    for bad in (-0.1, 1.0, 1.2, True):
        with pytest.raises(ValueError):
            prune_heads(model, bad)
        with pytest.raises(ValueError):
            prune_ffn_channels(model, bad)
    with pytest.raises(ValueError):
        prune_heads(model, 0.25, criterion="foo")
    with pytest.raises(ValueError):
        prune_ffn_channels(model, 0.25, criterion="foo")
    with pytest.raises(TypeError):
        prune_heads(object(), 0.25)
    with pytest.raises(TypeError):
        prune_ffn_channels(object(), 0.25)


def test_pruned_attention_factory_validates_keep_heads():
    attn = MiniGPT(_small_cfg()).blocks[0].attn
    kept = PrunedRotaryMultiHeadAttention.from_attention(attn, [0, 2])
    assert kept.n_heads == 2 and kept.q_dim == 8 and kept.d_head == 4
    assert tuple(kept.W_q.weight.shape) == (8, 16)
    assert tuple(kept.W_o.weight.shape) == (16, 8)
    for bad in ([], [0, 0], [4], [-1], [1.5]):
        with pytest.raises(ValueError):
            PrunedRotaryMultiHeadAttention.from_attention(attn, bad)


# ---------------- 3.6 roofline / memory ----------------
def test_estimate_intensity_and_roofline_bound_sides():
    assert estimate_intensity(100.0, 25.0) == 4.0
    for args in ((-1.0, 10.0), (1.0, 0.0), (1.0, -2.0), (float("nan"), 1.0), (1.0, float("inf"))):
        with pytest.raises(ValueError):
            estimate_intensity(*args)
    peak, bw = 300.0e12, 3.0e12
    ridge = peak / bw
    assert ridge == pytest.approx(100.0)
    below = roofline_bound(50.0, peak, bw)
    assert below["ridge_point"] == pytest.approx(100.0)
    assert below["bound"] == "memory"
    assert below["attainable_flops"] == pytest.approx(bw * 50.0)
    assert below["attainable_mfu"] == pytest.approx(0.5)
    above = roofline_bound(500.0, peak, bw)
    assert above["bound"] == "compute" and above["attainable_flops"] == peak
    assert above["attainable_mfu"] == pytest.approx(1.0)
    at = roofline_bound(ridge, peak, bw)
    assert at["bound"] == "compute" and at["attainable_mfu"] == pytest.approx(1.0)
    for args in ((-1.0, 1.0, 1.0), (1.0, 0.0, 1.0), (1.0, 1.0, 0.0)):
        with pytest.raises(ValueError):
            roofline_bound(*args)


def test_memory_closed_forms_and_validation():
    assert weight_bytes(1_000_000, 2) == 2_000_000
    assert weight_bytes(1_000_000, 1) == 1_000_000
    with pytest.raises(ValueError):
        weight_bytes(0, 2)
    with pytest.raises(ValueError):
        weight_bytes(10, 0)
    a = activation_bytes(2, 1, 16, 32, 64, 4)
    expected_elems = 2 * (1 * 16 * (8 * 32 + 4 * 64) + 1 * 4 * 16 * 16) + 2 * 1 * 16 * 32
    assert a["elements"] == pytest.approx(expected_elems)
    assert a["bytes"] == int(round(expected_elems * 2))
    a_rec = activation_bytes(2, 1, 16, 32, 64, 4, recompute=True)
    assert a_rec["elements"] == pytest.approx(expected_elems * 0.25)
    assert a_rec["bytes"] == int(round(expected_elems * 0.25 * 2))
    kv = kv_bytes(2, 4, 8, 16, 1, 2)
    assert kv["bytes"] == 2 * 1 * 2 * 16 * 4 * 8 * 2
    with pytest.raises(ValueError):
        activation_bytes(0, 1, 16, 32, 64, 4)
    with pytest.raises(ValueError):
        kv_bytes(2, 4, 8, 0, 1, 2)
    io = count_io(16, 4, seq_len=64, n_heads=4, d_head=16, dtype_bytes=4)
    q = 64 * 4 * 16 * 4
    assert io["io_bytes_naive"] == 4 * q + 4 * 4 * 64 * 64 * 4
    assert io["io_bytes_tiled"] == q + 4 * (2 * q) + q
    with pytest.raises(ValueError):
        count_io(16, 4, seq_len=65)


def test_training_and_decode_step_estimates_closed_form():
    cfg = _small_cfg(vocab_size=32, n_layer=2, d_model=16, n_head=4, d_ff=32)
    P = param_count(cfg)
    peak, bw = 1.0e12, 100.0e9
    tr = training_step_estimate(cfg, batch_size=2, seq_len=8, dtype_bytes=2, peak_flops=peak, bw=bw)
    fwd = 2 * (2 * P * 8 + 4 * 2 * 8 * 8 * 16)
    assert tr["train_flops"] == pytest.approx(3.0 * fwd)
    w_bytes = P * 2
    act = activation_bytes(2, 2, 8, 16, 32, 4, bytes_per_element=2)
    assert tr["bytes_moved"] == w_bytes + act["bytes"]
    assert tr["ai"] == pytest.approx(tr["train_flops"] / tr["bytes_moved"])
    assert tr["est_time_s"] == max(tr["train_flops"] / peak, tr["bytes_moved"] / bw)
    assert tr["compute_time_s"] == tr["train_flops"] / peak
    assert tr["memory_time_s"] == tr["bytes_moved"] / bw
    assert tr["bound"] == ("compute" if tr["ai"] >= peak / bw else "memory")
    assert tr["mfu"] == pytest.approx(min(1.0, tr["ai"] / (peak / bw)))
    de = decode_step_estimate(cfg, batch_size=2, context_len=8, dtype_bytes=2, peak_flops=peak, bw=bw)
    assert de["decode_flops"] == 2 * P * 2
    assert de["mem_weights_bytes"] == P * 2
    assert de["mem_kv_bytes"] == 2 * 2 * 2 * 8 * 4 * (16 // 4) * 2
    assert de["bytes_moved"] == de["mem_weights_bytes"] + de["mem_kv_bytes"]
    assert de["ai"] == pytest.approx(de["decode_flops"] / de["bytes_moved"])
    assert de["est_time_s"] == max(de["decode_flops"] / peak, de["bytes_moved"] / bw)
    for fn, kwargs in (
        (training_step_estimate, dict(batch_size=0, seq_len=8)),
        (training_step_estimate, dict(batch_size=2, seq_len=0)),
        (training_step_estimate, dict(batch_size=2, seq_len=8, dtype_bytes=0)),
        (decode_step_estimate, dict(batch_size=0, context_len=8)),
        (decode_step_estimate, dict(batch_size=2, context_len=0)),
    ):
        with pytest.raises(ValueError):
            fn(cfg, peak_flops=peak, bw=bw, **kwargs)


# ---------------- 卷 3 项目 ----------------
def test_vol3_project_outputs_report_and_assertions():
    proj = ROOT / "projects" / "v03_7b_design"
    data = json.loads((proj / "results.json").read_text(encoding="utf-8"))
    assert data["project"] == "vol03_7b_design" and data["seed"] == 42
    assert data["runtime_sec"] > 0 and data["runtime_sec"] < 60
    assert len(data["assertions"]) == 9 and all(a["passed"] for a in data["assertions"])
    assert (proj / "figure.svg").stat().st_size > 1000
    assert (proj / "REPORT.md").is_file() and (proj / "REVIEW.md").is_file()
    m = data["model"]
    assert 6.5e9 <= m["params"] <= 7.5e9 and m["params"] == 7_110_397_952
    assert m["weights_fp16_gb"] == pytest.approx(14.2208)
    tr = data["training"]
    assert tr["micro_step"]["bound"] == "compute"
    assert tr["micro_step"]["ai"] > data["reference_hardware"]["ridge_point"]
    assert tr["micro_step"]["mfu"] == pytest.approx(1.0)
    assert tr["days_on_cluster_at_40pct_mfu"] == pytest.approx(4.4473, rel=1e-3)
    assert tr["days_on_cluster_at_40pct_mfu"] < tr["days_on_cluster_at_35pct_mfu"]
    assert len(tr["token_scenarios"]) == 3
    assert tr["token_scenarios"][0]["days_on_1024_gpus_at_40pct_mfu"] < tr["token_scenarios"][1]["days_on_1024_gpus_at_40pct_mfu"]
    mem = data["memory"]
    assert mem["unsharded_recomp_gb"] > 80.0
    assert mem["fsdp_total_per_gpu_recompute_gb"] < 80.0
    assert mem["fsdp_total_per_gpu_flash_recompute_gb"] < mem["fsdp_total_per_gpu_recompute_gb"]
    inf = data["inference"]
    v = inf["variants_8k"]
    assert v["mha"]["kv_per_sequence_gb"] == pytest.approx(4.295, abs=0.002)
    assert v["gqa_g4"]["kv_reduction_vs_mha"] == pytest.approx(8.0)
    assert v["mla_r512"]["kv_reduction_vs_mha"] == pytest.approx(16.0)
    assert v["mha"]["max_batch_fit_80gb"] < 64 <= v["gqa_g4"]["max_batch_fit_80gb"]
    for layout, rows in inf["batch_curves"].items():
        assert [r["batch"] for r in rows] == [1, 16, 64]
        assert all(r["bound"] == "memory" for r in rows), layout
        assert rows[0]["est_time_s"] < rows[1]["est_time_s"] < rows[2]["est_time_s"]
    gqa = inf["batch_curves"]["gqa_g4"]
    assert gqa[0]["est_time_s"] < inf["batch_curves"]["mha"][0]["est_time_s"]
    assert gqa[2]["est_time_s"] < inf["batch_curves"]["mha"][2]["est_time_s"]
    assert inf["batch_curves"]["mla_r512"][2]["est_time_s"] < gqa[2]["est_time_s"]
    # decode 与 3.6 同口径的一致性（B=1, context=8192, MHA）
    check = inf["decode_step_estimate_check_b1_8k"]
    assert check["ai"] == pytest.approx(inf["batch_curves"]["mha"][0]["ai"])
    assert check["est_time_s"] == pytest.approx(inf["batch_curves"]["mha"][0]["est_time_s"])
    # 报告与复核记录应包含关键结论与边界声明
    report = (proj / "REPORT.md").read_text(encoding="utf-8")
    review = (proj / "REVIEW.md").read_text(encoding="utf-8")
    for token in ("GQA-g4", "MLA-r512", "4.45 天", "memory-bound", "不是本机实测"):
        assert token in report
    assert "95/100" in review and "不是独立第三方评审" in review
