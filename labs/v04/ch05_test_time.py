"""4.5 CPU Lab：best-of-N、自洽投票与 ORM/PRM 排序。

运行：python -m labs.v04.ch05_test_time
输出：outputs/v04/ch05.json，plots/v04_ch05_test_time.svg
"""

from __future__ import annotations

import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from llmbook.posttrain.test_time import best_of_n, majority_vote, orm_score, prm_score, sample_n
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
NS = [1, 2, 4, 8]
N_PROBLEMS = 60
TRIALS = 40


def make_problem(a: int, b: int):
    gold = a + b
    candidates = [
        {"answer": str(gold), "steps": [f"{a}+{b}", f"={gold}", f"answer={gold}"], "valid": [True, True, True]},
        {"answer": str(max(0, gold - 1)), "steps": [f"{a}+{b}", f"={gold-1}", "check"], "valid": [True, False, False]},
        {"answer": str(gold + 1), "steps": [f"{a}+{b}", f"={gold+1}", "check"], "valid": [True, False, False]},
        {"answer": str(max(0, gold - 2)), "steps": [f"{a}+{b}", f"={gold}", f"answer={gold-1}"], "valid": [True, True, False]},
        {"answer": str(gold + 2), "steps": [f"{a}+{b}", f"={gold}", f"answer={gold+2}"], "valid": [True, True, False]},
    ]
    return {"gold": str(gold), "candidates": candidates,
            "probs": torch.tensor([0.40, 0.15, 0.15, 0.15, 0.15])}


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    random.seed(SEED)
    gen = torch.Generator().manual_seed(SEED)
    rng = random.Random(SEED)
    problems = [make_problem(rng.randint(3, 19), rng.randint(3, 19)) for _ in range(N_PROBLEMS)]

    metrics = {str(n): {"pass_at_n": [], "best_of_n_orm": [], "majority_vote": [], "mean_length": []} for n in NS}
    prm_rank_hits, prm_rank_total = 0, 0
    for n in NS:
        for trial in range(TRIALS):
            pass_hits = orm_hits = vote_hits = length_sum = 0
            for prob in problems:
                idxs = sample_n(prob["probs"], n, generator=gen)
                sampled = [prob["candidates"][i] for i in idxs]
                answers = [c["answer"] for c in sampled]
                pass_hits += int(any(orm_score(a, prob["gold"]) > 0 for a in answers))
                chosen = best_of_n(answers, lambda a: orm_score(a, prob["gold"]))
                orm_hits += int(orm_score(chosen, prob["gold"]) > 0)
                voted = majority_vote(answers)
                vote_hits += int(orm_score(voted, prob["gold"]) > 0)
                length_sum += sum(len(a) for a in answers) / n
            metrics[str(n)]["pass_at_n"].append(pass_hits / N_PROBLEMS)
            metrics[str(n)]["best_of_n_orm"].append(orm_hits / N_PROBLEMS)
            metrics[str(n)]["majority_vote"].append(vote_hits / N_PROBLEMS)
            metrics[str(n)]["mean_length"].append(length_sum / N_PROBLEMS)

    # PRM 排序诊断：对每题的 5 个候选按步骤有效率排序，检查正确候选是否唯一最高
    for prob in problems:
        scored = []
        for i, c in enumerate(prob["candidates"]):
            steps = c["steps"]
            verifier = lambda s, c=c: c["valid"][steps.index(s)] if s in steps else False
            prm = prm_score(steps, verifier)
            scored.append((prm, orm_score(c["answer"], prob["gold"]), i))
        max_prm = max(s[0] for s in scored)
        top = [s for s in scored if s[0] == max_prm]
        prm_rank_hits += int(len(top) == 1 and top[0][1] == 1.0)
        prm_rank_total += 1

    summary = {}
    for n in NS:
        d = metrics[str(n)]
        summary[str(n)] = {k: sum(v) / len(v) for k, v in d.items()}

    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    xs = NS
    ax.plot(xs, [summary[str(n)]["best_of_n_orm"] for n in NS], marker="o", label="best-of-N (ORM)")
    ax.plot(xs, [summary[str(n)]["majority_vote"] for n in NS], marker="s", label="self-consistency")
    ax.plot(xs, [0.4] * len(NS), linestyle=":", label="single-sample random baseline")
    ax.set_xscale("log", base=2)
    ax.set_xticks(NS)
    ax.set_xticklabels([str(n) for n in NS])
    ax.set_xlabel("N (samples per problem)")
    ax.set_ylabel("accuracy")
    ax.set_title("Test-time compute scaling (synthetic arithmetic)")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v04_ch05_test_time.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    p1, p2, p4, p8 = [summary[str(n)]["best_of_n_orm"] for n in NS]
    assertions = [
        {"name": "pass_rate_increases_with_n", "expected": "N=8 > N=1", "actual": f"{p8:.3f} > {p1:.3f}",
         "passed": bool(p8 > p1)},
        {"name": "self_consistency_beats_single", "expected": "vote@8 > single 0.40",
         "actual": f"{summary['8']['majority_vote']:.3f}",
         "passed": bool(summary["8"]["majority_vote"] > 0.40)},
        {"name": "diminishing_returns", "expected": "p8-p4 < p2-p1",
         "actual": f"{p8 - p4:.3f} < {p2 - p1:.3f}", "passed": bool((p8 - p4) < (p2 - p1))},
        {"name": "prm_ranks_correct_first", "expected": "> 0.95",
         "actual": f"{prm_rank_hits / prm_rank_total:.3f}",
         "passed": bool(prm_rank_hits / prm_rank_total > 0.95)},
    ]
    data = {
        "chapter": "4.5", "lab": "lab_test_time_compute", "seed": SEED,
        "config": {"n_problems": N_PROBLEMS, "trials": TRIALS, "N_values": NS,
                   "policy": "fixed categorical (p_correct=0.40)"},
        "metrics": {"by_n": summary, "prm_ranking_accuracy": prm_rank_hits / prm_rank_total,
                    "single_sample_baseline": 0.40},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v04_ch05_test_time.svg"],
    }
    write_json(ROOT / "outputs/v04/ch05.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions),
          "runtime", data["runtime_sec"])
    print(summary)
    return data


if __name__ == "__main__":
    main()