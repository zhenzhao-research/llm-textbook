"""4.8 CPU Lab：拒绝采样、任务向量合并与递归合成多样性。

运行：python -m labs.v04.ch08_synth_merge
输出：outputs/v04/ch08.json，plots/v04_ch08_synth_merge.svg
"""

from __future__ import annotations

import copy
import math
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
import torch.nn.functional as F

from llmbook.posttrain.synth_merge import (
    eval_tasks,
    merge_task_vectors,
    ngram_diversity,
    rejection_sample,
    task_vector,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
LAMBDAS = [0.0, 0.25, 0.5, 0.75, 1.0]


def make_task_data(n: int, task: str, seed: int):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 8, generator=g)
    if task == "A":
        y = (x[:, 0] > 0).long()              # classes 0/1
    elif task == "B":
        y = (x[:, 4] > 0).long()              # classes 0/1 (same head space)
    else:  # base task uses dims 2,3
        y = (x[:, 2] > 0).long() * 2 + (x[:, 3] > 0).long()
    return x, y


def model0(seed: int = SEED):
    torch.manual_seed(seed)
    return nn.Linear(8, 4)


def fit(model, x, y, steps=180, lr=0.02):
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    for _ in range(steps):
        opt.zero_grad()
        loss = F.cross_entropy(model(x), y)
        loss.backward()
        opt.step()
    return model


def teacher(problem: int, k: int) -> list[str]:
    a, b = divmod(problem, 10)
    gold = a + b
    cands = [str(gold), str(gold), str(max(0, gold - 1)), str(gold + 1)]
    rng = random.Random(SEED + problem + k)
    rng.shuffle(cands)
    return cands[:k]


def scorer(answer: str, problem: int) -> float:
    a, b = divmod(problem, 10)
    return float(answer == str(a + b))


def recursive_generation(seed: int = SEED):
    """模拟按阈值拒绝后的分布收缩：每代只保留概率不低于阈值的 token。"""
    alphabet = "ABCDEFGH"
    p = torch.tensor([0.22, 0.18, 0.15, 0.12, 0.10, 0.09, 0.08, 0.06])
    g = torch.Generator().manual_seed(seed)
    out = []
    for gen in range(3):
        probs = p.detach().clone()
        probs = probs / probs.sum()
        entropy = float(-(probs * torch.log(probs + 1e-12)).sum())
        idx = torch.multinomial(probs, 2000, replacement=True, generator=g)
        texts = ["".join(alphabet[int(i)] for _ in range(20)) for i in []]
        # 用 200 条长度 20 的样本统计字符 bigram 多样性
        seq = torch.multinomial(probs, 200 * 20, replacement=True, generator=g).reshape(200, 20)
        docs = ["".join(alphabet[int(t)] for t in row) for row in seq]
        div = ngram_diversity(docs, n=2)
        out.append({"generation": gen, "entropy": entropy, "ngram_diversity": div,
                    "support": int((probs > 0).sum())})
        order = torch.argsort(probs, descending=True)
        keep = torch.zeros_like(probs, dtype=torch.bool)
        keep[order[:4]] = True
        p = probs * keep
    return out


