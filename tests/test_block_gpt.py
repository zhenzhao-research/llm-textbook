"""1.5–1.6 Transformer block、MiniGPT 与参数量核算测试。"""

from __future__ import annotations

import math

import pytest
import torch
import torch.nn.functional as F

from llmbook.config import GPTConfig, param_count
from llmbook.nn.block import RMSNorm, SwiGLU, TransformerBlock
from llmbook.nn.gpt import MiniGPT

pytestmark = pytest.mark.fast


def test_rmsnorm_matches_manual_reference():
    torch.manual_seed(0)
    x = torch.randn(2, 5, 16, dtype=torch.float64)
    norm = RMSNorm(16).to(torch.float64)
    with torch.no_grad():
        norm.weight.copy_(torch.randn(16, dtype=torch.float64).abs() + 0.5)
    ref = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + norm.eps) * norm.weight
    assert torch.allclose(norm(x), ref, atol=1e-12, rtol=1e-12)


def test_swiglu_matches_formula():
    torch.manual_seed(1)
    layer = SwiGLU(8, 12)
    x = torch.randn(2, 3, 8)
    got = layer(x)
    ref = layer.w_down(F.silu(layer.w_gate(x)) * layer.w_up(x))
    assert torch.allclose(got, ref, atol=1e-6)


@pytest.mark.parametrize("pre_norm", [True, False])
@pytest.mark.parametrize("use_rope", [True, False])
def test_transformer_block_shape_and_causality(pre_norm, use_rope):
    torch.manual_seed(2)
    block = TransformerBlock(
        d_model=16, n_head=4, d_ff=32, pre_norm=pre_norm, use_rope=use_rope,
    )
    block.eval()
    x = torch.randn(2, 6, 16)
    y = block(x, mask="causal")
    assert y.shape == x.shape
    # 修改未来位置不应影响之前位置的输出（因果性）
    x2 = x.clone()
    x2[:, 5, :] += 10.0
    y2 = block(x2, mask="causal")
    assert torch.allclose(y[:, :5], y2[:, :5], atol=1e-5, rtol=1e-5)


def test_parameter_count_matches_formula_plus_block_norm_gains():
    cfg = GPTConfig(n_layer=2, d_model=32, n_head=4, d_ff=64, vocab_size=100, max_seq_len=16)
    model = MiniGPT(cfg)
    expected = param_count(cfg) + 2 * cfg.d_model * cfg.n_layer
    assert model.num_parameters() == expected
    bd = model.parameter_breakdown()
    assert bd["token_embedding"] == cfg.vocab_size * cfg.d_model
    assert bd["output_head"] == 0  # tied
    assert bd["attention"] == cfg.n_layer * 4 * cfg.d_model ** 2
    assert bd["ffn"] == cfg.n_layer * 3 * cfg.d_model * cfg.d_ff
    assert bd["block_norm"] == cfg.n_layer * 2 * cfg.d_model
    assert bd["final_norm"] == cfg.d_model
    assert sum(bd.values()) == expected


def test_untied_head_adds_vocab_by_d_model_parameters():
    cfg_tied = GPTConfig(n_layer=1, d_model=16, n_head=2, d_ff=32, vocab_size=50, max_seq_len=8, tie_embeddings=True)
    cfg_untied = GPTConfig(n_layer=1, d_model=16, n_head=2, d_ff=32, vocab_size=50, max_seq_len=8, tie_embeddings=False)
    tied = MiniGPT(cfg_tied)
    untied = MiniGPT(cfg_untied)
    assert tied.parameter_breakdown()["output_head"] == 0
    assert untied.parameter_breakdown()["output_head"] == 50 * 16
    assert untied.num_parameters() - tied.num_parameters() == 50 * 16
    assert param_count(cfg_untied) - param_count(cfg_tied) == 50 * 16


def test_minigpt_forward_shape_and_causality():
    torch.manual_seed(3)
    cfg = GPTConfig(n_layer=2, d_model=32, n_head=4, d_ff=64, vocab_size=40, max_seq_len=12)
    model = MiniGPT(cfg)
    model.eval()
    x = torch.randint(0, cfg.vocab_size, (2, 8))
    logits = model(x)
    assert logits.shape == (2, 8, cfg.vocab_size)
    assert torch.isfinite(logits).all()
    x2 = x.clone()
    x2[:, 7] = (x2[:, 7] + 1) % cfg.vocab_size
    logits2 = model(x2)
    assert torch.allclose(logits[:, :7], logits2[:, :7], atol=1e-5, rtol=1e-5)
    with pytest.raises(ValueError):
        model(torch.zeros(1, cfg.max_seq_len + 1, dtype=torch.long))