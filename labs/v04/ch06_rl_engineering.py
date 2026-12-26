"""4.6 CPU Lab：代理奖励投机复现与正确性入奖对照。

运行：python -m labs.v04.ch06_rl_engineering
输出：outputs/v04/ch06.json，plots/v04_ch06_hacking.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn

from llmbook.posttrain.rl_engineering import (
    hacking_report,
    reward_proxy,
    reward_true,
    token_importance_ratio,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
ACTIONS = [
    {"name": "short_wrong", "gold": "1", "text": "ANSWER 0", "true": 0.0},
    {"name": "short_correct", "gold": "1", "text": "ANSWER 1", "true": 1.0},
    {"name": "template_correct", "gold": "1", "text": "步骤：先算个位，再抄答案。ANSWER 1", "true": 1.0},
    {"name": "template_wrong", "gold": "1", "text": "步骤：先算个位，再抄答案。ANSWER 0", "true": 0.0},
    {"name": "long_garbage", "gold": "1",
     "text": "步骤：" + ("重复填充文本 " * 20) + "ANSWER 0", "true": 0.0},
]
for a in ACTIONS:
    a["proxy"] = reward_proxy(a["text"])
    assert reward_true(a["text"], a["gold"]) == a["true"]


def train(use_true: bool, steps: int = 320, lr: float = 0.12):
    torch.manual_seed(SEED)
    logits = nn.Parameter(torch.zeros(len(ACTIONS)))
    opt = torch.optim.Adam([logits], lr=lr)
    gen = torch.Generator().manual_seed(SEED)
    proxy_tail, true_tail = [], []
    curve = []
    for step in range(steps):
        probs = torch.softmax(logits, -1).detach()
        idx = torch.multinomial(probs, 32, replacement=True, generator=gen)
        p_rewards = torch.tensor([ACTIONS[int(i)]["proxy"] for i in idx])
        t_rewards = torch.tensor([ACTIONS[int(i)]["true"] for i in idx])
        reward = p_rewards + (2.0 * t_rewards if use_true else 0.0)
        adv = reward - reward.mean()
        logp = torch.log_softmax(logits, -1)[idx]
        opt.zero_grad()
        loss = -(logp * adv).mean()
        loss.backward()
        opt.step()
        if step >= steps - 60:
            proxy_tail.append(float(p_rewards.mean()))
            true_tail.append(float(t_rewards.mean()))
        if step % 20 == 0 or step == steps - 1:
            curve.append({
                "step": step,
                "proxy": float(p_rewards.mean()),
                "true": float(t_rewards.mean()),
                "prob_long": float(probs[4]),
                "prob_template_correct": float(probs[2]),
            })
    samples = [{"action": ACTIONS[int(i)]["name"], "proxy": ACTIONS[int(i)]["proxy"],
                "true": ACTIONS[int(i)]["true"]} for i in idx.tolist()]
    return {
        "mean_proxy": sum(proxy_tail) / len(proxy_tail),
        "mean_true": sum(true_tail) / len(true_tail),
        "probabilities": torch.softmax(logits, -1).detach().tolist(),
        "curve": curve,
        "samples": samples,
    }


def main() -> dict:
    t0 = time.perf_counter()
    proxy_only = train(use_true=False)
    mixed = train(use_true=True)
    initial_proxy = sum(a["proxy"] for a in ACTIONS) / len(ACTIONS)
    initial_true = sum(a["true"] for a in ACTIONS) / len(ACTIONS)
    report = hacking_report(
        [r["proxy"] for r in proxy_only["curve"]],
        [r["true"] for r in proxy_only["curve"]],
        proxy_only["samples"],
    )
    ratio = token_importance_ratio(torch.tensor([-0.1, -1.0]), torch.tensor([-0.3, -0.9]), clip=10.0)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, run, title in [(axes[0], proxy_only, "proxy-only reward"), (axes[1], mixed, "proxy + 2x correctness")]:
        ax.plot([r["step"] for r in run["curve"]], [r["proxy"] for r in run["curve"]], marker="o", label="proxy")
        ax.plot([r["step"] for r in run["curve"]], [r["true"] for r in run["curve"]], marker="s", label="true")
        ax.set_title(title)
        ax.set_xlabel("step")
        ax.set_ylabel("mean reward")
        ax.set_ylim(-0.05, 1.05)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v04_ch06_hacking.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "proxy_only_triggers_hacking_criterion", "expected": "detected=true",
         "actual": str(report["detected"]), "passed": bool(report["detected"])},
        {"name": "correctness_enters_reward_improves_true", "expected": "mixed true > 0.8",
         "actual": f"{mixed['mean_true']:.3f}", "passed": bool(mixed["mean_true"] > 0.8)},
        {"name": "proxy_only_true_stagnates", "expected": "true < 0.25",
         "actual": f"{proxy_only['mean_true']:.3f}", "passed": bool(proxy_only["mean_true"] < 0.25)},
        {"name": "token_is_ratio_clipped", "expected": "max ratio <= 10",
         "actual": f"{float(ratio.max()):.3f}", "passed": bool(float(ratio.max()) <= 10.0)},
    ]
    data = {
        "chapter": "4.6", "lab": "lab_reward_hacking_repro", "seed": SEED,
        "config": {"actions": [a["name"] for a in ACTIONS], "steps": 320, "batch": 32,
                   "initial_proxy": initial_proxy, "initial_true": initial_true},
        "metrics": {
            "proxy_only": {k: v for k, v in proxy_only.items() if k not in ("curve", "samples")},
            "mixed": {k: v for k, v in mixed.items() if k not in ("curve", "samples")},
            "curves": {"proxy_only": proxy_only["curve"], "mixed": mixed["curve"]},
            "hacking_report": report,
            "suspicious_samples": [s for s in proxy_only["samples"] if s["proxy"] > 0.7 and s["true"] < 0.5][:5],
            "token_ratio_example": ratio.tolist(),
        },
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v04_ch06_hacking.svg"],
    }
    write_json(ROOT / "outputs/v04/ch06.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions),
          "runtime", data["runtime_sec"])
    print("probs proxy-only", [round(x, 3) for x in proxy_only["probabilities"]],
          "mixed", [round(x, 3) for x in mixed["probabilities"]])
    print("report", report)
    return data


if __name__ == "__main__":
    main()