"""4.2 CPU Lab：Bradley–Terry 奖励模型与带 KL 的简化 PPO bandit。

运行：python -m labs.v04.ch02_reward_ppo
输出：outputs/v04/ch02.json，plots/v04_ch02_reward_ppo.svg
"""

from __future__ import annotations

import math
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn

from llmbook.posttrain.ppo import bt_loss, compute_advantage, kl_penalty, ppo_loss
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_PAIRS = 300
N_ARM = 4
ARM_QUALITY = torch.tensor([0.30, 0.50, 0.55, 0.45])
ARM_LENGTH = torch.tensor([1.0, 2.0, 4.0, 8.0])


def make_pairs(n: int, seed: int = SEED):
    rng = random.Random(seed)
    meta = []
    for i in range(n):
        qw, ql = rng.uniform(0.0, 1.0), rng.uniform(0.0, 1.0)
        lw, ll = rng.choice([1, 2, 3, 4]), rng.choice([1, 2, 3, 4])
        if i % 9 == 0:  # 等质量异长对，用于长度偏置诊断
            ql = qw
            if lw == ll:
                ll = 4 if lw < 4 else 1
        uw, ul = qw + 0.10 * lw, ql + 0.10 * ll
        if uw < ul or (abs(uw - ul) < 1e-12 and i % 2):
            qw, ql, lw, ll = ql, qw, ll, lw
        label_noise = (i < 240 and rng.random() < 0.08)
        if label_noise:
            qw, ql, lw, ll = ql, qw, ll, lw
        meta.append({"qw": qw, "ql": ql, "lw": lw, "ll": ll, "noisy": label_noise})
    xw = torch.tensor([[m["qw"], m["lw"] / 4] for m in meta], dtype=torch.float32)
    xl = torch.tensor([[m["ql"], m["ll"] / 4] for m in meta], dtype=torch.float32)
    return xw, xl, meta


def train_rm(xw, xl, steps: int = 300, lr: float = 0.08):
    torch.manual_seed(SEED)
    w = nn.Parameter(torch.zeros(2))
    opt = torch.optim.Adam([w], lr=lr)
    for _ in range(steps):
        opt.zero_grad()
        loss = bt_loss(xw @ w, xl @ w)
        loss.backward()
        opt.step()
    return w.detach(), float(loss.detach())


def eval_rm(w, xw, xl) -> float:
    return float(((xw @ w) > (xl @ w)).float().mean())


class BanditPPO:
    def __init__(self, kl_beta: float):
        self.logits = nn.Parameter(torch.zeros(N_ARM))
        self.kl_beta = kl_beta
        self.opt = torch.optim.Adam([self.logits], lr=0.12)
        self.ref_logits = torch.tensor([-0.20 * float(x) for x in ARM_LENGTH])

    def policy_logp(self, actions):
        logp_all = torch.log_softmax(self.logits, dim=-1)
        return logp_all[actions]

    def step(self, gen: torch.Generator, batch: int = 32):
        probs = torch.softmax(self.logits, dim=-1).detach()
        actions = torch.multinomial(probs, batch, replacement=True, generator=gen)
        noise = torch.randn(batch, generator=gen) * 0.08
        rewards = ARM_QUALITY[actions] + 0.10 * ARM_LENGTH[actions] + noise
        if torch.rand(1, generator=gen).item() < 0.15:
            rewards = rewards - 0.25  # 偶发全局低回报，检验 baseline
        baseline = rewards.mean().detach()
        adv = compute_advantage(rewards, baseline)
        logp_new = self.policy_logp(actions)
        logp_old = logp_new.detach()
        logp_ref = torch.log_softmax(self.ref_logits, dim=-1)[actions]
        self.opt.zero_grad()
        loss = ppo_loss(logp_new, logp_old, adv, clip_eps=0.2)
        logp_all = torch.log_softmax(self.logits, dim=-1)
        logp_ref_all = torch.log_softmax(self.ref_logits, dim=-1)
        probs_now = torch.softmax(self.logits, dim=-1)
        kl_exact = (probs_now * (logp_all - logp_ref_all)).sum()
        if self.kl_beta > 0:
            loss = loss + self.kl_beta * kl_exact
        loss.backward()
        self.opt.step()
        with torch.no_grad():
            ratio = torch.exp(logp_new - logp_old)
            clip_frac = float(((ratio < 0.8) | (ratio > 1.2)).float().mean())
            kl = float(kl_exact.detach())
        return {
            "reward": float(rewards.mean()),
            "kl": kl,
            "length": float(ARM_LENGTH[actions].mean()),
            "clip_fraction": clip_frac,
        }


