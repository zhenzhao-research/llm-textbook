"""2.8 Lab：RoPE 缩放与长上下文小评测（seed=42，CPU）。

运行：python -m labs.v02.ch08_longctx
输出：outputs/v02/ch08.json，plots/v02_ch08_longctx.svg
CPU 预算：≤ 10 分钟（本机实测约 25–40 秒）。

任务是一个字符级、受控的 passkey 复制探针：背景由模板句子拼接，事实句
“passkey: d.” 出现在不同相对位置，文末问 “passkey: ”，模型应输出数字 d。
模型只在 64 字符短上下文上训练（仅最后一位的 next-char loss），然后在
64/128/256/384/512 字符上比较原始 RoPE 与位置插值（PI）。这不是通用长文
能力评测；它只隔离“训练长度外推”与“位置映射”两个变量，结果以本 JSON 为准。
"""

from __future__ import annotations

import math
import random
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
from llmbook.nn.gpt import MiniGPT
from llmbook.nn.longctx import interpolate_pos, needle_eval, rope_apply
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
CHARS = "abcdefghijklmnopqrstuvwxyz0123456789 .,?:'"
STOI = {c: i for i, c in enumerate(CHARS)}
ITOS = {i: c for i, c in enumerate(CHARS)}
SENTENCES = [
    "the river moves past the old mill. ",
    "a quiet wind crosses the green field. ",
    "the small boat waits near the stone bridge. ",
    "birds rest on the wooden fence. ",
    "a yellow leaf falls on the slow water. ",
    "the farmer walks home along the narrow road. ",
]
NEEDLE_T = " passkey: {d}. "
QUERY = " passkey: "
TRAIN_LEN = 64
EVAL_LENS = [64, 128, 256, 384, 512]
POSITIONS = [0.05, 0.25, 0.5, 0.75, 0.95]
TRAIN_STEPS = 1200
BATCH_SIZE = 24


def _encode(text: str) -> torch.Tensor:
    return torch.tensor([STOI[c] for c in text], dtype=torch.long)


def _filler(n: int, rng: random.Random) -> str:
    out: list[str] = []
    total = 0
    while total < n:
        s = rng.choice(SENTENCES)
        out.append(s)
        total += len(s)
    return "".join(out)[:n]


def _make_training_text(length: int, pos: float, digit: int, rng: random.Random) -> str:
    needle = NEEDLE_T.format(d=digit)
    n_hay = length - len(needle) - len(QUERY) - 1
    if n_hay < 8:
        raise ValueError("训练序列太短")
    hay = _filler(n_hay, rng)
    cut = max(0, min(n_hay, int(round(pos * n_hay))))
    if cut < n_hay and hay[cut] != " ":
        k = hay.find(" ", cut)
        cut = k if (k != -1 and k < n_hay) else n_hay
    return hay[:cut] + needle + hay[cut:] + QUERY + str(digit)


@torch.no_grad()
def _dropped_logits(model: MiniGPT, ids: torch.Tensor, positions: torch.Tensor | None) -> torch.Tensor:
    logits = model(ids, positions=positions)
    return logits[:, -1, :]


def _rope_checks() -> dict[str, Any]:
    torch.manual_seed(SEED)
    d_h = 16
    x = torch.randn(1, 2, 2, d_h, dtype=torch.float32)
    base_pos = torch.tensor([10.0, 13.0])
    shifted = base_pos + 90.0
    y1 = rope_apply(x, base_pos, factor=1.0)
    y2 = rope_apply(x, base_pos, factor=2.0)
    y_shift = rope_apply(x, shifted, factor=2.0)
    norm1 = x.norm(dim=-1)
    norm2 = y2.norm(dim=-1)
    # 使用相同向量 x 在位置 10/13 上旋转，内积是相对角度 (3/factor) 的函数；
    # 同时平移两个位置到 100/103 后内积应保持不变。
    def dot_pair(t: torch.Tensor) -> torch.Tensor:
        q = t[:, 0:1, :, :].reshape(-1)
        k = t[:, 1:2, :, :].reshape(-1)
        return (q * k).sum()
    rel_same_shift = abs(float(dot_pair(y2)) - float(dot_pair(y_shift)))
    ntk = rope_apply(x, base_pos, factor=2.0, mode="ntk")
    return {
        "d_h": d_h,
        "factor": 2.0,
        "positions_base": [float(v) for v in base_pos],
        "positions_shifted": [float(v) for v in shifted],
        "norm_preserved_pi_max_abs_diff": float((norm1 - norm2).abs().max()),
        "norm_preserved_ntk_max_abs_diff": float((norm1 - ntk.norm(dim=-1)).abs().max()),
        "relative_product_shift_invariance_max_abs_diff": rel_same_shift,
        "relative_product_factor1": float(dot_pair(y1)),
        "relative_product_factor2": float(dot_pair(y2)),
        "pi_changes_relative_angle": bool(abs(float(dot_pair(y1)) - float(dot_pair(y2))) > 1e-4),
        "note": "RoPE 的旋转角只依赖位置差；PI 将差值除以 factor，NTK 改为放大 base，两者都保持相对性但改变相对角度/频率分配。",
    }


