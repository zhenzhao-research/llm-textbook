"""B1.5 组件测试：注意力变体（3.2）、分块注意力与 IO（3.3）、量化（3.4）。"""

from __future__ import annotations

import math

import pytest
import torch

from llmbook.nn.attention import MultiHeadAttention, scaled_dot_product_attention, tiled_attention
from llmbook.nn.mla import GroupedQueryAttention, MLAAttention, gqa_kv_bytes, mha_kv_bytes
from llmbook.nn.quant import dequantize_tensor, gptq_quantize, quantize_tensor
from llmbook.perf.memory import count_io


# ---------------- 3.2 MQA / GQA / MLA ----------------
def test_gqa_kv_meta_and_forward_shapes():
    torch.manual_seed(0)
    layer = GroupedQueryAttention(32, 4, n_kv_heads=2).eval()
    assert layer.group_size == 2
    assert tuple(layer.W_q.weight.shape) == (32, 32)
    assert tuple(layer.W_k.weight.shape) == (16, 32)
    assert tuple(layer.W_v.weight.shape) == (16, 32)
    x = torch.randn(2, 5, 32)
    out = layer(x)
    assert out.shape == x.shape and torch.isfinite(out).all()
    meta = layer.kv_meta(batch=2, seq_len=5, bytes_per_element=2)
    assert meta["scheme"] == "gqa" and meta["kv_dim_per_token"] == 16
    assert meta["kv_elements"] == 2 * 2 * 5 * 16
    assert meta["kv_bytes"] == 2 * 2 * 5 * 16 * 2
    mqa = GroupedQueryAttention(32, 4, n_kv_heads=1)
    assert mqa.kv_meta(1, 3, 2)["scheme"] == "mqa"
    assert mqa.kv_meta(1, 3, 2)["kv_bytes"] == 2 * 1 * 3 * 8 * 2


def test_gqa_from_mha_averages_groups_and_preserves_q_o():
    torch.manual_seed(1)
    mha = MultiHeadAttention(32, 4, dropout=0.0).eval()
    gqa = GroupedQueryAttention.from_mha(mha, n_kv_heads=2).eval()
    assert torch.allclose(gqa.W_q.weight, mha.W_q.weight)
    assert torch.allclose(gqa.W_o.weight, mha.W_o.weight)
    h, dh, d = 4, 8, 32
    expected_k = mha.W_k.weight.detach().reshape(2, 2, dh, d).mean(dim=1).reshape(2 * dh, d)
    expected_v = mha.W_v.weight.detach().reshape(2, 2, dh, d).mean(dim=1).reshape(2 * dh, d)
    assert torch.allclose(gqa.W_k.weight, expected_k)
    assert torch.allclose(gqa.W_v.weight, expected_v)
    x = torch.randn(2, 6, 32)
    with torch.no_grad():
        assert gqa(x).shape == x.shape
    same = GroupedQueryAttention.from_mha(mha, n_kv_heads=4)
    assert torch.allclose(same.W_k.weight, mha.W_k.weight)


def test_gqa_invalid_inputs_rejected():
    with pytest.raises(ValueError):
        GroupedQueryAttention(32, 4, n_kv_heads=3)  # 4 % 3 != 0
    with pytest.raises(ValueError):
        GroupedQueryAttention(32, 4, n_kv_heads=0)
    with pytest.raises(ValueError):
        GroupedQueryAttention(32, 5)  # d_model % n_heads != 0
    layer = GroupedQueryAttention(32, 4, n_kv_heads=2)
    with pytest.raises(ValueError):
        layer(torch.randn(2, 3, 16))
    with pytest.raises(ValueError):
        layer.kv_meta(0, 3, 2)
    with pytest.raises(TypeError):
        GroupedQueryAttention.from_mha(object(), 2)


