"""B1.3 组件单测：2.4 objectives、2.5 stability、2.6 parallel / ddp_demo。"""

from __future__ import annotations

import math

import pytest
import torch
import torch.nn as nn
import torch.nn.functional as F

from llmbook.config import GPTConfig, param_count
from llmbook.perf.ddp_demo import launch_ddp_demo
from llmbook.perf.parallel import estimate_memory, estimate_traffic, exact_param_count
from llmbook.train.objectives import (
    collate_masked_examples,
    loss_on_targets,
    mask_clm,
    mask_fim,
    mask_mlm,
    pack_sequences,
    packing_leakage_check,
)
from llmbook.train.stability import build_schedule, detect_spike, train_with_accum, z_loss

pytestmark = pytest.mark.fast


# ---------------- 2.4 objectives ----------------


def test_mask_clm_shifts_by_one_and_requires_two_tokens():
    out = mask_clm([5, 6, 7, 8])
    assert out["input_ids"] == [5, 6, 7]
    assert out["targets"] == [6, 7, 8]
    assert out["loss_mask"] == [True, True, True]
    assert out["n_targets"] == 3
    for bad in ([1], [], [1, -2]):
        with pytest.raises(ValueError):
            mask_clm(bad)
    with pytest.raises(TypeError):
        mask_clm([1, True])


def test_mask_mlm_seeded_positions_and_mask_only_replacement():
    tokens = list(range(10, 30))
    a = mask_mlm(tokens, 0.15, seed=7, mask_token_id=0)
    b = mask_mlm(tokens, 0.15, seed=7, mask_token_id=0)
    assert a == b
    assert a["n_targets"] == len(a["masked_positions"]) == max(1, round(20 * 0.15))
    pos = set(a["masked_positions"])
    for i, tok in enumerate(tokens):
        if i in pos:
            assert a["input_ids"][i] == 0 and a["targets"][i] == tok and a["loss_mask"][i]
        else:
            assert a["input_ids"][i] == tok and a["targets"][i] == -100 and not a["loss_mask"][i]
    # 至少选 1 个；长度 1 也要有 1 个目标
    one = mask_mlm([9], 0.15, seed=1)
    assert one["masked_positions"] == [0] and one["n_targets"] == 1
    with pytest.raises(ValueError):
        mask_mlm([1, 2], 0.0)
    with pytest.raises(ValueError):
        mask_mlm([1, 2], 0.5, mask_token_id=-1)