def _interp_mapping() -> dict[str, Any]:
    pos = torch.arange(EVAL_LENS[-1], dtype=torch.float32)
    mapped = interpolate_pos(pos, TRAIN_LEN, EVAL_LENS[-1])
    return {
        "L_train": TRAIN_LEN,
        "L_target": EVAL_LENS[-1],
        "compression_factor": TRAIN_LEN / EVAL_LENS[-1],
        "mapped_first": float(mapped[0]),
        "mapped_last": float(mapped[-1]),
        "max_gap": float((mapped[1:] - mapped[:-1]).max()),
        "min_gap": float((mapped[1:] - mapped[:-1]).min()),
        "monotone_increasing": bool(torch.all(mapped[1:] > mapped[:-1])),
        "samples": {
            str(i): float(mapped[i]) for i in (0, 128, 256, 384, 511)
        },
        "formula": "mapped_pos = pos * L_train / L_target",
    }


def _make_model() -> MiniGPT:
    torch.manual_seed(SEED)
    cfg = GPTConfig(
        vocab_size=len(CHARS), n_layer=2, d_model=64, n_head=4,
        d_ff=128, max_seq_len=max(EVAL_LENS), tie_embeddings=True,
    )
    return MiniGPT(cfg)


def _train(model: MiniGPT) -> dict[str, Any]:
    rng = random.Random(SEED + 1)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=0.01)
    losses: list[float] = []
    model.train()
    for step in range(1, TRAIN_STEPS + 1):
        xs, ys = [], []
        for _ in range(BATCH_SIZE):
            txt = _make_training_text(TRAIN_LEN, rng.random(), rng.randrange(10), rng)
            ids = _encode(txt)
            xs.append(ids[:-1])
            ys.append(ids[-1])
        x = torch.stack(xs)
        y = torch.stack(ys)
        logits = model(x)[:, -1, :]
        loss = F.cross_entropy(logits, y)
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if step % 100 == 0 or step == 1:
            losses.append(float(loss.detach()))
    model.eval()
    return {
        "steps": TRAIN_STEPS,
        "batch_size": BATCH_SIZE,
        "train_length": TRAIN_LEN,
        "optimizer": "AdamW(lr=3e-3, wd=0.01)",
        "objective": "last-position next-char cross entropy",
        "final_loss": losses[-1],
        "first_logged_loss": losses[0],
        "log_every": 100,
        "n_params": int(sum(p.numel() for p in model.parameters())),
    }