def test_mla_full_rank_reconstructs_mha_and_meta():
    torch.manual_seed(2)
    mha = MultiHeadAttention(16, 2, dropout=0.0).eval()
    mla = MLAAttention.from_mha(mha, kv_rank=16).eval()
    assert mla.kv_rank == 16 and mla.d_head == 8
    x = torch.randn(2, 5, 16)
    with torch.no_grad():
        ref = mha(x)
        out_eval, meta = mla(x)
    assert out_eval.shape == x.shape
    assert torch.allclose(out_eval, ref, atol=1e-5)
    out = mla(x)[0]
    loss = out.square().mean()
    loss.backward()
    assert mla.W_dkv.weight.grad is not None
    assert meta["scheme"] == "mla" and meta["kv_elements_per_token"] == 16
    assert meta["kv_elements"] == 2 * 5 * 16
    assert meta["kv_bytes"] == 2 * 5 * 16 * 2
    # 低秩时缓存字节随 rank 线性缩小，输出仍为原形状
    low = MLAAttention(16, 2, kv_rank=4).eval()
    out_low, meta_low = low(x)
    assert out_low.shape == x.shape and torch.isfinite(out_low).all()
    assert meta_low["kv_bytes"] == 2 * 5 * 4 * 2
    with pytest.raises(ValueError):
        MLAAttention(16, 2, kv_rank=0)
    with pytest.raises(ValueError):
        MLAAttention(16, 2, kv_rank=17)
    with pytest.raises(ValueError):
        low(torch.randn(2, 5, 8))
    with pytest.raises(ValueError):
        mla.kv_meta(2, 0, 2)


def test_kv_byte_helpers_exact_and_validation():
    assert mha_kv_bytes(64, 2, 10, 2) == 2 * 2 * 10 * 64 * 2
    assert gqa_kv_bytes(64, 8, 2, 2, 10, 2) == 2 * 2 * 10 * (2 * 8) * 2
    assert gqa_kv_bytes(64, 8, 8, 2, 10, 2) == mha_kv_bytes(64, 2, 10, 2)
    assert gqa_kv_bytes(64, 8, 1, 1, 4, 2) == mha_kv_bytes(64, 1, 4, 2) // 8
    for bad in (0, -1, 1.5):
        with pytest.raises(ValueError):
            mha_kv_bytes(64, 2, 10, bad)
    with pytest.raises(ValueError):
        gqa_kv_bytes(64, 8, 3, 2, 10, 2)


# ---------------- 3.3 tiled attention / IO ----------------
def _naive_causal_attention(q, k, v):
    scores = (q @ k.transpose(-2, -1)) / math.sqrt(q.shape[-1])
    n_q, n_k = q.shape[-2], k.shape[-2]
    mask = torch.triu(torch.ones(n_q, n_k, dtype=torch.bool), diagonal=1)
    scores = scores.masked_fill(mask, float("-inf"))
    return torch.softmax(scores, dim=-1) @ v


def test_tiled_attention_matches_naive_causal_and_noncausal():
    torch.manual_seed(3)
    q = torch.randn(2, 3, 17, 8)
    k = torch.randn(2, 3, 17, 8)
    v = torch.randn(2, 3, 17, 8)
    ref = _naive_causal_attention(q, k, v)
    out_online = tiled_attention(q, k, v, tile=4, online=True, causal=True)
    out_twopass = tiled_attention(q, k, v, tile=4, online=False, causal=True)
    assert out_online.shape == ref.shape
    assert torch.allclose(out_online, ref, atol=1e-5)
    assert torch.allclose(out_twopass, ref, atol=1e-5)
    assert torch.allclose(out_online, out_twopass, atol=1e-5)
    # 非因果 + q/k 长度不同；tile 大于序列也不报错
    q2, k2, v2 = torch.randn(4, 9, 8), torch.randn(4, 7, 8), torch.randn(4, 7, 6)
    ref2 = torch.softmax((q2 @ k2.transpose(-2, -1)) / math.sqrt(8), dim=-1) @ v2
    out2 = tiled_attention(q2, k2, v2, tile=16, online=True, causal=False)
    assert out2.shape == ref2.shape and torch.allclose(out2, ref2, atol=1e-5)
    # fp64 输入保持 fp64，且全屏蔽块不产生 NaN
    q64 = q.double(); k64 = k.double(); v64 = v.double()
    out64 = tiled_attention(q64, k64, v64, tile=3, online=True, causal=True)
    assert out64.dtype == torch.float64 and torch.isfinite(out64).all()
    ref64 = _naive_causal_attention(q64, k64, v64)
    assert torch.allclose(out64, ref64, atol=1e-10)


