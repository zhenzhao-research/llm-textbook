"""H.2 概率统计最小补充 Lab：二项区间覆盖率与超几何 pass@k。

只依赖 numpy 与标准库，运行时间 < 3 秒；输出 outputs/vH/h02_stats_prelim.json。
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

import numpy as np

from llmbook.eval.stats import pass_at_k, required_sample_size, wilson_interval

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "vH" / "h02_stats_prelim.json"
SEED = 20261225


def wald_interval(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    phat = k / n
    se = math.sqrt(phat * (1 - phat) / n)
    lo = max(0.0, phat - z * se)
    hi = min(1.0, phat + z * se)
    return lo, hi


def coverage_simulation(n: int, p: float, trials: int, rng: np.random.Generator) -> dict:
    draws = rng.binomial(n, p, size=trials)
    wald_cov = 0
    wilson_cov = 0
    wald_len = 0.0
    wilson_len = 0.0
    for k in draws.tolist():
        wl, wh = wald_interval(k, n)
        wald_cov += int(wl <= p <= wh)
        wald_len += wh - wl
        sl, sh = wilson_interval(k, n)
        wilson_cov += int(sl <= p <= sh)
        wilson_len += sh - sl
    return {
        "n": n,
        "p": p,
        "trials": trials,
        "wald_coverage": wald_cov / trials,
        "wilson_coverage": wilson_cov / trials,
        "wald_mean_width": wald_len / trials,
        "wilson_mean_width": wilson_len / trials,
    }


def hypergeom_pass_at_k_check(
    population: int = 20,
    good: int = 4,
    sampled: int = 10,
    k: int = 3,
    trials: int = 30000,
    rng: np.random.Generator | None = None,
) -> dict:
    """从 N 个候选中抽 n 个，正确数 c~Hypergeom(N,K,n)；验证 pass@k 估计无偏。"""
    assert rng is not None
    # 总体层面的真实 pass@k：k 个不重复候选中至少一个正确
    exact = 1.0 - math.comb(population - good, k) / math.comb(population, k)
    draws = rng.hypergeometric(good, population - good, sampled, size=trials)
    estimates = np.array([pass_at_k(int(c), sampled, k) for c in draws.tolist()])
    return {
        "population": population,
        "good": good,
        "sampled": sampled,
        "k": k,
        "trials": trials,
        "exact_pass_at_k": exact,
        "mc_mean_estimate": float(estimates.mean()),
        "mc_se": float(estimates.std(ddof=1) / math.sqrt(trials)),
        "abs_bias": abs(float(estimates.mean()) - exact),
    }


def main() -> int:
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    cov_cases = [
        coverage_simulation(30, 0.02, 4000, rng),
        coverage_simulation(30, 0.20, 4000, rng),
        coverage_simulation(200, 0.05, 4000, rng),
    ]
    # Wilson 公式在 p=0.5 时同样接近名义覆盖率
    hg = hypergeom_pass_at_k_check(rng=rng)
    n_500 = required_sample_size(0.05, 0.5, 0.05)
    n_30 = required_sample_size(0.03, 0.5, 0.05)
    deff = 2.5

    checks = [
        ("wilson_beats_wald_small_n", cov_cases[0]["wilson_coverage"] > cov_cases[0]["wald_coverage"],
         cov_cases[0]["wilson_coverage"] - cov_cases[0]["wald_coverage"]),
        ("wilson_covers_nominal", 0.94 <= cov_cases[0]["wilson_coverage"] <= 0.995,
         cov_cases[0]["wilson_coverage"]),
        ("hypergeom_unbiased", hg["abs_bias"] < 3 * hg["mc_se"] + 1e-4, hg["abs_bias"]),
        ("sample_size_formula", n_500 == 385 and n_30 == 1068, [n_500, n_30]),
    ]
    assertions = [
        {"name": name, "passed": bool(ok), "expected": True, "actual": bool(ok), "detail": detail}
        for name, ok, detail in checks
    ]
    payload = {
        "chapter": "H.2",
        "seed": SEED,
        "config": {
            "coverage_trials": 4000,
            "hypergeom_trials": 30000,
            "alpha": 0.05,
            "design_effect": deff,
        },
        "metrics": {
            "coverage": cov_cases,
            "hypergeom_pass_at_k": hg,
            "required_sample_size": {
                "half_width_0.05": n_500,
                "half_width_0.03": n_30,
                "half_width_0.03_with_deff_2.5": int(math.ceil(n_30 * deff)),
            },
            "pass_at_k_example": {"c": 3, "n": 10, "k": 2, "value": pass_at_k(3, 10, 2)},
        },
        "assertions": assertions,
        "runtime_sec": round(time.time() - t0, 3),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"assertions": f"{sum(a['passed'] for a in assertions)}/{len(assertions)}",
                      "runtime_sec": payload["runtime_sec"]}, ensure_ascii=False))
    return 0 if all(a["passed"] for a in assertions) else 1


if __name__ == "__main__":
    raise SystemExit(main())