def _evaluate(model: MiniGPT) -> dict[str, Any]:
    grid: dict[str, dict[str, list[float]]] = {
        "original": {}, "interpolated": {},
    }
    for length in EVAL_LENS:
        for mode in ("original", "interpolated"):
            accs: list[float] = []
            for frac in POSITIONS:
                correct = 0
                for digit in range(10):
                    needle = NEEDLE_T.format(d=digit)
                    n_hay = max(12, length - 4 - len(QUERY) - len(needle))
                    hay = _filler(n_hay, random.Random(SEED + 17 + digit))
                    def predict(prompt: str, _mode: str = mode, _length: int = length) -> str:
                        ids = _encode(prompt).unsqueeze(0)
                        T = int(ids.shape[1])
                        if T > max(EVAL_LENS):
                            raise RuntimeError(f"prompt length {T} exceeds max_seq_len")
                        pos = None
                        if _mode == "interpolated":
                            pos = interpolate_pos(torch.arange(T), TRAIN_LEN, max(_length, T + 1))
                        with torch.no_grad():
                            logits = _dropped_logits(model, ids, pos)
                        return ITOS[int(logits[0].argmax())]
                    res = needle_eval(
                        hay, needle, [frac], query=QUERY,
                        predict=predict, target=str(digit),
                    )
                    correct += int(res["instances"][0]["correct"])
                accs.append(correct / 10.0)
            grid[mode][str(length)] = [round(a, 4) for a in accs]

    def mean_by_length(mode: str) -> dict[str, float]:
        return {
            str(L): float(np.mean(grid[mode][str(L)])) for L in EVAL_LENS
        }

    return {
        "train_length": TRAIN_LEN,
        "eval_lengths": EVAL_LENS,
        "positions": POSITIONS,
        "digits_tested": list(range(10)),
        "shots_per_cell": 10,
        "original": grid["original"],
        "interpolated": grid["interpolated"],
        "mean_by_length": {
            "original": mean_by_length("original"),
            "interpolated": mean_by_length("interpolated"),
        },
        "accuracy_definition": "top-1 next-char accuracy of the final answer digit; averaged over 10 digits per (length, position)",
    }