@pytest.mark.parametrize("mode", ["psm", "spm"])
def test_mask_fim_standard_reordering_and_loss_only_on_middle(mode):
    tokens = [11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
    out = mask_fim(tokens, prefix_frac=0.4, suffix_frac=0.2, mode=mode,
                   fim_prefix_id=101, fim_suffix_id=102, fim_middle_id=103)
    assert out["prefix"] == [11, 12, 13, 14]
    assert out["suffix"] == [19, 20]
    assert out["middle"] == [15, 16, 17, 18]
    expected_context = ([11, 12, 13, 14] + [19, 20] if mode == "psm" else [19, 20] + [11, 12, 13, 14]) + [103]
    assert out["input_ids"] == (expected_context + out["middle"])[:-1]
    assert out["targets"] == (expected_context + out["middle"])[1:]
    assert out["n_targets"] == 4
    assert out["loss_mask"] == [False] * (len(expected_context) - 1) + [True] * 4
    # 目标位置上的 targets 精确等于完整中间段 C（含 MID 预测 C[0] 的位置）
    start = len(expected_context) - 1
    assert out["targets"][start:start + 4] == out["middle"]
    # 上下文位置的标签被屏蔽（-100 或未计损失）
    assert not any(out["loss_mask"][:start])
    # 中间段可见内容在输入中只保留前 len(C)-1 个 token
    assert out["input_ids"][start] == 103
    assert out["input_ids"][start + 1:start + 4] == out["middle"][:3]


def test_mask_fim_defaults_specials_and_validation():
    out = mask_fim([1, 2, 3, 4, 5, 6])
    assert out["special_ids"] == {"fim_prefix": 7, "fim_suffix": 8, "fim_middle": 9}
    assert "seed" in mask_fim.__doc__
    with pytest.raises(ValueError):
        mask_fim([1, 2, 3], prefix_frac=0.5, suffix_frac=0.5)
    with pytest.raises(ValueError):
        mask_fim([1, 2, 3], mode="xyz")
    with pytest.raises(ValueError):
        mask_fim([1, 2, 3, 4], fim_prefix_id=1, fim_suffix_id=1, fim_middle_id=2)
    with pytest.raises(ValueError):
        mask_fim([1, 2])


def test_collate_masked_examples_padding_and_loss_mask():
    ex1 = mask_clm([1, 2, 3])
    ex2 = mask_mlm([4, 5, 6, 7], 0.5, seed=3, mask_token_id=0)
    batch = collate_masked_examples([ex1, ex2], pad_token_id=9)
    assert batch["input_ids"].shape == (2, 4)
    assert batch["targets"].shape == (2, 4) and batch["loss_mask"].shape == (2, 4)
    assert batch["lengths"] == [2, 4]
    assert batch["n_targets"] == int(batch["loss_mask"].sum().item()) == 2 + ex2["n_targets"]
    # 补位位置：input=pad、target=-100、loss_mask=False
    assert batch["input_ids"][0, 2:].tolist() == [9, 9]
    assert batch["targets"][0, 2:].tolist() == [-100, -100]
    assert not bool(batch["loss_mask"][0, 2:].any())
    with pytest.raises(ValueError):
        collate_masked_examples([])


def test_loss_on_targets_ignores_unmasked_and_handles_all_masked():
    torch.manual_seed(0)
    logits = torch.randn(2, 5, 7, requires_grad=True)
    targets = torch.randint(0, 7, (2, 5))
    mask = torch.zeros(2, 5, dtype=torch.bool)
    mask[0, 1] = mask[1, 3] = mask[1, 4] = True
    loss = loss_on_targets(logits, targets, mask)
    manual = F.cross_entropy(logits[mask], targets[mask])
    assert torch.allclose(loss, manual)
    loss.backward()
    assert logits.grad is not None and float(logits.grad.abs().sum()) > 0
    # 全 masked 返回 0 且可反传
    zero_logits = torch.randn(2, 3, 4, requires_grad=True)
    z = loss_on_targets(zero_logits, torch.zeros(2, 3, dtype=torch.long), torch.zeros(2, 3, dtype=torch.bool))
    assert float(z.detach()) == 0.0
    z.backward()
    assert float(zero_logits.grad.abs().sum()) == 0.0
    # 1D 输入也接受
    l1 = loss_on_targets(logits[0, :1], targets[0, :1], torch.tensor([True]))
    assert torch.allclose(l1, F.cross_entropy(logits[0, :1], targets[0, :1]))
    with pytest.raises(ValueError):
        loss_on_targets(torch.randn(4, 3), torch.zeros(5, dtype=torch.long), torch.ones(5, dtype=torch.bool))


def test_pack_sequences_block_diagonal_and_leakage_detection():
    packed = pack_sequences([[1] * 12, [2] * 16, [3] * 10], max_len=40, pad_token_id=0)
    assert packed["n_docs"] == 3 and packed["n_rows"] == 1
    assert packed["n_targets"] == 11 + 15 + 9
    seg = packed["segment_ids"][0]
    assert seg[:12].eq(0).all() and seg[12:28].eq(1).all() and seg[28:38].eq(2).all()
    assert seg[38:].eq(-1).all()
    attn = packed["attention_mask"][0]
    assert bool(attn[:12, :12].all()) and not bool(attn[:12, 12:].any())
    assert bool(attn[12:28, 12:28].all()) and not bool(attn[12:28, :12].any())
    # padding 行只允许对角线，且非 padding 行看不到 padding
    for p in (38, 39):
        row = attn[p]
        assert int(row.sum().item()) == 1 and bool(row[p])
    assert not bool(attn[:38, 38:].any())
    # labels 不跨段：每段最后一个位置为 -100
    labels = packed["labels"][0]
    assert int(labels[11]) == -100 and int(labels[27]) == -100 and int(labels[37]) == -100
    assert int(labels[10]) == 1 and int(labels[26]) == 2 and int(labels[36]) == 3
    check = packing_leakage_check(packed)
    assert check["leakage_free"] and check["cross_visible_pairs"] == 0 and check["cross_segment_labels"] == 0
    # 人为破坏 attention_mask，应被检查器抓到
    broken = {k: (v.clone() if torch.is_tensor(v) else v) for k, v in packed.items()}
    broken["attention_mask"][0, 0, 12] = True
    check_broken = packing_leakage_check(broken)
    assert not check_broken["leakage_free"] and check_broken["cross_visible_pairs"] == 1
    # 人为让标签跨段
    broken2 = {k: (v.clone() if torch.is_tensor(v) else v) for k, v in packed.items()}
    broken2["loss_mask"][0, 11] = True
    assert not packing_leakage_check(broken2)["leakage_free"]


def test_pack_sequences_multiple_rows_eos_and_errors():
    packed = pack_sequences([[1, 2, 3], [4, 5, 6, 7, 8], [9, 10]], max_len=6, eos_token_id=2)
    # 带 EOS 后长度 4、6、3：按顺序贪心装行，三条各占一行仅因第三条排在大条之后
    assert packed["n_rows"] == 3
    assert packed["n_docs"] == 3
    assert packed["segment_ids"][2, 2].item() == 2 and packed["segment_ids"][2, 3].item() == -1
    # 调换顺序后 4+3<=7 可同排，第二行装长度 6 的文档
    packed2 = pack_sequences([[1, 2, 3], [9, 10], [4, 5, 6, 7, 8]], max_len=7, eos_token_id=2)
    assert packed2["n_rows"] == 2 and packed2["n_docs"] == 3
    assert packed2["segment_ids"][0, 4].item() == 1 and packed2["segment_ids"][1, 0].item() == 2
    with pytest.raises(ValueError):
        pack_sequences([[1, 2, 3, 4, 5, 6, 7]], max_len=4)
    with pytest.raises(ValueError):
        pack_sequences([], max_len=4)
    with pytest.raises(ValueError):
        pack_sequences([[1, 2]], max_len=1)
    # 恰好等于 max_len 不应误报
    eq = pack_sequences([[1, 2, 3, 4]], max_len=4)
    assert eq["n_rows"] == 1 and eq["n_targets"] == 3


# ---------------- 2.5 stability ----------------


def test_build_schedule_shapes_and_phases():
    for name in ("cosine", "wsd", "constant"):
        lrs = build_schedule(name, 10, 60, 3e-3, 3e-4)
        assert len(lrs) == 60
        assert abs(lrs[0] - 0.1 * 3e-3) < 1e-12
        assert lrs[9] == pytest.approx(0.91 * 3e-3)
        assert abs(lrs[10] - 3e-3) < 1e-12
    cosine = build_schedule("cosine", 10, 60, 3e-3, 3e-4)
    wsd = build_schedule("wsd", 10, 60, 3e-3, 3e-4)
    constant = build_schedule("constant", 10, 60, 3e-3, 3e-4)
    assert abs(cosine[-1] - 3e-4) < 1e-12 and abs(wsd[-1] - 3e-4) < 1e-12
    assert abs(constant[-1] - 3e-3) < 1e-12
    # WSD 第 10..53 步恒定，第 54..59 线性下降
    assert max(wsd[10:54]) == min(wsd[10:54]) == pytest.approx(3e-3)
    assert all(wsd[i] > wsd[i + 1] for i in range(54, 59))
    # warmup=0 时 cosine 从 eta_max 开始，最后一步 eta_min
    no_warm = build_schedule("cosine", 0, 20, 1e-3, 1e-4)
    assert no_warm[0] == pytest.approx(1e-3) and no_warm[-1] == pytest.approx(1e-4)
    with pytest.raises(ValueError):
        build_schedule("unknown", 1, 10, 1e-3, 1e-4)
    with pytest.raises(ValueError):
        build_schedule("cosine", 11, 10, 1e-3, 1e-4)
    with pytest.raises(ValueError):
        build_schedule("cosine", 1, 10, 1e-4, 1e-3)


def test_train_with_accum_matches_full_batch_gradient_and_respects_loss_scale():
    torch.manual_seed(0)
    base = nn.Linear(4, 3)
    x = torch.randn(6, 5, 4)
    y = torch.randint(0, 3, (6, 5))

    # 全批量梯度参考
    ref = nn.Linear(4, 3)
    ref.load_state_dict(base.state_dict())
    ref.zero_grad()
    F.cross_entropy(ref(x).reshape(-1, 3), y.reshape(-1)).backward()
    ref_grads = [p.grad.clone() for p in ref.parameters()]

    model = nn.Linear(4, 3)
    model.load_state_dict(base.state_dict())
    batches = iter([(x[:3], y[:3]), (x[3:], y[3:])])
    stats = train_with_accum(model, batches, n_accum=2, clip_norm=1.0, lr=0.1)
    for p, g in zip(model.parameters(), ref_grads):
        assert torch.allclose(p.grad, g, atol=1e-6)
    assert stats["n_accum"] == 2 and stats["loss_scale"] == 1.0
    assert len(stats["micro_losses"]) == 2 and stats["loss"] == pytest.approx(sum(stats["micro_losses"]) / 2)
    assert stats["clipped"] is (stats["grad_norm"] > 1.0)
    assert stats["post_clip_norm"] == pytest.approx(min(stats["grad_norm"], 1.0))

    # loss_scale 放大梯度（用零 lr 观察裁剪前范数）
    m2 = nn.Linear(4, 3)
    m2.load_state_dict(base.state_dict())
    s1 = train_with_accum(m2, lambda: (x[:3], y[:3]), 2, 1e6, lr=0.0, loss_scale=1.0)
    m3 = nn.Linear(4, 3)
    m3.load_state_dict(base.state_dict())
    s2 = train_with_accum(m3, lambda: (x[:3], y[:3]), 2, 1e6, lr=0.0, loss_scale=4.0)
    assert s2["grad_norm"] == pytest.approx(4.0 * s1["grad_norm"], rel=1e-5)
    assert s2["loss"] == pytest.approx(s1["loss"], rel=1e-6)
    assert s2["loss_scale"] == 4.0

    # 小阈值触发裁剪
    m4 = nn.Linear(4, 3)
    m4.load_state_dict(base.state_dict())
    s3 = train_with_accum(m4, lambda: (x[:3], y[:3]), 1, 1e-4, lr=0.0)
    assert s3["clipped"] and s3["post_clip_norm"] == pytest.approx(1e-4) and s3["grad_norm"] > 1e-4

    # 提前耗尽 / 参数校验
    with pytest.raises(ValueError):
        train_with_accum(model, iter([(x[:3], y[:3])]), 2, 1.0)
    for kwargs in ({"n_accum": 0}, {"n_accum": 2, "clip_norm": 0.0}, {"n_accum": 2, "loss_scale": -1.0}):
        kw = {"n_accum": 1, "clip_norm": 1.0, **kwargs}
        with pytest.raises(ValueError):
            train_with_accum(model, lambda: (x[:3], y[:3]), **kw)


def test_detect_spike_thresholds_and_errors():
    losses = [4.0, 4.1, 3.9, 4.0, 4.2, 6.5, 4.1, 4.0, 4.0, 4.0]
    grads = [1.0, 1.1, 0.9, 1.0, 1.0, 12.0, 1.0, 1.0, 1.0, 1.0]
    out = detect_spike(losses, grads, loss_ratio=1.5, grad_ratio=3.0, window=5)
    assert out["loss_spikes"] == [5] and out["grad_spikes"] == [5] and out["spike_steps"] == [5]
    assert out["n_spikes"] == 1
    # 只有 loss 超阈值而 grad 没超
    out2 = detect_spike([1.0, 1.0, 1.0, 1.0, 2.0], [1.0] * 5, loss_ratio=1.5, grad_ratio=3.0)
    assert out2["loss_spikes"] == [4] and out2["grad_spikes"] == []
    # min_grad 抑制低幅梯度尖峰
    out3 = detect_spike([1.0, 1.0, 1.0, 1.0, 1.0], [1e-6, 1e-6, 1e-6, 1e-6, 1e-4], min_grad=1e-3)
    assert out3["grad_spikes"] == []
    with pytest.raises(ValueError):
        detect_spike([], [])
    with pytest.raises(ValueError):
        detect_spike([1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        detect_spike([1.0, 2.0], [1.0, 2.0], window=0)


def test_z_loss_matches_manual_definition():
    logits = torch.tensor([[1.0, 2.0, -1.0], [0.0, 0.0, 3.0]])
    lse = torch.logsumexp(logits, dim=-1)
    expected = (lse * lse).mean()
    assert torch.allclose(z_loss(logits), expected)
    assert float(z_loss(torch.zeros(2, 3, 4))) == pytest.approx(math.log(4.0) ** 2)
    with pytest.raises(ValueError):
        z_loss(torch.tensor([1.0, 2.0]))


# ---------------- 2.6 parallel / ddp_demo ----------------


CFG = GPTConfig(n_layer=4, d_model=64, n_head=4, d_ff=128, vocab_size=500, max_seq_len=64, tie_embeddings=True)


def test_exact_param_count_and_memory_breakdown_conservation():
    P = exact_param_count(CFG)
    assert P == param_count(CFG) + 2 * CFG.d_model * CFG.n_layer
    for ps in ({"dp": 4, "zero_stage": 0}, {"dp": 4, "zero_stage": 3}, {"dp": 2, "tp": 2, "pp": 2, "zero_stage": 1, "mp": True}):
        mem = estimate_memory(CFG, ps)
        assert abs(mem["total_bytes"] - sum(mem["breakdown_bytes"].values())) < 1e-6
        assert abs(mem["total_bytes"] - (mem["static_bytes"] + mem["breakdown_bytes"]["activation_bytes"] + mem["breakdown_bytes"]["zero3_all_gather_peak_bytes"])) < 1e-6
        assert mem["total_params"] == P


def test_zero_stages_memory_ordering_and_fsdp_alias():
    ps = {"dp": 4, "mp": True, "micro_batch_size": 1, "seq_len": 32}
    mems = [estimate_memory(CFG, {**ps, "zero_stage": z}) for z in (0, 1, 2, 3)]
    totals = [m["total_bytes"] for m in mems]
    assert totals[0] >= totals[1] > totals[2] > totals[3]
    assert mems[0]["breakdown_bytes"]["optimizer_state_bytes"] > mems[1]["breakdown_bytes"]["optimizer_state_bytes"]
    assert mems[1]["breakdown_bytes"]["gradient_bytes"] > mems[2]["breakdown_bytes"]["gradient_bytes"]
    assert mems[2]["breakdown_bytes"]["weight_bytes"] > mems[3]["breakdown_bytes"]["weight_bytes"]
    fsdp = estimate_memory(CFG, {**ps, "fsdp": True})
    z3 = estimate_memory(CFG, {**ps, "zero_stage": 3})
    assert fsdp["total_bytes"] == pytest.approx(z3["total_bytes"])
    # 重计算把激活降到 1/4
    rec = estimate_memory(CFG, {**ps, "zero_stage": 3, "recompute": True})
    assert rec["breakdown_bytes"]["activation_bytes"] == pytest.approx(mems[3]["breakdown_bytes"]["activation_bytes"] * 0.25)
    # mp 与非 mp 的静态显存不同
    no_mp = estimate_memory(CFG, {"dp": 4, "zero_stage": 0, "mp": False, "seq_len": 32})
    assert no_mp["breakdown_bytes"]["weight_bytes"] == 2 * mems[0]["breakdown_bytes"]["weight_bytes"]
    assert no_mp["breakdown_bytes"]["master_weight_bytes"] == 0.0


def test_memory_validation_errors():
    with pytest.raises(ValueError):
        estimate_memory(CFG, {"zero_stage": 4})
    with pytest.raises(ValueError):
        estimate_memory(CFG, {"dp": 0})
    with pytest.raises(ValueError):
        estimate_memory(CFG, {"ep": 2})  # 稠密模型未给 moe_frac
    moe = estimate_memory(CFG, {"moe_frac": 0.5, "ep": 2, "micro_batch_size": 1, "seq_len": 32, "mp": True})
    assert moe["effective_params_before_dp"] < exact_param_count(CFG)
    with pytest.raises(ValueError):
        estimate_memory(CFG, {"moe_frac": 1.2})


def test_traffic_closed_forms_and_string_parsing():
    base = {"dp": 8, "mp": True, "micro_batch_size": 1, "grad_accum": 2, "seq_len": 64}
    ddp = estimate_traffic(CFG, {**base, "zero_stage": 0})
    z1 = estimate_traffic(CFG, {**base, "zero_stage": 1})
    z2 = estimate_traffic(CFG, {**base, "zero_stage": 2})
    z3 = estimate_traffic(CFG, {**base, "zero_stage": 3})
    S = ddp["gradient_tensor_bytes_per_rank"]
    assert S == pytest.approx(exact_param_count(CFG) * 2)
    assert ddp["per_rank_total_bytes"] == pytest.approx(2 * S * (8 - 1) / 8)
    assert z1["per_rank_total_bytes"] == pytest.approx(ddp["per_rank_total_bytes"])
    assert z2["per_rank_total_bytes"] == pytest.approx(ddp["per_rank_total_bytes"])
    assert z3["per_rank_total_bytes"] == pytest.approx(3 * S * (8 - 1) / 8)
    assert z3["per_rank_total_bytes"] == pytest.approx(1.5 * ddp["per_rank_total_bytes"])
    assert ddp["components_bytes"]["gradient_allreduce_bytes"] == pytest.approx(ddp["per_rank_total_bytes"])
    assert z3["components_bytes"]["param_all_gather_forward_bytes"] == pytest.approx(S * 7 / 8)
    assert z3["components_bytes"]["param_all_gather_backward_bytes"] == pytest.approx(S * 7 / 8)
    assert z3["components_bytes"]["gradient_reduce_scatter_bytes"] == pytest.approx(S * 7 / 8)
    # 字符串 strategy 与 mapping 等价，且 world_size 是乘积
    s = estimate_traffic(CFG, "dp=2,tp=2,pp=2,zero_stage=1,mp=True,micro_batch_size=1,grad_accum=2,seq_len=64")
    assert s["world_size"] == 8 and s["per_rank_total_gb"] > 0
    assert s["parallel"]["tp"] == 2 and s["parallel"]["pp"] == 2
    # TP / PP / EP 通信分量
    tp = estimate_traffic(CFG, {**base, "dp": 1, "tp": 4, "zero_stage": 0})
    assert tp["components_bytes"]["tp_allreduce_bytes"] > 0
    pp = estimate_traffic(CFG, {**base, "dp": 1, "pp": 2, "zero_stage": 0})
    assert pp["components_bytes"]["pp_boundary_bytes"] > 0
    ep = estimate_traffic(CFG, {**base, "dp": 1, "ep": 2, "moe_frac": 0.5, "zero_stage": 0})
    assert ep["components_bytes"]["ep_all_to_all_bytes"] > 0
    with pytest.raises(ValueError):
        estimate_traffic(CFG, "dp=2,zero_stage=9")


def test_ddp_demo_checks_against_single_process():
    out = launch_ddp_demo(2)
    assert out["passed"] and out["world_size"] == 2
    assert out["ddp_grad_max_diff"] <= 1e-6
    assert out["ddp_update_max_diff"] <= 1e-6
    assert out["rank_param_max_diff"] <= 1e-6
    assert out["ddp_grad_norm"] == pytest.approx(out["single_grad_norm"], rel=1e-5)
    with pytest.raises(ValueError):
        launch_ddp_demo(1)
    with pytest.raises(ValueError):
        launch_ddp_demo(6)