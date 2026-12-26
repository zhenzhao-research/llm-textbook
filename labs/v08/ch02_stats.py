"""8.2 CPU Lab：Wilson/bootstrap 区间、McNemar/配对置换、Holm/BH 与 pass@k。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.eval.stats import (bh_fdr, bootstrap_ci, holm, mcnemar, paired_permutation_test, pass_at_k,
                                required_sample_size, wilson_interval)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def main() -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)
    n = 200
    # 构造配对对错：both correct 110, both wrong 50, A-only 30, B-only 10
    a = np.zeros(n, dtype=bool); b = np.zeros(n, dtype=bool)
    a[:110] = True; b[:110] = True
    a[110:140] = True                     # A-only 30
    b[140:150] = True                     # B-only 10
    perm = rng.permutation(n)
    a, b = a[perm], b[perm]

    ka, kb = int(a.sum()), int(b.sum())
    w_a = wilson_interval(ka, n); w_b = wilson_interval(kb, n)
    boot_a = bootstrap_ci(a.astype(float), B=2000)
    boot_diff = bootstrap_ci(a.astype(float), B=2000, paired=True, other=b.astype(float))
    stat, p_mc = mcnemar(a, b, continuity=True)
    diff_obs, p_perm = paired_permutation_test(a.astype(float), b.astype(float), B=10000, seed=SEED)

    width_rows = []
    for nn in (50, 100, 200, 400, 800):
        kk = int(round(0.7 * nn))
        lo, hi = wilson_interval(kk, nn)
        width_rows.append({"n": nn, "k": kk, "lo": lo, "hi": hi, "width": hi - lo})

    pvals = [0.001, 0.04, 0.03]
    rej_holm = holm(pvals, 0.05); rej_bh = bh_fdr(pvals, 0.05)
    pvals_csv = [0.004, 0.008, 0.03, 0.20, 0.65]
    rej_holm_5 = holm(pvals_csv, 0.05); rej_bh_5 = bh_fdr(pvals_csv, 0.05)

    ks = [1, 5, 10, 20, 50]
    curves = {}
    for c in (10, 50, 100):
        curves[str(c)] = [pass_at_k(c, 200, k) for k in ks]
    # bootstrap 标准差：对 c/n 比例以二项重抽 c*，再算 pass@k
    boot_rng = np.random.default_rng(SEED + 1)
    sd_rows = []
    for c in (10, 50, 100):
        p_hat = c / 200
        draws = []
        for _ in range(1000):
            c_star = int(boot_rng.binomial(200, p_hat))
            draws.append(pass_at_k(c_star, 200, 10))
        sd_rows.append({"c": c, "n": 200, "k": 10, "estimate": pass_at_k(c, 200, 10),
                        "bootstrap_sd": float(np.std(draws, ddof=1))})
    size_table = [{"h": h, "p": p, "alpha": 0.05, "n": required_sample_size(h, p)}
                  for h, p in ((0.05, 0.5), (0.03, 0.5), (0.05, 0.9), (0.02, 0.5))]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(ks, curves["10"], "o-", label="c=10")
    axes[0].plot(ks, curves["50"], "s-", label="c=50")
    axes[0].plot(ks, curves["100"], "^-", label="c=100")
    axes[0].set_xlabel("k"); axes[0].set_ylabel("pass@k estimate"); axes[0].set_title("pass@k (n=200 candidates)")
    axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    axes[1].plot([r["n"] for r in width_rows], [r["width"] for r in width_rows], "o-")
    axes[1].set_xlabel("n"); axes[1].set_ylabel("Wilson interval width"); axes[1].set_title("interval narrows with n (k≈0.7n)")
    axes[1].grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v08_ch02_stats.svg"); plt.close(fig)

    assertions = [
        {"name": "wilson_in_bounds_and_narrows", "expected": "intervals in [0,1]; width(800) < width(50)",
         "actual": f"A [{w_a[0]:.3f},{w_a[1]:.3f}], B [{w_b[0]:.3f},{w_b[1]:.3f}], width50={width_rows[0]['width']:.3f}->width800={width_rows[-1]['width']:.3f}",
         "passed": bool(0 <= w_a[0] < w_a[1] <= 1 and 0 <= w_b[0] < w_b[1] <= 1 and width_rows[-1]["width"] < width_rows[0]["width"])},
        {"name": "paired_tests_agree_direction", "expected": "McNemar p<0.05 and permutation p<0.05; paired diff CI excludes 0",
         "actual": f"McNemar stat={stat:.2f}, p={p_mc:.2e}; permutation p={p_perm:.2e}; diff CI [{boot_diff[0]:.3f},{boot_diff[1]:.3f}]; acc {ka/n:.3f} vs {kb/n:.3f}",
         "passed": bool(p_mc < 0.05 and p_perm < 0.05 and boot_diff[0] > 0)},
        {"name": "multiple_comparison_rules", "expected": "Holm([.001,.04,.03])=[T,F,F]; BH=[T,T,T]; Holm5=[T,T,F,F,F]? BH5=[T,T,T,F,F]",
         "actual": f"holm3={rej_holm}, bh3={rej_bh}, holm5={rej_holm_5}, bh5={rej_bh_5}",
         "passed": bool(rej_holm == [True, False, False] and rej_bh == [True, True, True]
                        and rej_holm_5 == [True, True, False, False, False] and rej_bh_5 == [True, True, True, False, False])},
        {"name": "pass_at_k_and_sample_size", "expected": "monotone in k; pass@1 = c/n; required n(h=.05,p=.5)=385",
         "actual": f"curves={curves['50']}, sd@10={[round(r['bootstrap_sd'],4) for r in sd_rows]}, n(h=.05)={size_table[0]['n']}",
         "passed": bool(all(curves[s] == sorted(curves[s]) for s in curves) and abs(pass_at_k(50, 200, 1) - 0.25) < 1e-12
                        and size_table[0]["n"] == 385 and sd_rows[0]["bootstrap_sd"] > 0)},
    ]
    data = {
        "chapter": "8.2", "lab": "ci_paired_tests_passk", "seed": SEED,
        "config": {"n": 200, "bootstrap_B": 2000, "permutation_B": 10000, "n_candidates": 200, "k_grid": ks,
                   "pvals_3": pvals, "pvals_5": pvals_csv},
        "metrics": {"acc_a": ka / n, "acc_b": kb / n, "wilson_a": w_a, "wilson_b": w_b,
                    "bootstrap_a": boot_a, "bootstrap_paired_diff": boot_diff,
                    "mcnemar": {"n01": int(np.sum(a & ~b)), "n10": int(np.sum(~a & b)), "stat": stat, "p_value": p_mc},
                    "paired_permutation": {"abs_mean_diff": diff_obs, "p_value": p_perm},
                    "holm_3": rej_holm, "bh_3": rej_bh, "holm_5": rej_holm_5, "bh_5": rej_bh_5,
                    "width_by_n": width_rows, "pass_at_k_curves": curves, "passk_k10_sd": sd_rows,
                    "sample_size_table": size_table},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v08_ch02_stats.svg"],
    }
    write_json(ROOT / "outputs/v08/ch02.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print("p_mc", p_mc, "p_perm", p_perm, "diff", diff_obs, boot_diff)
    print("holm", rej_holm, rej_holm_5, "bh", rej_bh, rej_bh_5, "n", size_table[0]["n"])
    return data


if __name__ == "__main__":
    main()