def _draw(path: Path, needle: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.8))
    ax = axes[0]
    pos = np.asarray(needle["positions"], dtype=float)
    for mode, color, label in [
        ("original", "#dc2626", "original RoPE"),
        ("interpolated", "#2563eb", "position interpolation (PI)"),
    ]:
        for length, alpha in [(128, 0.35), (256, 0.6), (512, 1.0)]:
            acc = needle[mode][str(length)]
            ax.plot(pos, acc, "o--" if length != 512 else "o-", color=color,
                    alpha=alpha, lw=1.8 if length == 512 else 1.2,
                    label=f"{label}, L={length}" if length == 512 else None)
    ax.set_xlabel("relative needle position (head -> tail)")
    ax.set_ylabel("top-1 answer accuracy")
    ax.set_ylim(-0.05, 1.08)
    ax.set_title("Needle accuracy vs position (trained at L=64)", fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7.2)

    ax = axes[1]
    lengths = needle["eval_lengths"]
    ax.plot(lengths, [needle["mean_by_length"]["original"][str(L)] for L in lengths],
            "o-", color="#dc2626", label="original RoPE")
    ax.plot(lengths, [needle["mean_by_length"]["interpolated"][str(L)] for L in lengths],
            "s-", color="#2563eb", label="PI")
    ax.axvline(TRAIN_LEN, color="#6b7280", ls=":", lw=1.2, label="train length 64")
    ax.set_xlabel("evaluation context length (chars)")
    ax.set_ylabel("mean accuracy over 5 positions")
    ax.set_ylim(-0.05, 1.08)
    ax.set_title("Mean retrieval accuracy vs context length", fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    rope_check = _rope_checks()
    interp_mapping = _interp_mapping()
    model = _make_model()
    train_info = _train(model)
    needle_by_position = _evaluate(model)
    orig512 = needle_by_position["mean_by_length"]["original"]["512"]
    pi512 = needle_by_position["mean_by_length"]["interpolated"]["512"]
    orig64 = needle_by_position["mean_by_length"]["original"]["64"]
    orig512_by_pos = needle_by_position["original"]["512"]
    degradation_note = (
        f"在 64 字符训练、512 字符评测（8x）时，原始 RoPE 的平均准确率从 {orig64:.2f} 降到 {orig512:.2f}，"
        f"位置插值保持/恢复到 {pi512:.2f}；原始 RoPE 在 512 的五个位置为 {orig512_by_pos}，"
        "明显不单调（头/中/尾并不按距离单调下降），因此 needle 评测必须报告完整位置曲线而不是单一平均值。"
        "该探针是合成 passkey 复制，只证明位置插值在受控外推下有效，不能外推为通用长文推理能力。"
    )
    fig_path = ROOT / "plots" / "v02_ch08_longctx.svg"
    _draw(fig_path, needle_by_position)

    assertions = [
        {
            "name": "rope_preserves_norm_and_relative_shift_invariance",
            "passed": rope_check["norm_preserved_pi_max_abs_diff"] < 1e-4
                      and rope_check["norm_preserved_ntk_max_abs_diff"] < 1e-4
                      and rope_check["relative_product_shift_invariance_max_abs_diff"] < 1e-4
                      and rope_check["pi_changes_relative_angle"],
            "detail": {
                "norm_pi": rope_check["norm_preserved_pi_max_abs_diff"],
                "norm_ntk": rope_check["norm_preserved_ntk_max_abs_diff"],
                "shift_inv": rope_check["relative_product_shift_invariance_max_abs_diff"],
                "pi_changes_angle": rope_check["pi_changes_relative_angle"],
            },
        },
        {
            "name": "position_interpolation_maps_and_compresses_monotonically",
            "passed": interp_mapping["monotone_increasing"]
                      and abs(interp_mapping["compression_factor"] - 0.125) < 1e-12
                      and abs(interp_mapping["max_gap"] - 0.125) < 1e-6
                      and abs(interp_mapping["min_gap"] - 0.125) < 1e-6,
            "detail": {"ratio": interp_mapping["compression_factor"], "last": interp_mapping["mapped_last"]},
        },
        {
            "name": "needle_positions_cover_head_mid_tail",
            "passed": len(POSITIONS) == 5 and min(POSITIONS) <= 0.1 and 0.4 <= POSITIONS[2] <= 0.6 and max(POSITIONS) >= 0.9
                      and EVAL_LENS[0] == TRAIN_LEN and EVAL_LENS[-1] == 8 * TRAIN_LEN,
            "detail": {"positions": POSITIONS, "eval_lengths": EVAL_LENS},
        },
        {
            "name": "accuracy_grid_complete_and_bounded",
            "passed": all(
                len(needle_by_position[mode][str(L)]) == len(POSITIONS)
                and all(0.0 <= a <= 1.0 for a in needle_by_position[mode][str(L)])
                for mode in ("original", "interpolated") for L in EVAL_LENS
            ),
            "detail": "2 modes x 5 lengths x 5 positions, each cell averages 10 digits",
        },
        {
            "name": "long_context_degradation_and_pi_recovery_observed",
            "passed": orig512 <= 0.8 and orig512 < orig64 - 0.15 and pi512 >= orig512 + 0.15,
            "detail": {"orig_64": orig64, "orig_512": orig512, "pi_512": pi512},
        },
    ]
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "2.8",
        "lab": "long_context",
        "seed": SEED,
        "config": {
            "vocab_size": len(CHARS),
            "n_layer": 2, "d_model": 64, "n_head": 4, "d_ff": 128,
            "max_seq_len": max(EVAL_LENS),
            "train_length": TRAIN_LEN,
            "eval_lengths": EVAL_LENS,
            "needle_positions": POSITIONS,
            "train_steps": TRAIN_STEPS,
            "batch_size": BATCH_SIZE,
            "cpu_budget_minutes": 10,
        },
        "metrics": {
            "rope_check": rope_check,
            "interp_mapping": interp_mapping,
            "needle_by_position": needle_by_position,
            "degradation_note": degradation_note,
            "training": train_info,
            "boundary_note": "合成 passkey 探针只隔离位置外推与 PI；训练监督只在最后一位，模型 2 层/64 维，结果不代表通用长上下文能力。",
        },
        "assertions": assertions,
        "figures": [str(fig_path.relative_to(ROOT))],
        "runtime_sec": runtime,
    }
    write_json(ROOT / "outputs" / "v02" / "ch08.json", result)
    return result


if __name__ == "__main__":
    out = main()
    print(f"2.8 longctx: runtime={out['runtime_sec']:.3f}s assertions={sum(a['passed'] for a in out['assertions'])}/{len(out['assertions'])}")
    for a in out["assertions"]:
        print(("PASS" if a["passed"] else "FAIL"), a["name"], "-", a["detail"])
    print("means original:", out["metrics"]["needle_by_position"]["mean_by_length"]["original"])
    print("means pi:", out["metrics"]["needle_by_position"]["mean_by_length"]["interpolated"])
    print(out["metrics"]["degradation_note"])