"""6.6 CPU Lab：toy 环境策略改进对比评测（规则 / 随机 / BC / REINFORCE）。

运行：python -m labs.v06.ch06_agent_rl
输出：outputs/v06/ch06.json，plots/v06_ch06_agent_rl.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.apps.agent_rl import (EvalHarness, RandomPolicy, RulePolicy, TrajectoryCollector,
                                   make_tasks, pass_at_k, train_bc, train_reinforce)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def main() -> dict:
    t0 = time.perf_counter()
    train_tasks, heldout = make_tasks()
    rule = RulePolicy()
    random_pol = RandomPolicy(SEED)
    rule_traj = TrajectoryCollector.collect(rule, train_tasks, seed=SEED)
    bc = train_bc(rule_traj, steps=500, seed=SEED)
    rl = train_reinforce(train_tasks, episodes=60, seed=SEED)

    results = {
        "rule": EvalHarness.evaluate(rule, heldout, k_samples=4, seed=SEED),
        "random": EvalHarness.evaluate(random_pol, heldout, k_samples=4, seed=SEED),
        "bc": EvalHarness.evaluate(bc, heldout, k_samples=4, seed=SEED),
        "reinforce": EvalHarness.evaluate(rl, heldout, k_samples=4, seed=SEED, stochastic=True),
    }
    # 规则在训练集上的 BC 拟合准确率（单步动作一致率）
    import torch
    X = torch.tensor([t["obs"] for t in rule_traj], dtype=torch.float32)
    y = torch.tensor([t["action"] for t in rule_traj], dtype=torch.long)
    with torch.no_grad():
        fit_acc = float((bc(X).argmax(-1) == y).float().mean().item())

    # 成本-效果点（代理 token = 8 * 步数），含训练成本折算的说明：这里只画推理成本
    cost_points = [{"policy": k, "cost_tokens_proxy": v["avg_tokens_proxy"], "success_rate": v["success_rate"],
                    "pass@4": v["pass@4"]} for k, v in results.items()]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    names = list(results)
    axes[0].bar(names, [results[k]["success_rate"] for k in names], color=["#5b8ff9", "#888", "#61ddaa", "#f6bd16"])
    axes[0].set_ylim(0, 1.05)
    axes[0].set_ylabel("held-out success rate")
    axes[0].set_title("policy comparison (16 held-out task instances)")
    for i, k in enumerate(names):
        axes[0].text(i, results[k]["success_rate"] + 0.02, f"{results[k]['success_rate']:.2f}", ha="center")
    axes[0].grid(axis="y", alpha=0.25)
    for k, marker in zip(names, ["o", "s", "^", "D"]):
        axes[1].scatter(results[k]["avg_steps"], results[k]["success_rate"], label=k, s=60, marker=marker)
    axes[1].set_xlabel("avg steps per episode (cost proxy)")
    axes[1].set_ylabel("success rate")
    axes[1].set_ylim(-0.05, 1.05)
    axes[1].set_title("cost-effectiveness")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig_path = ROOT / "plots/v06_ch06_agent_rl.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    # pass@k 公式单调性检查（固定 n=4, c=1..3）
    pk_ok = all(pass_at_k(4, c, 4) >= pass_at_k(4, c, 1) - 1e-12 for c in range(1, 4))
    assertions = [
        {"name": "rule_policy_solves_all", "expected": "rule success == 1.0",
         "actual": f"{results['rule']['success_rate']:.2f}", "passed": bool(results["rule"]["success_rate"] == 1.0)},
        {"name": "bc_beats_random", "expected": "bc success > random + 0.4 and bc >= 0.7",
         "actual": f"bc={results['bc']['success_rate']:.2f} random={results['random']['success_rate']:.2f}",
         "passed": bool(results["bc"]["success_rate"] > results["random"]["success_rate"] + 0.4
                        and results["bc"]["success_rate"] >= 0.7)},
        {"name": "pass_at_k_monotonic", "expected": "pass@4 >= pass@1 for counted trials",
         "actual": str(pk_ok) + f"; rl pass@4={results['reinforce']['pass@4']:.2f} pass@1={results['reinforce']['pass@1']:.2f}",
         "passed": bool(pk_ok)},
        {"name": "metrics_complete", "expected": "all policies report steps/calls/tokens/pass@k",
         "actual": str(all(all(k in v for k in ("avg_steps", "avg_tool_calls", "avg_tokens_proxy", "pass@1", "pass@4"))
                           for v in results.values())),
         "passed": bool(all(all(k in v for k in ("avg_steps", "avg_tool_calls", "avg_tokens_proxy", "pass@1", "pass@4"))
                            for v in results.values()))},
    ]
    data = {
        "chapter": "6.6", "lab": "lab_agent_rl", "seed": SEED,
        "config": {"grid": 4, "train_tasks": len(train_tasks), "heldout_tasks": len(heldout),
                   "bc_steps": 500, "rl_episodes": 60, "k_samples": 4,
                   "env": "ToyEnv 4x4 deterministic grid", "process_reward": "-0.02/step, -0.2 invalid, +1 goal"},
        "metrics": {"results": results, "bc_fit_accuracy": fit_acc, "cost_points": cost_points,
                    "note": "toy 环境不外推真实 LLM Agent；pass@k 为 k=4 采样口径"},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v06_ch06_agent_rl.svg"],
    }
    write_json(ROOT / "outputs/v06/ch06.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for k, v in results.items():
        print(k, v)
    print("fit_acc", fit_acc)
    return data


if __name__ == "__main__":
    main()