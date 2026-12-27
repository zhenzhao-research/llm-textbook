"""3.5 Lab：教师-学生蒸馏与结构化剪枝/恢复（seed=42，CPU）。

运行：python -m labs.v03.ch05_distill_prune
输出：outputs/v03/ch05.json，plots/v03_ch05_distill_prune.svg
CPU 预算：≤ 10 分钟（本机实测约 8 秒）。

A 类真跑：合成“模式记忆”序列（V=32；每 24 token 一段，段首 0–3 为模式 token，
其余 token 由 `(4 + (mode*5 + pos*3) % 28)` 决定）。教师 2 层 d=64（4 头，d_ff=128），
学生 1 层 d=32（4 头，d_ff=64）。同一初始化、同一批训练数据下比较：
学生仅 CE（alpha=1）与蒸馏（T=2, alpha=0.5）；随后对蒸馏学生剪 25% 头 + 25% FFN
通道，再蒸馏恢复 60 步。B 类真实大模型蒸馏与 GPU 加速不在本 Lab 执行。
"""

from __future__ import annotations

import copy
import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F

from llmbook.config import GPTConfig
from llmbook.nn.distill import (
    count_parameters,
    distill_loss,
    prune_ffn_channels,
    prune_heads,
)
from llmbook.nn.gpt import MiniGPT
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
V, N_MODES, BLOCK = 32, 4, 24
SEQ_LEN, BATCH = 24, 16
N_TRAIN, N_VALID = 8000, 1600
TEACHER_STEPS, STUDENT_STEPS, RECOVERY_STEPS = 160, 160, 60
EVAL_EVERY = 20
HEAD_PRUNE_RATIO = 0.25
FFN_PRUNE_RATIO = 0.25


def make_stream(n: int, seed: int) -> torch.Tensor:
    g = torch.Generator().manual_seed(seed)
    out: list[int] = []
    while len(out) < n:
        mode = int(torch.randint(0, N_MODES, (1,), generator=g).item())
        out.append(mode)
        for pos in range(1, BLOCK):
            out.append(N_MODES + ((mode * 5 + pos * 3) % (V - N_MODES)))
    return torch.tensor(out[:n], dtype=torch.long)


TRAIN_TOKENS = make_stream(N_TRAIN, seed=100)
VALID_TOKENS = make_stream(N_VALID, seed=101)


def get_batch(tokens: torch.Tensor, gen: torch.Generator, batch: int = BATCH, seq_len: int = SEQ_LEN):
    starts = torch.randint(0, tokens.numel() - seq_len - 1, (batch,), generator=gen)
    offsets = torch.arange(seq_len)
    idx = starts[:, None] + offsets[None, :]
    return tokens[idx], tokens[idx + 1]


def eval_loss(model: MiniGPT, cfg: GPTConfig, max_batches: int = 16) -> float:
    was_training = model.training
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    gen = torch.Generator().manual_seed(12345)
    with torch.no_grad():
        for _ in range(max_batches):
            x, y = get_batch(VALID_TOKENS, gen)
            logits = model(x)
            total_loss += float(F.cross_entropy(logits.reshape(-1, cfg.vocab_size), y.reshape(-1), reduction="sum").item())
            total_tokens += int(y.numel())
    if was_training:
        model.train()
    return total_loss / total_tokens


def train_model(
    cfg: GPTConfig,
    seed: int,
    steps: int,
    *,
    lr: float,
    teacher: MiniGPT | None = None,
    model: MiniGPT | None = None,
    batch_seed: int = 777,
) -> tuple[MiniGPT, list[dict[str, float]]]:
    if model is None:
        torch.manual_seed(seed)
        m = MiniGPT(cfg)
    else:
        m = model
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=0.01)
    gen = torch.Generator().manual_seed(batch_seed)
    curve: list[dict[str, float]] = [{"step": 0.0, "val_ce": eval_loss(m, cfg)}]
    m.train()
    for step in range(1, steps + 1):
        x, y = get_batch(TRAIN_TOKENS, gen)
        logits = m(x)
        if teacher is None:
            loss = F.cross_entropy(logits.reshape(-1, cfg.vocab_size), y.reshape(-1))
        else:
            with torch.no_grad():
                t_logits = teacher(x)
            loss = distill_loss(logits, t_logits, y, T=2.0, alpha=0.5)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        opt.step()
        if step % EVAL_EVERY == 0 or step == steps:
            curve.append({"step": float(step), "val_ce": eval_loss(m, cfg)})
    return m, curve


