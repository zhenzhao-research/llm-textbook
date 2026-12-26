"""附录 H.1 RL 最小前置 Lab：bandit baseline 方差与 8 步 GAE 断言。

运行：python -m labs.vH.h01_rl_prelim
输出：outputs/vH/h01_rl_prelim.json
CPU 预算：≤ 5 分钟。
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - np.max(z)
    e = np.exp(z)
    return e / e.sum()


def bandit_variance(seed: int = SEED, n_samples: int = 4000) -> dict:
    rng = np.random.default_rng(seed)
    mu = np.array([0.1, 0.3, 0.6, 0.9], dtype=np.float64)
    logits = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float64)
    p = softmax(logits)
    baseline = float(p @ mu)
    g_no = np.zeros((n_samples, 4), dtype=np.float64)
    g_base = np.zeros((n_samples, 4), dtype=np.float64)
    for i in range(n_samples):
        a = int(rng.choice(4, p=p))
        r = float(rng.binomial(1, mu[a]))  # Bernoulli 奖励，R∈{0,1}
        grad_logp = -p.copy()
        grad_logp[a] += 1.0
        g_no[i] = r * grad_logp
        g_base[i] = (r - baseline) * grad_logp
    var_no = float(np.mean(np.sum(g_no ** 2, axis=1)))
    var_base = float(np.mean(np.sum(g_base ** 2, axis=1)))
    return {
        "mu": mu.tolist(),
        "policy": p.tolist(),
        "baseline": baseline,
        "n_samples": n_samples,
        "grad_second_moment_no_baseline": var_no,
        "grad_second_moment_with_baseline": var_base,
        "variance_reduction_ratio": var_base / max(var_no, 1e-15),
        "mean_grad_norm_no_baseline": float(np.linalg.norm(g_no.mean(axis=0))),
        "mean_grad_norm_with_baseline": float(np.linalg.norm(g_base.mean(axis=0))),
    }


def gae_checks() -> dict:
    gamma, lam = 0.9, 1.0
    rewards = np.array([1.0, 0.0, 2.0, -1.0, 0.5, 1.5, 0.0, 0.25], dtype=np.float64)
    values = np.array([0.5, 0.2, 1.0, 0.0, 0.3, 0.8, 0.1, 0.2], dtype=np.float64)
    T = len(rewards)
    next_values = np.concatenate([values[1:], [0.0]])
    deltas = rewards + gamma * next_values - values

    def gae_lambda(lam_value: float) -> np.ndarray:
        adv = np.zeros(T, dtype=np.float64)
        running = 0.0
        for t in range(T - 1, -1, -1):
            running = deltas[t] + gamma * lam_value * running
            adv[t] = running
        return adv

    gae0 = gae_lambda(0.0)
    gae1 = gae_lambda(1.0)
    # 闭环：GAE(1) = G_t − V_t，其中 G_t = Σ_{l≥0} γ^l r_{t+l}
    returns = np.zeros(T, dtype=np.float64)
    running = 0.0
    for t in range(T - 1, -1, -1):
        running = rewards[t] + gamma * running
        returns[t] = running
    gae1_closed = returns - values
    gae0_err = float(np.max(np.abs(gae0 - deltas)))
    gae1_err = float(np.max(np.abs(gae1 - gae1_closed)))
    return {
        "gamma": gamma,
        "lambda": lam,
        "rewards": rewards.tolist(),
        "values": values.tolist(),
        "deltas": deltas.tolist(),
        "gae0": gae0.tolist(),
        "gae1": gae1.tolist(),
        "gae1_closed_form": gae1_closed.tolist(),
        "gae0_max_error": gae0_err,
        "gae1_max_error": gae1_err,
    }


def main() -> dict:
    t0 = time.perf_counter()
    bandit = bandit_variance()
    gae = gae_checks()
    assertions = [
        {
            "name": "baseline_reduces_gradient_second_moment",
            "expected": "with < without",
            "actual": [bandit["grad_second_moment_with_baseline"], bandit["grad_second_moment_no_baseline"]],
            "passed": bandit["grad_second_moment_with_baseline"] < bandit["grad_second_moment_no_baseline"],
        },
        {"name": "gae0_equals_delta", "expected": "<1e-10", "actual": gae["gae0_max_error"], "passed": gae["gae0_max_error"] < 1e-10},
        {"name": "gae1_equals_return_minus_value", "expected": "<1e-10", "actual": gae["gae1_max_error"], "passed": gae["gae1_max_error"] < 1e-10},
    ]
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "H.1",
        "seed": SEED,
        "config": {"n_arms": 4, "gamma": 0.9, "lambda_check": [0.0, 1.0], "T": 8},
        "metrics": {
            "bandit": bandit,
            "gae": gae,
        },
        "assertions": assertions,
        "runtime_sec": runtime,
    }
    write_json(ROOT / "outputs/vH/h01_rl_prelim.json", result)
    print(f"[H.1] wrote outputs/vH/h01_rl_prelim.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()