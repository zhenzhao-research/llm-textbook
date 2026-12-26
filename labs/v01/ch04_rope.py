"""1.4 位置编码 Lab：正弦编码、RoPE 相对位置性质与外推对照。

运行：python -m labs.v01.ch04_rope
输出：outputs/v01/ch04.json，
      plots/v01_ch04_position_encoding.svg，plots/v01_ch04_extrapolation.svg
CPU 预算：≤ 10 分钟（实测见 JSON runtime_sec）。
"""

from __future__ import annotations

import math
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from torch import nn
import torch.nn.functional as F

from llmbook.nn.rope import apply_rope, sinusoidal_encoding
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
D_MODEL = 16
TRAIN_LEN = 32
EVAL_LEN = 64


def retrieval_metrics(scores: torch.Tensor, start: int, end: int) -> dict:
    """严格因果检索：对每个 query i，在 j<i 中选分数最高的 key，目标是 j=i-1。"""
    correct = 0
    total = 0
    top_scores: list[float] = []
    margins: list[float] = []
    for i in range(max(1, start), end + 1):
        row = scores[i, :i]
        j = int(torch.argmax(row).item())
        correct += int(j == i - 1)
        total += 1
        top_scores.append(float(row[j].item()))
        if i >= 2:
            other = torch.cat([row[:i - 1]])
            margins.append(float(row[i - 1].item() - other.mean().item()))
        else:
            margins.append(float(row[i - 1].item()))
    return {
        "accuracy": correct / max(1, total),
        "mean_top1_score": sum(top_scores) / max(1, len(top_scores)),
        "mean_top1_margin": sum(margins) / max(1, len(margins)),
        "n_queries": total,
    }


def train_learned_positions(train_len: int = TRAIN_LEN, d_model: int = D_MODEL, steps: int = 400) -> torch.Tensor:
    """只在训练长度内训练可学习位置嵌入，目标为检索前一个位置。"""
    torch.manual_seed(SEED)
    emb = nn.Parameter(torch.randn(train_len, d_model) * 0.1)
    opt = torch.optim.Adam([emb], lr=0.05)
    for _ in range(steps):
        scores = (emb @ emb.T) / math.sqrt(d_model)
        loss = 0.0
        for i in range(1, train_len):
            loss = loss + F.cross_entropy(scores[i:i + 1, :i], torch.tensor([i - 1]))
        loss = loss / (train_len - 1)
        opt.zero_grad()
        loss.backward()
        opt.step()
    return emb.detach()


def extrapolation_probe(eval_len: int = EVAL_LEN, train_len: int = TRAIN_LEN, d_model: int = D_MODEL) -> dict:
    """位置方案外推的合成对照：位置核检索前一个 token，超长位置不参与训练。"""
    ph = (eval_len, d_model)
    pe = sinusoidal_encoding(eval_len, d_model)
    scores_sin = (pe @ pe.T) / math.sqrt(d_model)

    # RoPE：q/k 只保留偶数维，k=R_{+1}q ⇒ qᵀR_{j-i}k = qᵀR_{j-i+1}q 在 j=i-1 处取峰。
    q = torch.zeros(1, 1, 1, d_model, dtype=torch.float64)
    q[..., 0::2] = 1.0
    k = apply_rope(q, positions=torch.tensor([1]), base=10000.0)
    scores_rope = torch.zeros(eval_len, eval_len, dtype=torch.float64)
    for i in range(eval_len):
        qi = apply_rope(q, positions=torch.tensor([i]), base=10000.0)
        for j in range(eval_len):
            kj = apply_rope(k, positions=torch.tensor([j]), base=10000.0)
            scores_rope[i, j] = (qi * kj).sum()

    learned_train = train_learned_positions(train_len=train_len, d_model=d_model)
    learned_full = torch.zeros(eval_len, d_model, dtype=learned_train.dtype)
    learned_full[:train_len] = learned_train
    scores_learned = (learned_full @ learned_full.T) / math.sqrt(d_model)

    out = {}
    for name, scores in (("sinusoidal", scores_sin), ("learned", scores_learned), ("rope", scores_rope)):
        out[name] = {
            "within_train": retrieval_metrics(scores, 1, train_len - 1),
            "beyond_train": retrieval_metrics(scores, train_len, eval_len - 1),
        }
    return out


