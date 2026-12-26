"""1.6 Trainer 与 1.7 解码函数测试。"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import torch
import torch.nn as nn

from llmbook.config import GPTConfig
from llmbook.inference.sampling import (
    beam_search,
    greedy_decode,
    repetition_penalty,
    sequence_logprob,
    top_k_sample,
    top_p_sample,
)
from llmbook.nn.gpt import MiniGPT
from llmbook.train.trainer import Trainer, token_cross_entropy

pytestmark = pytest.mark.fast


def test_token_cross_entropy_ignores_padding_positions():
    torch.manual_seed(0)
    logits = torch.randn(2, 3, 5, requires_grad=True)
    targets = torch.tensor([[1, 2, -100], [3, 4, 0]])
    loss = token_cross_entropy(logits, targets)
    mask = targets.reshape(-1) != -100
    ref = torch.nn.functional.cross_entropy(logits.reshape(-1, 5)[mask], targets.reshape(-1)[mask])
    assert torch.allclose(loss, ref, atol=1e-6)
    all_ignored = token_cross_entropy(logits, torch.full((2, 3), -100))
    assert float(all_ignored.detach()) == 0.0 and all_ignored.requires_grad


def test_trainer_trains_reduces_loss_and_checkpoint_roundtrip(tmp_path):
    torch.manual_seed(4)
    tokens = torch.arange(400) % 16
    model = MiniGPT(GPTConfig(n_layer=1, d_model=16, n_head=2, d_ff=32, vocab_size=16, max_seq_len=8))
    trainer = Trainer(
        model, tokens[:320], tokens[320:], seq_len=8, batch_size=4,
        lr=5e-3, warmup_steps=2, total_steps=12, seed=7,
    )
    start_loss = trainer.evaluate()
    for _ in range(3):
        out = trainer.train_epoch(max_steps=4)
        assert out["steps"] == 4
        assert torch.isfinite(torch.tensor(out["loss"]))
    end_loss = trainer.evaluate()
    assert end_loss < start_loss
    ckpt = trainer.save_checkpoint(tmp_path / "mini.pt")
    eval_before = trainer.evaluate()
    trainer.load_checkpoint(ckpt)
    assert trainer.evaluate() == pytest.approx(eval_before, abs=1e-7)
    assert trainer.step_count == 12


def test_same_seed_reproduces_training_curve():
    tokens = torch.arange(300) % 12
    cfg = GPTConfig(n_layer=1, d_model=16, n_head=2, d_ff=32, vocab_size=12, max_seq_len=8)
    losses = []
    for _ in range(2):
        torch.manual_seed(123)
        model = MiniGPT(cfg)
        trainer = Trainer(model, tokens[:240], tokens[240:], seq_len=8, batch_size=4, lr=3e-3,
                          warmup_steps=2, total_steps=6, seed=99)
        history = [trainer.train_epoch(max_steps=3)["loss"] for _ in range(2)]
        losses.append(history)
    assert losses[0] == pytest.approx(losses[1], abs=1e-7)


def test_top_k_and_top_p_truncate_and_renormalize():
    logits = torch.tensor([4.0, 3.0, 2.0, 1.0, 0.0])
    g = torch.Generator().manual_seed(0)
    draws = {top_k_sample(logits, k=2, T=1.0, generator=g) for _ in range(40)}
    assert draws <= {0, 1}
    p_draws = {top_p_sample(torch.tensor([5.0, 4.0, 3.0, -5.0]), p=0.6, T=1.0, generator=g) for _ in range(30)}
    assert p_draws <= {0, 1}
    assert top_p_sample(torch.tensor([0.0, 10.0, -10.0]), p=0.5, T=1.0, generator=g) == 1
    with pytest.raises(ValueError):
        top_k_sample(logits, 0)
    with pytest.raises(ValueError):
        top_p_sample(logits, 1.5)


def test_repetition_penalty_only_affects_history():
    logits = torch.tensor([2.0, -2.0, 1.0])
    out = repetition_penalty(logits, [0, 1], 2.0)
    assert torch.allclose(out, torch.tensor([1.0, -4.0, 1.0]))
    assert torch.allclose(logits, torch.tensor([2.0, -2.0, 1.0]))  # 不原地修改
    assert torch.allclose(repetition_penalty(logits, [0, 1], 1.0), logits)


class _DummyLM(nn.Module):
    """按步数给出确定偏好：前两步偏 2，其后偏 1；用于测试解码循环。"""

    def __init__(self, max_seq_len=32):
        super().__init__()
        self.cfg = SimpleNamespace(max_seq_len=max_seq_len)
        self.dummy = nn.Parameter(torch.zeros(1))
        self.seq_lens = []

    def forward(self, input_ids):
        step = int(input_ids.shape[1])
        self.seq_lens.append(step)
        logits = torch.full((input_ids.shape[0], input_ids.shape[1], 4), -5.0)
        if step == 2:
            logits[:, -1, 2] = 5.0
        else:
            logits[:, -1, 1] = 5.0
        return logits


def test_greedy_decode_and_beam_search_and_logprob():
    model = _DummyLM()
    seq = greedy_decode(model, [0], max_len=4)
    assert seq == [0, 1, 2, 1, 1]
    beam = beam_search(model, [0], max_len=3, beam_size=2)
    assert beam[:3] == [0, 1, 2]
    assert beam[-1] == 1
    assert beam == [0, 1, 2, 1]
    lp = sequence_logprob(model, seq, prompt_len=1)
    assert lp < 0
    # 超过 ctx 长度时自动裁剪上下文
    model2 = _DummyLM(max_seq_len=4)
    out = greedy_decode(model2, [0, 0, 0, 0, 0], max_len=1)
    assert max(model2.seq_lens) <= 4
    assert len(out) == 6