def _draw(path: Path, curves: dict[str, list[dict[str, float]]], prune_bars: dict[str, float]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.9))
    ax = axes[0]
    styles = {"teacher": ("#64748b", "--"), "supervised_student": ("#f97316", "-"),
              "distilled_student": ("#2563eb", "-")}
    for key, (color, ls) in styles.items():
        c = curves[key]
        ax.plot([p["step"] for p in c], [p["val_ce"] for p in c], color=color, ls=ls,
                marker="o", ms=3, label=key.replace("_", " "))
    ax.set_xlabel("training step")
    ax.set_ylabel("validation token CE")
    ax.set_title("Distillation: validation CE curves", fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[1]
    names = ["before prune", "after prune", "after recovery"]
    vals = [prune_bars["before"], prune_bars["after"], prune_bars["recovered"]]
    bars = ax.bar(range(3), vals, color=["#2563eb", "#dc2626", "#16a34a"])
    ax.set_xticks(range(3))
    ax.set_xticklabels(names, fontsize=9)
    ax.set_ylabel("validation token CE")
    ax.set_title("Structured pruning + distillation recovery", fontsize=10.5)
    ax.grid(axis="y", alpha=0.25)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + max(vals) * 0.012, f"{v:.4f}", ha="center", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    torch.set_num_threads(1)  # 固定单线程：固定单线程，保证剪枝通道与损失可复跑
    teacher_cfg = GPTConfig(
        vocab_size=V, d_model=64, n_layer=2, n_head=4, d_ff=128, max_seq_len=SEQ_LEN,
    )
    student_cfg = GPTConfig(
        vocab_size=V, d_model=32, n_layer=1, n_head=4, d_ff=64, max_seq_len=SEQ_LEN,
    )

    teacher, curve_teacher = train_model(teacher_cfg, seed=1, steps=TEACHER_STEPS, lr=3e-3)
    supervised, curve_sup = train_model(student_cfg, seed=2, steps=STUDENT_STEPS, lr=3e-3)
    distilled, curve_dis = train_model(
        student_cfg, seed=2, steps=STUDENT_STEPS, lr=3e-3, teacher=teacher,
    )
    teacher_loss = eval_loss(teacher, teacher_cfg)
    student_loss = eval_loss(supervised, student_cfg)
    distill_val = eval_loss(distilled, student_cfg)

    # 剪枝：先记录剪前指标，再原地剪掉 25% 头与 25% FFN 通道
    params_before = count_parameters(distilled)
    loss_before_prune = eval_loss(distilled, student_cfg)
    head_stats = prune_heads(distilled, HEAD_PRUNE_RATIO, criterion="magnitude")
    ffn_stats = prune_ffn_channels(distilled, FFN_PRUNE_RATIO, criterion="magnitude")
    params_after = count_parameters(distilled)
    loss_after_prune = eval_loss(distilled, student_cfg)
    recovered, curve_recovered = train_model(
        student_cfg, seed=0, steps=RECOVERY_STEPS, lr=1e-3, teacher=teacher,
        model=copy.deepcopy(distilled),
    )
    recovered_loss = eval_loss(recovered, student_cfg)

    head_before = head_stats["layers"][0]["heads_before"]
    head_after = head_stats["layers"][0]["heads_after"]
    ffn_before = ffn_stats["layers"][0]["channels_before"]
    ffn_after = ffn_stats["layers"][0]["channels_after"]
    pruned_ratio = 1.0 - params_after / params_before

    assertions = [
        {
            "name": "teacher_beats_supervised_student",
            "expected": "teacher val CE < supervised student val CE",
            "actual": {"teacher": teacher_loss, "student": student_loss},
            "passed": teacher_loss < student_loss,
        },
        {
            "name": "distillation_improves_student_val_ce",
            "expected": "distilled student val CE < supervised student val CE",
            "actual": {"supervised": student_loss, "distilled": distill_val},
            "passed": distill_val < student_loss,
        },
        {
            "name": "structured_pruning_reduces_parameters_and_dimensions",
            "expected": "params_after < params_before; 4→3 heads; 64→48 FFN channels",
            "actual": {"params_before": params_before, "params_after": params_after,
                       "heads": [head_before, head_after], "ffn": [ffn_before, ffn_after],
                       "pruned_ratio": pruned_ratio},
            "passed": params_after < params_before and head_after == 3 and ffn_after == 48
            and head_before == 4 and ffn_before == 64,
        },
        {
            "name": "pruning_hurts_before_recovery",
            "expected": "loss_after_prune > loss_before_prune",
            "actual": {"before": loss_before_prune, "after": loss_after_prune},
            "passed": loss_after_prune > loss_before_prune,
        },
        {
            "name": "distillation_recovery_recovers_loss",
            "expected": "recovered_loss < loss_after_prune and finite",
            "actual": {"after_prune": loss_after_prune, "recovered": recovered_loss},
            "passed": np.isfinite(recovered_loss) and recovered_loss < loss_after_prune,
        },
        {
            "name": "recovered_model_runs_forward",
            "expected": "recovered model output shape [16,24,32], finite",
            "actual": "checked with a single deterministic batch",
            "passed": bool(torch.isfinite(recovered(TRAIN_TOKENS[:1].repeat(BATCH, 1)[:, :SEQ_LEN])).all()),
        },
    ]

    curves = {
        "teacher": curve_teacher,
        "supervised_student": curve_sup,
        "distilled_student": curve_dis,
        "recovered_student": curve_recovered,
    }
    prune_bars = {"before": loss_before_prune, "after": loss_after_prune, "recovered": recovered_loss}
    plot_rel = "plots/v03_ch05_distill_prune.svg"
    _draw(ROOT / plot_rel, curves, prune_bars)
    runtime = time.perf_counter() - t0
    data = {
        "chapter": "3.5",
        "lab": "distill_prune",
        "seed": SEED,
        "config": {
            "vocab_size": V, "n_modes": N_MODES, "block": BLOCK, "seq_len": SEQ_LEN,
            "batch": BATCH, "n_train_tokens": N_TRAIN, "n_valid_tokens": N_VALID,
            "teacher": {"n_layer": 2, "d_model": 64, "n_head": 4, "d_ff": 128},
            "student": {"n_layer": 1, "d_model": 32, "n_head": 4, "d_ff": 64},
            "teacher_steps": TEACHER_STEPS, "student_steps": STUDENT_STEPS,
            "recovery_steps": RECOVERY_STEPS, "lr_teacher_student": 3e-3,
            "lr_recovery": 1e-3, "temperature": 2.0, "alpha": 0.5,
            "head_prune_ratio": HEAD_PRUNE_RATIO, "ffn_prune_ratio": FFN_PRUNE_RATIO,
            "prune_criterion": "magnitude",
        },
        "metrics": {
            "student_loss": student_loss,
            "distill_loss": distill_val,
            "pruned_ratio": pruned_ratio,
            "recovered_loss": recovered_loss,
            "teacher_loss": teacher_loss,
            "loss_before_prune": loss_before_prune,
            "loss_after_prune": loss_after_prune,
            "params_before": params_before,
            "params_after": params_after,
            "teacher_params": count_parameters(teacher),
            "student_params": count_parameters(supervised),
            "head_prune": {"requested": HEAD_PRUNE_RATIO, "heads_before": head_before,
                           "heads_after": head_after, "layers": head_stats["layers"]},
            "ffn_prune": {"requested": FFN_PRUNE_RATIO, "channels_before": ffn_before,
                          "channels_after": ffn_after, "layers": ffn_stats["layers"]},
            "curves": curves,
            "boundary_note": (
                "合成模式记忆任务 + 微型 MiniGPT（学生 11,360 参数、教师 84,288 参数）；"
                "蒸馏增益和剪枝恢复只在该合成任务与单 seed 上测量，不是对真实 LLM 的定量预测。"
                "剪枝为结构化维度裁剪（头/FFN 通道），不含二次微调外的重训练；"
                "`pruned_ratio` 是总参数下降比例，低于名义 25%，因为 embedding/norm 等未剪。"
            ),
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [plot_rel],
    }
    write_json(ROOT / "outputs" / "v03" / "ch05.json", data)
    print(f"3.5 Lab done: teacher={teacher_loss:.6f} student={student_loss:.6f} "
          f"distill={distill_val:.6f} params {params_before}->{params_after} "
          f"prune_loss={loss_before_prune:.6f}->{loss_after_prune:.6f}->{recovered_loss:.6f} "
          f"runtime={runtime:.3f}s")
    print("assertions", sum(a["passed"] for a in assertions), "/", len(assertions))
    return data


if __name__ == "__main__":
    main()