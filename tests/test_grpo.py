"""4.4 GRPO 函数契约测试。"""

from __future__ import annotations

import pytest
import torch

from llmbook.posttrain.grpo import (
    categorical_entropy,
    grpo_advantages,
    grpo_loss,
    grpo_token_loss,
    kl_penalty,
)

pytestmark = pytest.mark.fast


def test_group_advantages_zero_mean_and_std():
    rewards = torch.tensor([1.0, 0.0, 0.0, 1.0, 0.5])
    groups = torch.tensor([0, 0, 1, 1, 1])
    adv = grpo_advantages(rewards, groups, eps=1e-8)
    assert adv.shape == rewards.shape
    for gid in (0, 1):
        m = groups == gid
        assert abs(float(adv[m].mean())) < 1e-6
    # 组内标准差接近 1（eps 会略缩）
    m1 = groups == 1
    assert abs(float(adv[m1].std(unbiased=False)) - 1.0) < 1e-5


def test_single_element_group_gets_zero():
    adv = grpo_advantages(torch.tensor([0.7, 0.2]), torch.tensor([0, 1]))
    assert torch.allclose(adv, torch.zeros(2))


def test_grpo_loss_masking_and_clip():
    logp = torch.zeros(2, 3, requires_grad=True)
    logp_old = torch.zeros(2, 3)
    adv = torch.tensor([1.0, -1.0])
    mask = torch.tensor([[1, 1, 0], [1, 0, 0]], dtype=torch.float32)
    loss = grpo_loss(logp, logp_old, adv, clip_eps=0.2, mask=mask)
    # 全 ratio=1，surrogate=adv，按有效 3 个 token 平均：-(1+1-1)/3 = -1/3
    assert abs(float(loss.detach()) - (-1.0 / 3.0)) < 1e-6
    loss.backward()
    # 被 mask 的位置梯度为 0
    assert float(logp.grad[0, 2]) == 0.0
    assert float(logp.grad[1, 1]) == 0.0


def test_kl_penalty_is_log_ratio():
    logp = torch.tensor([[-1.0, -2.0]])
    logp_ref = torch.tensor([[-1.5, -1.5]])
    kl = kl_penalty(logp, logp_ref)
    assert kl.shape == logp.shape
    assert torch.allclose(kl, torch.tensor([[0.5, -0.5]]))


def test_grpo_token_loss_beta_term():
    logp = torch.zeros(1, 2, requires_grad=True)
    logp_old = torch.zeros(1, 2)
    logp_ref = torch.full((1, 2), -1.0)
    adv = torch.zeros(1)
    base = grpo_token_loss(logp, logp_old, logp_ref, adv, beta=0.0)
    with_kl = grpo_token_loss(logp, logp_old, logp_ref, adv, beta=0.5)
    assert abs(float(base.detach())) < 1e-7
    # KL per token = 0 - (-1) = 1；beta=0.5 → +0.5
    assert abs(float(with_kl.detach()) - 0.5) < 1e-6


def test_entropy_of_uniform_distribution():
    logits = torch.zeros(2, 4)
    ent = categorical_entropy(logits)
    assert torch.allclose(ent, torch.full((2,), torch.log(torch.tensor(4.0))), atol=1e-6)