def test_tiled_attention_invalid_inputs():
    q = torch.randn(2, 4, 8)
    for bad_tile in (0, -2, 1.5, True):
        with pytest.raises(ValueError):
            tiled_attention(q, q, q, tile=bad_tile)
    with pytest.raises(ValueError):
        tiled_attention(torch.randn(2, 4, 4), torch.randn(2, 4, 8), torch.randn(2, 4, 8), tile=2)
    with pytest.raises(ValueError):
        tiled_attention(torch.randn(2, 4, 8), torch.randn(2, 5, 8), torch.randn(2, 5, 8), tile=2, causal=True)
    with pytest.raises(ValueError):
        tiled_attention(torch.randn(2, 4, 8), torch.randn(2, 4, 4), torch.randn(2, 4, 8), tile=2)
    with pytest.raises(ValueError):
        tiled_attention(torch.randn(4, 8), torch.randn(2, 4, 8), torch.randn(2, 4, 8), tile=2)


def test_count_io_formula_and_validation():
    io = count_io(16, 4, seq_len=64, n_heads=4, d_head=16, dtype_bytes=4)
    q = 64 * 4 * 16 * 4
    assert io["q_bytes"] == q and io["io_bytes_naive"] == 4 * q + 4 * 4 * 64 * 64 * 4
    assert io["io_bytes_tiled"] == q + 4 * (q + q) + q
    assert io["io_reduction_ratio"] == pytest.approx(io["io_bytes_naive"] / io["io_bytes_tiled"])
    # default n_tiles from seq_len and divisibility check
    io2 = count_io(16, 3, seq_len=33, n_heads=1, d_head=4, dtype_bytes=2)
    assert io2["seq_len"] == 33 and io2["n_heads"] == 1
    with pytest.raises(ValueError):
        count_io(16, 5, seq_len=64)
    with pytest.raises(ValueError):
        count_io(0, 4, seq_len=64)
    with pytest.raises(ValueError):
        count_io(16, 4, seq_len=64, dtype_bytes=0)


# ---------------- 3.4 quantization / GPTQ ----------------
def test_quantize_dequantize_hand_computed_2bit():
    x = torch.tensor([0.0, 1.0, 2.0, 3.0])
    q_sym, s_sym, z_sym = quantize_tensor(x, bits=2, group_size=4, sym=True)
    assert q_sym.dtype == torch.int32 and q_sym.shape == x.shape
    assert z_sym.tolist() == [0.0, 0.0, 0.0, 0.0]
    # qmax=1, scale=3 -> [0, 0, 1, 1]
    assert s_sym.tolist() == [3.0] * 4 and q_sym.tolist() == [0, 0, 1, 1]
    deq_sym = dequantize_tensor(q_sym, s_sym, z_sym)
    assert deq_sym.tolist() == [0.0, 0.0, 3.0, 3.0]
    assert float(((deq_sym - x) ** 2).mean()) == pytest.approx((0 + 1 + 1 + 0) / 4)
    q_asym, s_asym, z_asym = quantize_tensor(x, bits=2, group_size=4, sym=False)
    assert s_asym[0].item() == pytest.approx(1.0) and z_asym[0].item() == pytest.approx(0.0)
    assert q_asym.tolist() == [0, 1, 2, 3]
    assert torch.allclose(dequantize_tensor(q_asym, s_asym, z_asym), x)