def main() -> dict:
    t0 = time.perf_counter()
    xb, yb = make_task_data(300, "base", SEED)
    xa, ya = make_task_data(300, "A", SEED + 1)
    xb_t, yb_t = make_task_data(300, "B", SEED + 2)
    eval_sets = {"A": make_task_data(100, "A", SEED + 11),
                 "B": make_task_data(100, "B", SEED + 12)}

    base = model0(SEED)
        # 复制基座后分别全参微调（仅用于提取任务向量的合成小模型）
    ft_a = fit(copy.deepcopy(base), xa, ya, steps=160, lr=0.08)
    ft_b = fit(copy.deepcopy(base), xb_t, yb_t, steps=160, lr=0.08)
    base_state = base.state_dict()
    tau_a = task_vector(base_state, ft_a.state_dict())
    tau_b = task_vector(base_state, ft_b.state_dict())
    base_eval = eval_tasks(base, eval_sets)
    a_eval = eval_tasks(ft_a, eval_sets)
    b_eval = eval_tasks(ft_b, eval_sets)

    sweep = []
    models_by_lambda = {}
    for lam in LAMBDAS:
        merged = model0(SEED)
        merged.load_state_dict(merge_task_vectors(base_state, [tau_a, tau_b], [lam, lam]))
        ev = eval_tasks(merged, eval_sets)
        sweep.append({"lambda": lam, **ev, "mean": 0.5 * (ev["A"] + ev["B"])})
        models_by_lambda[lam] = merged
    best = max(sweep, key=lambda r: r["mean"])

    # 拒绝采样数据构造
    problems = list(range(30))  # 0..29 -> 十位/个位解码出 0+0 等，覆盖 0..2 + 0..9
    raw_correct = sum(scorer(teacher(p, 4)[0], p) for p in problems)
    # 先展开全部候选再比较过滤前后正确率
    raw_pool = [(p, r) for p in problems for r in teacher(p, 4)]
    raw_acc = sum(scorer(r, p) for p, r in raw_pool) / len(raw_pool)
    filtered = rejection_sample(teacher, problems, scorer, k=4, threshold=0.5)
    filt_acc = sum(scorer(d["response"], d["problem"]) for d in filtered) / max(1, len(filtered))
    diversity = recursive_generation(SEED)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot([r["lambda"] for r in sweep], [r["A"] for r in sweep], marker="o", label="task A")
    axes[0].plot([r["lambda"] for r in sweep], [r["B"] for r in sweep], marker="s", label="task B")
    axes[0].set_xlabel("lambda (same for both task vectors, vs base)")
    axes[0].set_ylabel("accuracy")
    axes[0].set_title("Task-vector merge interference")
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=8)
    axes[1].plot([g["generation"] for g in diversity], [g["entropy"] for g in diversity],
                 marker="o", label="entropy")
    axes[1].plot([g["generation"] for g in diversity], [g["ngram_diversity"] for g in diversity],
                 marker="s", label="bigram diversity")
    axes[1].set_xlabel("synthetic generation")
    axes[1].set_title("Recursive synthetic collapse")
    axes[1].grid(alpha=0.25)
    axes[1].legend(fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v04_ch08_synth_merge.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "rejection_filter_improves_precision", "expected": "filtered acc > raw acc",
         "actual": f"{filt_acc:.3f} > {raw_acc:.3f}", "passed": bool(filt_acc > raw_acc)},
        {"name": "merge_retains_both_tasks", "expected": "best mean > 0.70",
         "actual": f"{best['mean']:.3f}", "passed": bool(best["mean"] > 0.70)},
        {"name": "merge_has_interference_not_free", "expected": "merged A <= specialized A and merged B <= specialized B",
         "actual": f"{best['A']:.3f}<={a_eval['A']:.3f}, {best['B']:.3f}<={b_eval['B']:.3f}",
         "passed": bool(best["A"] <= a_eval["A"] + 1e-9 and best["B"] <= b_eval["B"] + 1e-9)},
        {"name": "recursive_collapse_reduces_diversity", "expected": "gen2 entropy < gen0",
         "actual": f"{diversity[2]['entropy']:.3f} < {diversity[0]['entropy']:.3f}",
         "passed": bool(diversity[2]["entropy"] < diversity[0]["entropy"])},
    ]
    data = {
        "chapter": "4.8", "lab": "lab_synth_merge", "seed": SEED,
        "config": {"n_train_per_task": 300, "lambdas": LAMBDAS, "rejection_k": 4},
        "metrics": {
            "base_eval": base_eval, "task_a_specialized": a_eval, "task_b_specialized": b_eval,
            "merge_sweep": sweep, "best_lambda": best["lambda"],
            "rejection": {"raw_pool": len(raw_pool), "raw_accuracy": raw_acc,
                          "filtered_count": len(filtered), "filtered_accuracy": filt_acc},
            "recursive_generations": diversity,
            "task_interference": {"A_drop": a_eval["A"] - best["A"], "B_drop": b_eval["B"] - best["B"]},
        },
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v04_ch08_synth_merge.svg"],
    }
    write_json(ROOT / "outputs/v04/ch08.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions),
          "runtime", data["runtime_sec"])
    print(base_eval, a_eval, b_eval)
    print(sweep)
    print("rejection", raw_acc, filt_acc, len(filtered), "div", diversity)
    return data


if __name__ == "__main__":
    main()