def _plot_encodings(pe: torch.Tensor, eval_len: int, d_model: int, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    ax = axes[0]
    im = ax.imshow(pe.T.numpy(), aspect="auto", cmap="RdBu", vmin=-1, vmax=1)
    ax.set_xlabel("position i")
    ax.set_ylabel("dimension d")
    ax.set_title("Sinusoidal PE[i, d]")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax = axes[1]
    pos = torch.arange(eval_len, dtype=torch.float64)
    for j in (0, 1, 3, 7):
        theta = 10000.0 ** (-2.0 * j / d_model)
        ax.plot(pos.numpy(), (pos * theta).numpy(), label=f"j={j}, θ={theta:.3g}")
    ax.set_xlabel("position i")
    ax.set_ylabel("angle θ_j · i (rad)")
    ax.set_title("RoPE rotation angle")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _plot_extrapolation(probe: dict, path: Path) -> None:
    schemes = ["sinusoidal", "learned", "rope"]
    labels = ["Sinusoidal", "Learned", "RoPE"]
    within = [probe[s]["within_train"]["accuracy"] for s in schemes]
    beyond = [probe[s]["beyond_train"]["accuracy"] for s in schemes]
    x = range(len(schemes))
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    ax = axes[0]
    ax.bar([i - 0.18 for i in x], within, width=0.36, label="within train length")
    ax.bar([i + 0.18 for i in x], beyond, width=0.36, label="beyond train length")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("previous-token retrieval accuracy")
    ax.set_title("Position probe: extrapolation")
    ax.legend(fontsize=8)

    ax = axes[1]
    margin_within = [probe[s]["within_train"]["mean_top1_margin"] for s in schemes]
    margin_beyond = [probe[s]["beyond_train"]["mean_top1_margin"] for s in schemes]
    ax.bar([i - 0.18 for i in x], margin_within, width=0.36, label="within")
    ax.bar([i + 0.18 for i in x], margin_beyond, width=0.36, label="beyond")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("top-1 margin over other keys")
    ax.set_title("Score margin")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    pe = sinusoidal_encoding(EVAL_LEN, D_MODEL)

    # RoPE 相对位置性质：对随机 q,k 检查 (R_i q)·(R_j k) == (R_0 q)·(R_{j-i} k)
    torch.manual_seed(SEED)
    q = torch.randn(1, 1, 1, D_MODEL, dtype=torch.float64)
    k = torch.randn(1, 1, 1, D_MODEL, dtype=torch.float64)
    max_err = 0.0
    for i in range(0, 64, 7):
        for j in range(0, 64, 11):
            lhs = (apply_rope(q, positions=torch.tensor([i])) * apply_rope(k, positions=torch.tensor([j]))).sum()
            rhs = (apply_rope(q, positions=torch.tensor([0])) * apply_rope(k, positions=torch.tensor([j - i]))).sum()
            max_err = max(max_err, float((lhs - rhs).abs().item()))
    shift_vals = []
    for shift in range(0, 17):
        lhs = (apply_rope(q, positions=torch.tensor([3 + shift])) * apply_rope(k, positions=torch.tensor([9 + shift]))).sum()
        shift_vals.append(float(lhs.item()))
    shift_std = float(torch.tensor(shift_vals, dtype=torch.float64).std(unbiased=False).item())
    q_norm = q.norm().item()
    norm_err = float((apply_rope(q, positions=torch.tensor([17])).norm() - q_norm).abs().item())

    probe = extrapolation_probe()
    enc_path = ROOT / "plots" / "v01_ch04_position_encoding.svg"
    ext_path = ROOT / "plots" / "v01_ch04_extrapolation.svg"
    enc_path.parent.mkdir(exist_ok=True)
    _plot_encodings(pe, EVAL_LEN, D_MODEL, enc_path)
    _plot_extrapolation(probe, ext_path)

    learned_beyond = probe["learned"]["beyond_train"]["accuracy"]
    rope_beyond = probe["rope"]["beyond_train"]["accuracy"]
    sin_within = probe["sinusoidal"]["within_train"]["accuracy"]
    sin_beyond = probe["sinusoidal"]["beyond_train"]["accuracy"]
    assertions = [
        {"name": "rope_relative_position_error", "expected": "<1e-10", "actual": max_err, "passed": max_err < 1e-10},
        {"name": "rope_shift_invariance_std", "expected": "<1e-10", "actual": shift_std, "passed": shift_std < 1e-10},
        {"name": "rope_preserves_norm", "expected": "<1e-10", "actual": norm_err, "passed": norm_err < 1e-10},
        {"name": "sinusoidal_range_bounded", "expected": "<=1", "actual": float(pe.abs().max().item()), "passed": float(pe.abs().max().item()) <= 1.0 + 1e-12},
        {"name": "sinusoidal_within_retrieval", "expected": ">=0.95", "actual": sin_within, "passed": sin_within >= 0.95},
        {"name": "sinusoidal_beyond_retrieval", "expected": ">=0.95", "actual": sin_beyond, "passed": sin_beyond >= 0.95},
        {"name": "rope_beyond_retrieval", "expected": ">=0.95", "actual": rope_beyond, "passed": rope_beyond >= 0.95},
        {"name": "learned_beyond_drops", "expected": "learned_beyond < 0.5", "actual": learned_beyond, "passed": learned_beyond < 0.5},
    ]
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "1.4",
        "seed": SEED,
        "config": {
            "d_model": D_MODEL, "train_len": TRAIN_LEN, "eval_len": EVAL_LEN,
            "rope_base": 10000.0, "learned_steps": 400, "learned_lr": 0.05,
            "protocol": "position-only previous-token probe; learned embeddings at unseen positions set to zero",
        },
        "metrics": {
            "rope_relative_max_abs_error": max_err,
            "rope_shift_invariance_std": shift_std,
            "rope_norm_max_abs_error": norm_err,
            "sinusoidal_abs_max": float(pe.abs().max().item()),
            "extrapolation": probe,
            "boundary_note": "外推对照是位置核的合成探针（检索前一个位置），不是完整语言模型的长上下文能力；真实模型还受注意力头、训练分布与上下文长度影响。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(enc_path.relative_to(ROOT)), str(ext_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v01/ch04.json", result)
    print(f"[1.4] wrote outputs/v01/ch04.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()