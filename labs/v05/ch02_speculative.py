"""5.2 CPU Lab：投机解码模拟、接受率-加速比曲线与分布一致性。

运行：python -m labs.v05.ch02_speculative
输出：outputs/v05/ch02.json，plots/v05_ch02_speculative.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from llmbook.inference.speculative import (
    acceptance_prob,
    expected_accept_len,
    expected_speedup,
    verify_step,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
V = 8
DRAFT_COST = 0.15
VERIFY_COST = 1.0
MS = [1, 2, 4, 8]


def draft_from_teacher(pt: torch.Tensor, blend: float) -> torch.Tensor:
    uniform = torch.ones_like(pt) / pt.numel()
    return blend * pt + (1.0 - blend) * uniform


def one_token_accept_rate(pt: torch.Tensor, pd: torch.Tensor) -> float:
    return float(sum(float(pd[i]) * acceptance_prob(pt, pd, i) for i in range(len(pt))))


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    logits = torch.tensor([2.2, 1.8, 1.3, 0.9, 0.4, 0.1, -0.2, -0.6])
    pt = torch.softmax(logits, -1)
    gaps = {"close": 0.90, "medium": 0.65, "far": 0.35}
    grid = []
    for gap_name, blend in gaps.items():
        pd = draft_from_teacher(pt, blend)
        a = one_token_accept_rate(pt, pd)
        for m in MS:
            # 直接枚举前缀接受概率的解析期望（同分布假设下可分离）
            probs = [a] * m
            th = expected_speedup(probs, draft_cost=DRAFT_COST, verify_cost=VERIFY_COST)
            # 实际 Monte Carlo：逐轮采样草稿链并验证
            gen = torch.Generator().manual_seed(SEED)
            rounds = 700
            total_tokens = total_acc = 0
            for _ in range(rounds):
                draft = torch.multinomial(pd, m, replacement=True, generator=gen).tolist()
                accepted = []
                for tok in draft:
                    u = float(torch.rand(1, generator=gen).item())
                    if u <= acceptance_prob(pt, pd, tok):
                        accepted.append(tok)
                    else:
                        break
                # 被拒绝时补一个 residual token；为简洁这里用教师分布重采样
                total_tokens += len(accepted) + 1
                total_acc += len(accepted)
            actual = total_tokens / rounds / (m * DRAFT_COST + VERIFY_COST)
            grid.append({
                "gap": gap_name, "blend": blend, "m": m,
                "single_token_accept": a,
                "full_chain_accept": a ** m,
                "expected_tokens": expected_accept_len(probs),
                "theoretical_speedup": th,
                "simulated_tokens_per_round": total_tokens / rounds,
                "simulated_speedup": actual,
                "empirical_accept_rate": total_acc / (rounds * m),
            })

    # 分布一致性：单步草稿-验证输出的经验分布 vs 教师分布
    pd_close = draft_from_teacher(pt, 0.90)
    gen = torch.Generator().manual_seed(SEED + 1)
    counts = torch.zeros(V)
    n_rounds = 6000
    for _ in range(n_rounds):
        tok = int(torch.multinomial(pd_close, 1, generator=gen).item())
        u = float(torch.rand(1, generator=gen).item())
        if u <= acceptance_prob(pt, pd_close, tok):
            out = tok
        else:
            residual = torch.clamp(pt - pd_close, min=0.0)
            if residual.sum() <= 0:
                residual = pt
            out = int(torch.multinomial(residual / residual.sum(), 1, generator=gen).item())
        counts[out] += 1
    empirical = counts / counts.sum()
    tv_distance = float(0.5 * (empirical - pt).abs().sum())

    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    for gap_name in gaps:
        rows = [r for r in grid if r["gap"] == gap_name]
        ax.plot([r["m"] for r in rows], [r["simulated_speedup"] for r in rows],
                marker="o", label=f"{gap_name} (sim)")
        ax.plot([r["m"] for r in rows], [r["theoretical_speedup"] for r in rows],
                linestyle="--", alpha=0.6)
    ax.axhline(1.0, color="grey", linestyle=":", label="no speedup")
    ax.set_xscale("log", base=2)
    ax.set_xticks(MS)
    ax.set_xticklabels([str(m) for m in MS])
    ax.set_xlabel("draft length m")
    ax.set_ylabel("speedup over verification-only")
    ax.set_title("Speculative decoding: speedup net of draft/verify cost")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v05_ch02_speculative.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    close_m4 = next(r for r in grid if r["gap"] == "close" and r["m"] == 4)
    far_m4 = next(r for r in grid if r["gap"] == "far" and r["m"] == 4)
    best = max(grid, key=lambda r: r["simulated_speedup"])
    worst_m8 = min(r["simulated_speedup"] for r in grid if r["m"] == 8)
    assertions = [
        {"name": "distribution_preserved", "expected": "TV distance < 0.05",
         "actual": f"{tv_distance:.4f}", "passed": bool(tv_distance < 0.05)},
        {"name": "close_draft_beats_baseline", "expected": "m=4 speedup > 1.2",
         "actual": f"{close_m4['simulated_speedup']:.3f}",
         "passed": bool(close_m4["simulated_speedup"] > 1.2)},
        {"name": "far_draft_slower_than_close", "expected": "far m=4 < close m=4",
         "actual": f"{far_m4['simulated_speedup']:.3f} < {close_m4['simulated_speedup']:.3f}",
         "passed": bool(far_m4["simulated_speedup"] < close_m4["simulated_speedup"])},
        {"name": "long_draft_can_fall_below_best", "expected": "min m=8 speedup < best speedup",
         "actual": f"{worst_m8:.3f} < {best['simulated_speedup']:.3f}",
         "passed": bool(worst_m8 < best["simulated_speedup"])},
    ]
    data = {
        "chapter": "5.2", "lab": "lab_speculative_decoding", "seed": SEED,
        "config": {"vocab": V, "draft_cost": DRAFT_COST, "verify_cost": VERIFY_COST,
                   "m_values": MS, "gaps": gaps},
        "metrics": {
            "grid": grid,
            "best": best,
            "distribution_tv_distance": tv_distance,
            "empirical_distribution": empirical.tolist(),
            "teacher_distribution": pt.tolist(),
        },
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v05_ch02_speculative.svg"],
    }
    write_json(ROOT / "outputs/v05/ch02.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions),
          "runtime", data["runtime_sec"], "TV", tv_distance)
    for r in grid:
        print(r["gap"], r["m"], round(r["simulated_speedup"], 3), round(r["theoretical_speedup"], 3))
    return data


if __name__ == "__main__":
    main()