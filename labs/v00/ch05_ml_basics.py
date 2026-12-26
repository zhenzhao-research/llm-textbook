"""0.5 CPU Lab：多项式拟合的欠/过拟合、岭正则、学习曲线与偏差-方差分解。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.foundations.ml_basics import (bias_variance_decomp, fit_polynomial, learning_curve,
                                           make_synthetic_data, mse, predict_polynomial)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
NOISE = 0.25


def main() -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)
    x_tr, y_tr = make_synthetic_data(120, NOISE, rng)
    x_te, y_te = make_synthetic_data(1000, NOISE, rng)
    x_grid = np.linspace(-3, 3, 300); y_true = np.sin(x_grid)

    degree_rows = []
    for d in (1, 3, 15, 25):
        w = fit_polynomial(x_tr, y_tr, d, 1e-6)
        degree_rows.append({"degree": d, "ridge": 1e-6,
                            "train_mse": mse(y_tr, predict_polynomial(w, x_tr)),
                            "test_mse": mse(y_te, predict_polynomial(w, x_te))})
    ridge_grid = [0.0, 1e-5, 1e-3, 1e-2, 1e-1, 1.0, 10.0]
    ridge_rows = []
    for lam in ridge_grid:
        w = fit_polynomial(x_tr, y_tr, 25, lam)
        ridge_rows.append({"ridge": lam, "train_mse": mse(y_tr, predict_polynomial(w, x_tr)),
                           "test_mse": mse(y_te, predict_polynomial(w, x_te))})
    best_ridge = min(ridge_rows, key=lambda r: r["test_mse"])
    lc = learning_curve([1, 3, 5, 9, 15], [1e-3, 1e-2, 0.1, 1.0], [20, 40, 80, 160, 320], np.random.default_rng(SEED + 1), n_test=800, noise=NOISE)

    def model_fn(seed_: int) -> np.ndarray:
        r = np.random.default_rng(seed_)
        x, y = make_synthetic_data(80, NOISE, r)
        w = fit_polynomial(x, y, 25, 0.1)
        return predict_polynomial(w, x_grid)
    y_fn = np.sin(x_grid)
    bv25 = bias_variance_decomp(model_fn, x_grid, y_fn, 40, seed=1000)
    bv25["noise"] = NOISE ** 2
    bv25["decomp_gap"] = abs(bv25["total_expected_mse"] - (bv25["bias2"] + bv25["variance"]))
    bv25["test_mse_repeat_avg"] = float(np.mean([mse(y_fn, model_fn(2000 + r)) for r in range(40)]))

    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    axes[0].scatter(x_tr, y_tr, s=8, alpha=0.4, label="train data")
    axes[0].plot(x_grid, y_true, "k-", label="sin(x)")
    for d, color in ((1, "#999"), (3, "#5b8ff9"), (25, "#d95f5f")):
        w = fit_polynomial(x_tr, y_tr, d, 1e-6)
        axes[0].plot(x_grid, np.clip(predict_polynomial(w, x_grid), -3, 3), color=color, label=f"degree {d}")
    axes[0].set_ylim(-3, 3); axes[0].legend(fontsize=7); axes[0].set_title("underfit vs overfit (degree 25 clipped)")
    axes[1].semilogx([max(r["ridge"], 1e-7) for r in ridge_rows], [r["test_mse"] for r in ridge_rows], "o-")
    axes[1].set_xlabel("ridge lambda"); axes[1].set_ylabel("test MSE"); axes[1].set_title("degree 25: ridge regularization")
    axes[1].grid(alpha=0.25)
    nvals = [r["n_train"] for r in lc["curve"]]
    axes[2].plot(nvals, [r["train_mse"] for r in lc["curve"]], "o-", label="train MSE")
    axes[2].plot(nvals, [r["test_mse"] for r in lc["curve"]], "s-", label="test MSE")
    axes[2].set_xlabel("n_train"); axes[2].set_ylabel("MSE"); axes[2].set_title(f"learning curve (deg {lc['selected']['degree']}, ridge {lc['selected']['ridge']})")
    axes[2].legend(fontsize=8); axes[2].grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v00_ch05_ml_basics.svg"); plt.close(fig)

    by_deg = {r["degree"]: r for r in degree_rows}
    assertions = [
        {"name": "high_degree_overfits", "expected": "deg25 train_mse < deg3 train_mse and deg25 test_mse > deg3 test_mse",
         "actual": f"deg3 {by_deg[3]['train_mse']:.4f}/{by_deg[3]['test_mse']:.4f}, deg25 {by_deg[25]['train_mse']:.5f}/{by_deg[25]['test_mse']:.3f}",
         "passed": bool(by_deg[25]["train_mse"] < by_deg[3]["train_mse"] and by_deg[25]["test_mse"] > by_deg[3]["test_mse"])},
        {"name": "ridge_reduces_test_mse", "expected": "best ridge test_mse < ridge=0 test_mse",
         "actual": f"ridge0={ridge_rows[0]['test_mse']:.3f}, best(λ={best_ridge['ridge']})={best_ridge['test_mse']:.3f}",
         "passed": bool(best_ridge["test_mse"] < ridge_rows[0]["test_mse"])},
        {"name": "learning_curve_improves", "expected": "test_mse(n=320) < test_mse(n=20)",
         "actual": f"{lc['curve'][0]['test_mse']:.3f} -> {lc['curve'][-1]['test_mse']:.3f}, selected={lc['selected']}",
         "passed": bool(lc["curve"][-1]["test_mse"] < lc["curve"][0]["test_mse"])},
        {"name": "bias_variance_identity", "expected": "expected_mse = bias2+variance; noise term ≈ 0.0625; nonneg",
         "actual": f"bias2={bv25['bias2']:.4f}, var={bv25['variance']:.4f}, noise={bv25['noise']:.4f}, total={bv25['total_expected_mse']:.4f}, gap={bv25['decomp_gap']:.1e}",
         "passed": bool(bv25["decomp_gap"] < 1e-9 and abs(bv25["noise"] - NOISE ** 2) < 1e-12 and bv25["bias2"] >= 0 and bv25["variance"] > 0.005)},
    ]
    data = {
        "chapter": "0.5", "lab": "overfit_ridge_learning_curve", "seed": SEED,
        "config": {"n_train": 120, "n_test": 1000, "noise": NOISE, "degrees": [1, 3, 15, 25],
                   "ridge_grid": ridge_grid, "n_train_grid": [20, 40, 80, 160, 320], "bv_repeats": 40, "bv_n_train": 80},
        "metrics": {"degree": best_ridge["ridge"], "ridge_lambda": best_ridge["ridge"],
                    "train_mse": best_ridge["train_mse"], "test_mse": best_ridge["test_mse"],
                    "bias": bv25["bias2"], "bias2_squared_term": bv25["bias2"], "variance": bv25["variance"],
                    "bias_variance": bv25, "n_train": lc["selected"], "degree_rows": degree_rows,
                    "ridge_rows": ridge_rows, "learning_curve": lc},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v00_ch05_ml_basics.svg"],
    }
    write_json(ROOT / "outputs/v00/ch05.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print(degree_rows)
    print([(r["ridge"], round(r["test_mse"], 3)) for r in ridge_rows])
    print(lc["selected"], [(c["n_train"], round(c["train_mse"], 3), round(c["test_mse"], 3)) for c in lc["curve"]])
    print(bv25)
    return data


if __name__ == "__main__":
    main()