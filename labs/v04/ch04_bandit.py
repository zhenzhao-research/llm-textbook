"""4.4 Lab A：bandit 上的序列级优势（REINFORCE / RLOO / GRPO）。

运行：python -m labs.v04.ch04_bandit
输出：outputs/v04/ch04_bandit.json，plots/v04_ch04_bandit_reward.svg
CPU 预算：≤ 10 分钟。
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - np.max(z)
    e = np.exp(z)
    return e / e.sum()


def advantages(rewards: np.ndarray, kind: str, eps: float = 1e-8) -> np.ndarray:
    G = len(rewards)
    if kind == "none":
        return rewards.copy()
    if kind == "rloo":
        if G < 2:
            raise ValueError("RLOO 需要 G>=2")
        return (G * rewards - rewards.sum()) / (G - 1)
    if kind == "grpo_mean":
        return rewards - rewards.mean()
    if kind == "grpo_std":
        return (rewards - rewards.mean()) / (rewards.std() + eps)
    raise ValueError(f"未知 baseline_type: {kind}")


def run_once(
    G: int,
    baseline_type: str,
    seed: int,
    n_steps: int = 200,
    lr: float = 0.15,
    mu: np.ndarray | None = None,
) -> dict:
    rng = np.random.default_rng(seed)
    if mu is None:
        mu = np.linspace(0.1, 0.9, 8)
    theta = np.zeros(len(mu), dtype=np.float64)
    rewards_hist = []
    grad_sq_hist = []
    best_prob_hist = []
    for _ in range(n_steps):
        p = softmax(theta)
        actions = rng.choice(len(mu), size=G, p=p)
        # 奖励 = 隐藏均值 + 高斯噪声，裁剪到 [0,1]
        r = np.clip(mu[actions] + rng.normal(0.0, 0.15, size=G), 0.0, 1.0)
        adv = advantages(r, baseline_type)
        grad = np.zeros_like(theta)
        for a, ad in zip(actions, adv):
            onehot = np.zeros_like(theta)
            onehot[a] = 1.0
            grad += ad * (onehot - p) / G
        theta += lr * grad
        rewards_hist.append(float(r.mean()))
        grad_sq_hist.append(float(np.sum(grad ** 2)))
        best_prob_hist.append(float(p[-1]))
    last = slice(max(0, n_steps - 50), n_steps)
    p_final = softmax(theta)
    return {
        "G": G,
        "baseline_type": baseline_type,
        "seed": seed,
        "reward_mean": float(np.mean(rewards_hist[last])),
        "reward_var": float(np.var(rewards_hist[last])),
        "grad_second_moment": float(np.mean(grad_sq_hist)),
        "best_arm_prob_last": float(np.mean(best_prob_hist[last])),
        "arm_mix": p_final.tolist(),
        "reward_curve": rewards_hist,
    }


def main() -> dict:
    t0 = time.perf_counter()
    baseline_types = ["none", "rloo", "grpo_mean", "grpo_std"]
    results = []
    for G in (2, 4, 8):
        for btype in baseline_types:
            for seed in (SEED, SEED + 1):
                results.append(run_once(G=G, baseline_type=btype, seed=seed))

    def mean_metric(G, btype, key):
        vals = [r[key] for r in results if r["G"] == G and r["baseline_type"] == btype]
        return float(np.mean(vals))

    primary = run_once(G=4, baseline_type="grpo_std", seed=SEED)
    # 汇总时去掉曲线，避免 JSON 过长
    compact = [{k: v for k, v in r.items() if k != "reward_curve"} for r in results]

    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for btype in baseline_types:
        runs = [r for r in results if r["G"] == 4 and r["baseline_type"] == btype]
        curve = np.mean([r["reward_curve"] for r in runs], axis=0)
        # 滑动平均让趋势清楚
        kernel = np.ones(15) / 15
        smooth = np.convolve(curve, kernel, mode="valid")
        ax.plot(np.arange(len(smooth)) + 14, smooth, label=btype)
    ax.set_xlabel("Step")
    ax.set_ylabel("Mean reward (moving average)")
    ax.set_title("Bandit: group-relative advantages (G=4, 2 seeds)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig_path = plots_dir / "v04_ch04_bandit_reward.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    # 判定：G=4 下，带组内基线的梯度二阶矩低于无基线；G=8 的 grpo_mean 梯度二阶矩低于 G=2
    gsm = {b: mean_metric(4, b, "grad_second_moment") for b in baseline_types}
    g2_grpo = mean_metric(2, "grpo_mean", "grad_second_moment")
    g8_grpo = mean_metric(8, "grpo_mean", "grad_second_moment")
    rmean = {b: mean_metric(4, b, "reward_mean") for b in baseline_types}

    assertions = [
        {
            "name": "G4_mean_baseline_reduces_grad_second_moment",
            "expected": "grpo_mean < none",
            "actual": [gsm["grpo_mean"], gsm["none"]],
            "passed": gsm["grpo_mean"] < gsm["none"],
        },
        {
            "name": "G4_rloo_reduces_grad_second_moment",
            "expected": "rloo < none",
            "actual": [gsm["rloo"], gsm["none"]],
            "passed": gsm["rloo"] < gsm["none"],
        },
        {
            "name": "G8_grad_second_moment_lt_G2",
            "expected": "grpo_mean G8 < G2",
            "actual": [g8_grpo, g2_grpo],
            "passed": g8_grpo < g2_grpo,
        },
        {
            "name": "G4_baseline_improves_reward_mean",
            "expected": "grpo_std > none",
            "actual": [rmean["grpo_std"], rmean["none"]],
            "passed": rmean["grpo_std"] > rmean["none"],
        },
    ]
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "4.4",
        "lab": "bandit",
        "seed": SEED,
        "config": {"K": 8, "G_values": [2, 4, 8], "baseline_types": baseline_types, "n_steps": 200, "lr": 0.15},
        "metrics": {
            # 兼容 4.4 Lab A 的顶层字段（primary = G=4 / grpo_std / seed 42）
            "reward_mean": primary["reward_mean"],
            "reward_var": primary["reward_var"],
            "arm_mix": primary["arm_mix"],
            "G": primary["G"],
            "baseline_type": primary["baseline_type"],
            "grad_second_moment": primary["grad_second_moment"],
            "best_arm_prob_last": primary["best_arm_prob_last"],
            "aggregate": {
                "G4_grad_second_moment": gsm,
                "G4_reward_mean": rmean,
                "G2_grpo_grad_second_moment": g2_grpo,
                "G8_grpo_grad_second_moment": g8_grpo,
            },
            "runs": compact,
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(fig_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v04/ch04_bandit.json", result)
    print(f"[4.4-A] wrote outputs/v04/ch04_bandit.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()