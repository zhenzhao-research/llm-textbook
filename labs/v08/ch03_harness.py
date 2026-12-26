"""8.3 CPU Lab：可复现 harness、规则 judge、κ、位置偏差与 Pareto 前沿。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.eval.harness import cohens_kappa, pareto_front, position_bias, rule_judge, run_eval
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 7

KW1 = ["因为", "所以", "步骤", "例子"]
KW2 = ["因此", "结果"]


def make_answer(n1: int, n2: int, filler: str) -> str:
    parts = KW1[:n1] + KW2[:n2]
    return ("，".join(parts) + "。" + filler) if parts else filler


def profile(i: int) -> tuple[tuple[int, int], tuple[int, int]]:
    """80 对：(3,2) vs (1,1) 30 对中 15 A 优 15 B 优；(.25 差) 20 对；(.5 差) 10 对；相同 10 对。"""
    if i < 15:
        return (3, 2), (1, 1)
    if i < 30:
        return (1, 1), (3, 2)
    if i < 40:
        return (1, 1), (2, 0)      # 0.75 vs 0.50
    if i < 50:
        return (2, 0), (1, 1)
    if i < 55:
        return (1, 1), (1, 0)      # 0.75 vs 0.25
    if i < 60:
        return (1, 0), (1, 1)
    return (1, 1), (1, 1)          # 10 identical -> tie


def main() -> dict:
    t0 = time.perf_counter()
    dims = [{"name": "structure", "weight": 1.0, "keywords": KW1},
            {"name": "reasoning", "weight": 1.0, "keywords": KW2}]
    rubric = {"dimensions": dims, "penalties": [], "first_position_bonus": 0.0}
    biased = {**rubric, "first_position_bonus": 0.55}

    dataset = []
    for i in range(80):
        pa, pb = profile(i)
        dataset.append({"id": f"pair-{i:03d}", "prompt": f"回答问题 {i}",
                        "answers": {"a": make_answer(*pa, f"答案甲{i}"), "b": make_answer(*pb, f"答案乙{i}")}})

    # 模拟人工：按 quality 真值得 A/B/tie，另对 8 条非 tie 大差异样本注错
    truth = []
    for i in range(80):
        pa, pb = profile(i)
        sa = pa[0] * 0.25 + pa[1] * 0.5; sb = pb[0] * 0.25 + pb[1] * 0.5
        truth.append("A" if sa > sb + 1e-9 else "B" if sb > sa + 1e-9 else "tie")
    human = list(truth)
    for j in (0, 2, 4, 16, 18, 20, 32, 44):
        human[j] = "B" if truth[j] == "A" else ("A" if truth[j] == "B" else "tie")

    responder = lambda item: {"response": rule_judge(item["answers"], rubric)}  # noqa: E731
    rows1 = run_eval(dataset, responder, seed=SEED)
    rows2 = run_eval(dataset, responder, seed=SEED)
    preds = [r["response"] for r in rows1]
    reproducible = [r["response"] for r in rows1] == [r["response"] for r in rows2]
    agreement = sum(p == h for p, h in zip(preds, human)) / len(preds)
    kappa = cohens_kappa(preds, human)
    acc = sum(p == t for p, t in zip(preds, truth)) / len(preds)

    # 位置偏差：同一批题，原顺序 vs 交换顺序（rubric 带 first_position_bonus=0.55）
    ch_ab = [rule_judge(it["answers"], biased) for it in dataset]
    ch_ba = [rule_judge({"a": it["answers"]["b"], "b": it["answers"]["a"]}, biased) for it in dataset]
    pref_ab = [c == "A" for c in ch_ab]   # 原顺序下是否偏好原 A 内容
    pref_ba = [c == "B" for c in ch_ba]   # 交换后标签 B 才代表原 A 内容胜
    bias = position_bias(pref_ab, pref_ba)
    biased_acc = sum(c == t for c, t in zip(ch_ab, truth)) / len(truth)
    unbiased_acc = acc

    effect = [0.62, 0.71, 0.74, 0.78, 0.80, 0.76, 0.84, 0.70]
    cost = [0.1, 0.2, 0.35, 0.5, 0.9, 0.45, 1.6, 0.3]
    names = [f"M{i}" for i in range(len(effect))]
    front = pareto_front(effect, cost)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].scatter(cost, effect, c=["#d62728" if i in front else "#bbbbbb" for i in range(len(cost))], zorder=3)
    for i, (x, y) in enumerate(zip(cost, effect)):
        axes[0].annotate(names[i], (x, y), textcoords="offset points", xytext=(4, 4), fontsize=8)
    fx = [cost[i] for i in front]; fy = [effect[i] for i in front]
    axes[0].plot(fx, fy, "--", color="#d62728", alpha=0.6)
    axes[0].set_xlabel("inference cost (relative)"); axes[0].set_ylabel("effect score"); axes[0].set_title("cost-effect Pareto front")
    axes[0].grid(alpha=0.25)
    axes[1].bar(["unbiased", "biased"], [unbiased_acc, biased_acc], color=["#4c78a8", "#f58518"])
    axes[1].set_ylim(0, 1.05); axes[1].set_ylabel("agreement with truth"); axes[1].set_title("position bonus 0.55 hurts accuracy")
    for x, v in enumerate([unbiased_acc, biased_acc]):
        axes[1].text(x, v + 0.02, f"{v:.3f}", ha="center", fontsize=9)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v08_ch03_harness.svg"); plt.close(fig)

    assertions = [
        {"name": "harness_reproducible_metadata", "expected": "同 seed 两次输出一致；每行含 prompt/response/meta.seed",
         "actual": f"{len(rows1)} rows, reproducible={reproducible}, keys={sorted(rows1[0].keys())}",
         "passed": bool(reproducible and len(rows1) == 80 and all("seed" in r["meta"] for r in rows1))},
        {"name": "judge_human_agreement", "expected": "无偏 judge 与含噪人工标签 agreement≥0.85 且 κ≥0.7",
         "actual": f"agreement={agreement:.4f}, kappa={kappa:.4f}, judge_acc={acc:.4f}",
         "passed": bool(agreement >= 0.85 and kappa >= 0.7)},
        {"name": "position_bias_detected", "expected": "交换顺序翻转率>0.3 且带偏 judge 准确率低于无偏",
         "actual": f"bias={bias}, biased_acc={biased_acc:.3f}, unbiased_acc={unbiased_acc:.3f}",
         "passed": bool(bias["flip_rate"] > 0.3 and biased_acc < unbiased_acc)},
        {"name": "pareto_front_correct", "expected": "[0,1,2,5,3,4,6] 且不含被支配点 7",
         "actual": f"front={front}",
         "passed": bool(front == [0, 1, 2, 5, 3, 4, 6])},
    ]
    data = {
        "chapter": "8.3", "lab": "harness_judge_bias_pareto", "seed": SEED,
        "config": {"n_pairs": 80, "first_position_bonus_biased": 0.55, "human_noise_indices": [0, 2, 4, 16, 18, 20, 32, 44]},
        "metrics": {"n": 80, "agreement": agreement, "kappa": kappa, "judge_truth_accuracy": acc,
                    "unbiased_accuracy": unbiased_acc, "biased_accuracy": biased_acc,
                    "position_bias": bias, "position_bias_pairs": {"flipped": bias["flip_count"], "n": 80},
                    "pareto": {"names": names, "effect": effect, "cost": cost, "front_indices": front,
                               "front_names": [names[i] for i in front]},
                    "reproducible": reproducible},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v08_ch03_harness.svg"],
    }
    write_json(ROOT / "outputs/v08/ch03.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print("agreement", agreement, "kappa", kappa, "bias", bias, "biased_acc", biased_acc, "front", front)
    return data


if __name__ == "__main__":
    main()