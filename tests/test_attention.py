"""1.3 Attention / 1.4 RoPE 数值测试。"""

from __future__ import annotations

import math

import pytest
import torch

from llmbook.nn.attention import (
    MultiHeadAttention,
    attention_gradients,
    causal_mask,
    scaled_dot_product_attention,
    softmax_grad,
)
from llmbook.nn.rope import apply_rope, sinusoidal_encoding

pytestmark = pytest.mark.fast


def test_softmax_grad_matches_autograd():
    torch.manual_seed(0)
    logits = torch.randn(4, 6, dtype=torch.float64, requires_grad=True)
    attn = torch.softmax(logits, dim=-1)
    grad_attn = torch.randn(4, 6, dtype=torch.float64)
    (attn * grad_attn).sum().backward()
    got = softmax_grad(attn.detach(), grad_attn)
    assert torch.allclose(got, logits.grad, atol=1e-12, rtol=1e-12)


def test_single_head_analytic_gradients_match_autograd():
    torch.manual_seed(1)
    n, d = 4, 3
    q = torch.randn(n, d, dtype=torch.float64, requires_grad=True)
    k = torch.randn(n, d, dtype=torch.float64, requires_grad=True)
    v = torch.randn(n, d, dtype=torch.float64, requires_grad=True)
    go = torch.randn(n, d, dtype=torch.float64)
    out, _ = scaled_dot_product_attention(q, k, v, is_causal=True)
    (out * go).sum().backward()
    grads = attention_gradients(q.detach(), k.detach(), v.detach(), go, is_causal=True)
    assert torch.allclose(grads["q"], q.grad, atol=1e-10, rtol=1e-10)
    assert torch.allclose(grads["k"], k.grad, atol=1e-10, rtol=1e-10)
    assert torch.allclose(grads["v"], v.grad, atol=1e-10, rtol=1e-10)


def test_single_head_gradcheck():
    torch.manual_seed(2)
    q = torch.randn(3, 2, dtype=torch.float64, requires_grad=True)
    k = torch.randn(3, 2, dtype=torch.float64, requires_grad=True)
    v = torch.randn(3, 2, dtype=torch.float64, requires_grad=True)
    assert torch.autograd.gradcheck(
        lambda qq, kk, vv: scaled_dot_product_attention(qq, kk, vv, is_causal=True)[0],
        (q, k, v), eps=1e-6, atol=1e-5, rtol=1e-4,
    )


def test_multihead_shapes_mask_and_row_sums():
    torch.manual_seed(3)
    B, n, d_model, h = 2, 5, 12, 3
    mha = MultiHeadAttention(d_model=d_model, n_heads=h)
    x = torch.randn(B, n, d_model)
    out, weights = mha(x, mask="causal", return_weights=True)
    assert out.shape == (B, n, d_model)
    assert weights.shape == (B, h, n, n)
    assert torch.allclose(weights.sum(dim=-1), torch.ones(B, h, n), atol=1e-6)
    mask = causal_mask(n)
    assert weights.masked_select(~mask).abs().max().item() == 0.0


def test_multihead_cross_attention_shapes():
    torch.manual_seed(4)
    mha = MultiHeadAttention(d_model=8, n_heads=2)
    xq = torch.randn(2, 3, 8)
    xk = torch.randn(2, 5, 8)
    out, weights = mha(xq, xk, xk, return_weights=True)
    assert out.shape == (2, 3, 8)
    assert weights.shape == (2, 2, 3, 5)
    assert torch.allclose(weights.sum(dim=-1), torch.ones(2, 2, 3), atol=1e-6)


def test_rope_relative_position_property():
    torch.manual_seed(5)
    q = torch.randn(1, 1, 1, 8, dtype=torch.float64)
    k = torch.randn(1, 1, 1, 8, dtype=torch.float64)
    i, j = 3, 7
    q_i = apply_rope(q, positions=torch.tensor([i]))
    k_j = apply_rope(k, positions=torch.tensor([j]))
    lhs = (q_i * k_j).sum()
    q_0 = apply_rope(q, positions=torch.tensor([0]))
    k_diff = apply_rope(k, positions=torch.tensor([j - i]))
    rhs = (q_0 * k_diff).sum()
    assert torch.allclose(lhs, rhs, atol=1e-10, rtol=1e-10)


def test_sinusoidal_encoding_shape_and_range():
    pe = sinusoidal_encoding(6, 8)
    assert pe.shape == (6, 8)
    assert float(pe.abs().max()) <= 1.0 + 1e-12