def test_quantize_arbitrary_leading_dims_padding_and_zero_groups():
    torch.manual_seed(4)
    x = torch.randn(2, 3, 5, 10)
    q, s, z = quantize_tensor(x, bits=4, group_size=4, sym=True)
    assert q.shape == s.shape == z.shape == x.shape and q.dtype == torch.int32
    deq = dequantize_tensor(q, s, z)
    assert deq.shape == x.shape and torch.isfinite(deq).all()
    assert q.abs().max() <= 7  # 4-bit sym qmax
    # 列数 10、组 4 -> 3 组（含 2 列 padding），每组独立广播
    assert s[:, :, :, 0].tolist() == s[:, :, :, 3].tolist()
    assert s[:, :, :, 8].tolist() == s[:, :, :, 9].tolist()
    # 全零组应得到有限 scale=1、zero=0，不产生 NaN
    zx = torch.zeros(2, 4)
    qz, sz, zz = quantize_tensor(zx, bits=4, group_size=2, sym=False)
    assert torch.isfinite(sz).all() and torch.allclose(sz, torch.ones_like(sz))
    assert torch.allclose(dequantize_tensor(qz, sz, zz), zx)
    # 1D 输入与 group_size=None（整行一组）
    one = torch.randn(7)
    q1, s1, z1 = quantize_tensor(one, bits=8, group_size=None, sym=False)
    assert q1.shape == one.shape and s1.unique().numel() == 1
    assert torch.allclose(dequantize_tensor(q1, s1, z1), one, atol=0.01)


def test_quantize_validation_and_dequantize_shape():
    x = torch.randn(2, 8)
    for bad_bits in (1, 17, 0, 4.5, True):
        with pytest.raises(ValueError):
            quantize_tensor(x, bits=bad_bits)
    for bad_gs in (0, -1, 2.5, True):
        with pytest.raises(ValueError):
            quantize_tensor(x, bits=4, group_size=bad_gs)
    with pytest.raises(ValueError):
        quantize_tensor(torch.tensor([1.0, float("nan")]), bits=4)
    with pytest.raises(ValueError):
        quantize_tensor(torch.tensor(1.0), bits=4)
    with pytest.raises(ValueError):
        quantize_tensor(torch.empty(0, 4), bits=4)
    q, s, z = quantize_tensor(x, bits=4, group_size=4)
    with pytest.raises(ValueError):
        dequantize_tensor(q[:, :4], s[:, :4], z)
    with pytest.raises(TypeError):
        dequantize_tensor(q, s, z.numpy())


def test_gptq_reduces_structured_residual_and_is_deterministic():
    torch.manual_seed(5)
    n, d = 256, 64
    latent = 8
    v = torch.randn(latent, d)
    w = torch.randn(n, d) * 0.1
    x_cal = torch.randn(256, latent) @ v + 0.05 * torch.randn(256, d)
    x_test = torch.randn(256, latent) @ v + 0.05 * torch.randn(256, d)
    res = gptq_quantize(w, x_cal, bits=4, group_size=32, damp=0.01, sym=True)
    out_ref = w @ x_test.T
    out_naive = res["naive_dequantized"] @ x_test.T
    out_gptq = res["dequantized"] @ x_test.T
    mse_gptq = float(((out_gptq - out_ref) ** 2).mean())
    mse_naive = float(((out_naive - out_ref) ** 2).mean())
    assert mse_gptq < mse_naive
    assert res["gptq_output_cosine"] > res["naive_output_cosine"]
    assert res["dequantized"].shape == w.shape
    res2 = gptq_quantize(w, x_cal, bits=4, group_size=32, damp=0.01, sym=True)
    assert torch.equal(res["dequantized"], res2["dequantized"])
    with pytest.raises(ValueError):
        gptq_quantize(w, x_cal, bits=4, group_size=32, damp=1.0)
    with pytest.raises(ValueError):
        gptq_quantize(w, torch.randn(10, d + 1), bits=4)
    with pytest.raises(ValueError):
        gptq_quantize(w[0], x_cal, bits=4)