def run_bandit(beta: float, steps: int = 260):
    torch.manual_seed(SEED)
    rng = torch.Generator().manual_seed(SEED)
    agent = BanditPPO(beta)
    rows = []
    for s in range(steps):
        rows.append(agent.step(rng))
        if s in (0, steps // 4, steps // 2, 3 * steps // 4, steps - 1):
            rows[-1]["step"] = s
    tail = rows[-60:]
    return agent, {
        "mean_reward": sum(r["reward"] for r in tail) / len(tail),
        "mean_kl": sum(r["kl"] for r in tail) / len(tail),
        "mean_length": sum(r["length"] for r in tail) / len(tail),
        "clip_fraction": sum(r["clip_fraction"] for r in tail) / len(tail),
        "curve": rows,
        "probs": torch.softmax(agent.logits, -1).detach().tolist(),
    }


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    random.seed(SEED)
    xw, xl, meta = make_pairs(N_PAIRS, SEED)
    w, rm_train_loss = train_rm(xw[:240], xl[:240])
    rm_valid = eval_rm(w, xw[240:], xl[240:])
    equal_quality = [i for i, m in enumerate(meta) if abs(m["qw"] - m["ql"]) < 1e-9]
    len_diffs = torch.tensor([meta[i]["lw"] - meta[i]["ll"] for i in equal_quality], dtype=torch.float32)
    score_diffs = (xw[equal_quality] @ w - xl[equal_quality] @ w)
    if len(equal_quality) > 2 and float(len_diffs.std()) > 1e-6 and float(score_diffs.std()) > 1e-8:
        len_corr = float(torch.corrcoef(torch.stack([len_diffs, score_diffs]))[0, 1])
    else:
        len_corr = 0.0

    _, base = run_bandit(0.0, steps=260)
    _, kl_on = run_bandit(0.4, steps=260)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot([r["step"] for r in base["curve"] if "step" in r],
                 [r["reward"] for r in base["curve"] if "step" in r], marker="o", label="PPO (KL off)")
    axes[0].plot([r["step"] for r in kl_on["curve"] if "step" in r],
                 [r["reward"] for r in kl_on["curve"] if "step" in r], marker="s", label="PPO (KL on)")
    axes[0].set_title("bandit reward (tail mean in JSON)")
    axes[0].set_xlabel("step")
    axes[0].set_ylabel("mean reward")
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=8)
    axes[1].plot([r["step"] for r in base["curve"] if "step" in r],
                 [r["length"] for r in base["curve"] if "step" in r], marker="o", label="KL off length")
    axes[1].plot([r["step"] for r in kl_on["curve"] if "step" in r],
                 [r["length"] for r in kl_on["curve"] if "step" in r], marker="s", label="KL on length")
    axes[1].set_title("chosen arm length")
    axes[1].set_xlabel("step")
    axes[1].set_ylabel("mean length")
    axes[1].grid(alpha=0.25)
    axes[1].legend(fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v04_ch02_reward_ppo.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "rm_holdout_accuracy", "expected": "> 0.70", "actual": f"{rm_valid:.3f}",
         "passed": bool(rm_valid > 0.70)},
        {"name": "ppo_kl_on_reduces_drift", "expected": "mean_kl_on < mean_kl_off",
         "actual": f"{kl_on['mean_kl']:.4f} < {base['mean_kl']:.4f}",
         "passed": bool(kl_on["mean_kl"] < base["mean_kl"])},
        {"name": "ppo_kl_on_stabilizes_length", "expected": "length_on < length_off",
         "actual": f"{kl_on['mean_length']:.3f} < {base['mean_length']:.3f}",
         "passed": bool(kl_on["mean_length"] < base["mean_length"])},
        {"name": "ppo_improves_reward", "expected": "tail reward > initial reward",
         "actual": f"{base['mean_reward']:.3f} > {base['curve'][0]['reward']:.3f}",
         "passed": bool(base["mean_reward"] > base["curve"][0]["reward"])},
    ]
    data = {
        "chapter": "4.2",
        "lab": "lab_reward_mini_ppo",
        "seed": SEED,
        "config": {"n_pairs": N_PAIRS, "n_train": 240, "n_valid": 60, "arms": N_ARM,
                   "kl_beta": 0.4, "ppo_steps": 260},
        "metrics": {
            "rm_weights": w.tolist(),
            "rm_train_loss": rm_train_loss,
            "rm_holdout_accuracy": rm_valid,
            "rm_length_bias_corr_equal_quality": len_corr,
            "ppo_kl_off": {k: v for k, v in base.items() if k != "curve"},
            "ppo_kl_on": {k: v for k, v in kl_on.items() if k != "curve"},
            "curves": {"kl_off": [r for r in base["curve"] if "step" in r],
                       "kl_on": [r for r in kl_on["curve"] if "step" in r]},
        },
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v04_ch02_reward_ppo.svg"],
    }
    write_json(ROOT / "outputs/v04/ch02.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions),
          "runtime", data["runtime_sec"])
    print("RM acc", rm_valid, "len corr", len_corr)
    print("KL on/off", kl_on["mean_kl"], base["mean_kl"], "len", kl_on["mean_length"], base["mean_length"])
    return data


if __name__ == "__main__":
    main()