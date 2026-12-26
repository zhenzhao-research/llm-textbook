"""2.7 Lab：公开数据点拟合与算力分配（seed=42，CPU）。

运行：python -m labs.v02.ch07_scaling
输出：outputs/v02/ch07.json，plots/v02_ch07_scaling.svg
CPU 预算：≤ 5 分钟。

数据：`data/scaling_points_chinchilla.csv`，244 个 (N, D, L) 点来自 Hoffmann 等
（2022）图 4 的散点；数值由 Epoch AI 的 replication 项目（arXiv:2404.10102）
从 arXiv PDF 的 SVG 中数字化得到，损失由颜色条读出，约有 0.01–0.02 的读数误差。
CSV 同时标注来源论文、图号与数字化说明；仓库不伪造原始训练日志。

主拟合剔除 D/N 不在 [1, 100] 的 36 个极端点，并在 JSON 中同时报告全点拟合作为
敏感性对照；这一选择在正文与 JSON 中均明确披露，不隐藏。
"""

from __future__ import annotations

import csv
import math
import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.perf.scaling import (
    bootstrap_band,
    bootstrap_fit,
    compute_allocation,
    fit_powerlaw,
    load_points,
    load_published_coefficients,
    predict_loss,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
L_INF = 1.69
RATIO_MIN, RATIO_MAX = 1.0, 100.0
BUDGETS = [1e19, 1e21, 1e23, 1e25]
N_BOOT = 30


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _published_fit_from_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    d: dict[str, float] = {}
    for r in rows:
        if r.get("source") == "Hoffmann2022" and r.get("location") == "Appendix D.2 Eq. (10)":
            d[str(r["quantity"])] = float(r["value"])
    if set(d) != {"E", "A", "alpha", "B", "beta"}:
        raise ValueError("公开系数表缺少 Hoffmann Appendix D.2 Eq. (10) 的 E/A/alpha/B/beta")
    return {
        "model": "L(N,D) = L_inf + A * N^(-alpha) + B * D^(-beta)",
        "l_inf": d["E"], "A": d["A"], "alpha": d["alpha"],
        "B": d["B"], "beta": d["beta"],
        "source": "Hoffmann et al. (2022), Appendix D.2 Eq. (10), arXiv:2203.15556",
    }


def draw_figure(
    path: Path,
    pts: np.ndarray,
    fit: dict[str, Any],
    alloc_rows: list[dict[str, Any]],
    all_fit: dict[str, Any],
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 9.2))
    ax = axes[0, 0]
    # 面板 1：损失 vs 参数数，按 D 着色；叠加不同 D 水平下的拟合曲线。
    sc = ax.scatter(pts[:, 0], pts[:, 2], c=np.log10(pts[:, 1]), s=12, cmap="viridis", alpha=0.75)
    n_grid = np.logspace(np.log10(pts[:, 0].min() / 1.2), np.log10(pts[:, 0].max() * 1.2), 80)
    qs = np.quantile(pts[:, 1], [0.1, 0.5, 0.9])
    for q, color in zip(qs, ["#f97316", "#dc2626", "#7c3aed"]):
        y = fit["l_inf"] + fit["A"] * n_grid ** (-fit["alpha"]) + fit["B"] * q ** (-fit["beta"])
        ax.plot(n_grid, y, color=color, lw=1.8, label=f"fit at D={q:.2e}")
    ax.set_xscale("log")
    ax.set_xlabel("non-embedding params N")
    ax.set_ylabel("test loss L (nats/token)")
    ax.set_title("Observed points and fitted iso-D curves", fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7.5)
    cb = fig.colorbar(sc, ax=ax, pad=0.01)
    cb.set_label("log10(D)", fontsize=8)

    ax = axes[0, 1]
    pred = fit["l_inf"] + fit["A"] * pts[:, 0] ** (-fit["alpha"]) + fit["B"] * pts[:, 1] ** (-fit["beta"])
    ax.scatter(pts[:, 2], pred, s=12, alpha=0.7, color="#2563eb")
    lo, hi = float(min(pts[:, 2].min(), pred.min())), float(max(pts[:, 2].max(), pred.max()))
    ax.plot([lo, hi], [lo, hi], color="#111827", ls="--", lw=1.1, label="y = x")
    ax.set_xlabel("observed loss")
    ax.set_ylabel("predicted loss")
    ax.set_title(f"Parity plot: MAPE={fit['mape']*100:.2f}%, RMSE={fit['rmse']:.4f}", fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[1, 0]
    C = np.array([r["budget_flops"] for r in alloc_rows], dtype=float)
    Nopt = np.array([r["params"] for r in alloc_rows], dtype=float)
    Dopt = np.array([r["tokens"] for r in alloc_rows], dtype=float)
    ax.plot(C, Nopt, "o-", color="#2563eb", label="N*(C) refit")
    ax.plot(C, Dopt, "s-", color="#16a34a", label="D*(C) refit")
    cmax = float(np.max(pts[:, 0] * pts[:, 1] * 6.0))
    ax.axvline(cmax, color="#ef4444", ls=":", lw=1.5, label=f"max observed C={cmax:.2e}")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("training compute budget C (FLOPs)")
    ax.set_ylabel("optimal N or D")
    ax.set_title("Compute allocation (dots) and extrapolation boundary", fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7.5)

    ax = axes[1, 1]
    Lopt = np.array([r["predicted_loss"] for r in alloc_rows], dtype=float)
    lo_b = np.array([r["bootstrap_band"]["p05"] for r in alloc_rows], dtype=float)
    hi_b = np.array([r["bootstrap_band"]["p95"] for r in alloc_rows], dtype=float)
    ax.fill_between(C, lo_b, hi_b, color="#93c5fd", alpha=0.45, label="bootstrap 5-95% (points only)")
    ax.plot(C, Lopt, "o-", color="#1d4ed8", label="refit predicted loss")
    # 全点拟合（未过滤）的对比
    Lall = np.array([compute_allocation(c, all_fit)["predicted_loss"] for c in C])
    ax.plot(C, Lall, "x--", color="#dc2626", label="all-244-point fit")
    ax.axvspan(cmax, C.max(), color="#fee2e2", alpha=0.45, label="extrapolated beyond observed C")
    ax.set_xscale("log")
    ax.set_xlabel("compute budget C (FLOPs)")
    ax.set_ylabel("predicted optimal loss")
    ax.set_title("Predicted loss vs C and sensitivity to point filter", fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7.2)

    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    csv_path = ROOT / "data" / "scaling_points_chinchilla.csv"
    coef_path = ROOT / "data" / "scaling_published_coefficients.csv"
    raw_rows = _read_csv_rows(csv_path)
    all_points = load_points(csv_path)
    ratios = np.array([d / n for n, d, _ in all_points], dtype=float)
    keep = (ratios >= RATIO_MIN) & (ratios <= RATIO_MAX)
    points = [p for p, ok in zip(all_points, keep) if bool(ok)]
    excluded = [p for p, ok in zip(all_points, keep) if not bool(ok)]
    used = np.asarray(points, dtype=float)

    fit = fit_powerlaw(points, L_INF)
    all_fit = fit_powerlaw(all_points, L_INF)
    coeff_rows = load_published_coefficients(coef_path)
    published_fit = _published_fit_from_rows(coeff_rows)
    boot = bootstrap_fit(points, L_INF, n_boot=N_BOOT, seed=SEED)

    # 最差点（用于 residual 诊断，不是剔除依据）
    pred_used = fit["l_inf"] + fit["A"] * used[:, 0] ** (-fit["alpha"]) + fit["B"] * used[:, 1] ** (-fit["beta"])
    err = pred_used - used[:, 2]
    worst_idx = np.argsort(-np.abs(err))[:5]
    worst = [
        {
            "params": float(used[i, 0]), "tokens": float(used[i, 1]),
            "loss": float(used[i, 2]), "predicted": float(pred_used[i]),
            "error": float(err[i]),
        }
        for i in worst_idx
    ]
    residual = {
        "n_points": fit["n_points"],
        "rmse": fit["rmse"],
        "mae": fit["mae"],
        "mape": fit["mape"],
        "log_rmse": fit["log_rmse"],
        "max_abs_error": fit["max_abs_error"],
        "mean_error": fit["mean_error"],
        "residual_quantiles": fit["residual_quantiles"],
        "worst_5": worst,
        "definition": "residual = predicted_loss - observed_loss on ratio-filtered points",
    }

    obs = {
        "params_min": float(used[:, 0].min()), "params_max": float(used[:, 0].max()),
        "tokens_min": float(used[:, 1].min()), "tokens_max": float(used[:, 1].max()),
        "loss_min": float(used[:, 2].min()), "loss_max": float(used[:, 2].max()),
        "compute_min": float(np.min(used[:, 0] * used[:, 1] * 6.0)),
        "compute_max": float(np.max(used[:, 0] * used[:, 1] * 6.0)),
    }
    alloc_rows: list[dict[str, Any]] = []
    for budget in BUDGETS:
        a = compute_allocation(budget, fit)
        band = bootstrap_band(boot, a["params"], a["tokens"])
        within = bool(
            obs["compute_min"] <= budget <= obs["compute_max"]
            and obs["params_min"] <= a["params"] <= obs["params_max"]
            and obs["tokens_min"] <= a["tokens"] <= obs["tokens_max"]
        )
        # 邻近点校验：同一个 C 下把 N 乘以/除以 2，损失应不低于驻点。
        l_left = predict_loss(a["params"] * 0.5, budget / (6.0 * a["params"] * 0.5), fit)
        l_right = predict_loss(a["params"] * 2.0, budget / (6.0 * a["params"] * 2.0), fit)
        a.update({
            "bootstrap_band": band,
            "within_observed_ranges": within,
            "extrapolated": not within,
            "neighbor_check": {
                "loss_at_half_N": float(l_left),
                "loss_at_opt": float(a["predicted_loss"]),
                "loss_at_double_N": float(l_right),
                "is_local_minimum": bool(a["predicted_loss"] <= l_left + 1e-12 and a["predicted_loss"] <= l_right + 1e-12),
            },
        })
        alloc_rows.append(a)
    first_extrapolated = next((r["budget_flops"] for r in alloc_rows if r["extrapolated"]), None)
    extrapolation_range = {
        "observed_ranges": obs,
        "criterion": "extrapolated if budget exceeds observed compute, or optimal N/D falls outside observed N/D ranges",
        "first_extrapolated_budget": first_extrapolated,
        "tested_budgets": BUDGETS,
        "note": "1e21 FLOPs is inside the observed compute range; 1e23 and 1e25 are extrapolations and the refit coefficients should not be treated as predictions at frontier scale.",
    }

    source_notes = {
        "points_csv": "data/scaling_points_chinchilla.csv",
        "points_count_raw": len(raw_rows),
        "points_used": len(points),
        "points_excluded": len(excluded),
        "exclusion_rule": f"exclude D/N < {RATIO_MIN} or D/N > {RATIO_MAX}",
        "exclusion_reason": "removes 36 extreme token-per-parameter digitized points that dominate the surface fit; all-point fit reported as sensitivity check, not hidden",
        "source_paper": "Hoffmann et al. (2022), Training Compute-Optimal Large Language Models, arXiv:2203.15556",
        "figure": "Figure 4 (IsoLoss contours scatter)",
        "digitization": "Epoch AI replication repository (arXiv:2404.10102, https://github.com/epoch-research/analyzing-chinchilla); loss read from color bar, approx +/-0.01-0.02; tokens derived as C/(6N)",
        "retrieved_at": "2026-12-25",
        "l_inf_assumption": L_INF,
        "l_inf_source": "Hoffmann et al. (2022), Appendix D.2 Eq. (10), printed E=1.69",
        "published_coefficients_csv": "data/scaling_published_coefficients.csv",
        "published_hoffmann_fit": published_fit,
        "kaplan_reference_note": "Kaplan et al. (2020) Appendix Tables 5-6 coefficients are included in the published-coefficients CSV; they use a power law without an irreducible term, so they are not fit to this CSV.",
    }

    fig_path = ROOT / "plots" / "v02_ch07_scaling.svg"
    draw_figure(fig_path, used, fit, alloc_rows, all_fit)
    refit_vs_published = {
        "alpha_abs_diff": abs(fit["alpha"] - published_fit["alpha"]),
        "beta_abs_diff": abs(fit["beta"] - published_fit["beta"]),
        "A_abs_diff": abs(fit["A"] - published_fit["A"]),
        "B_abs_diff": abs(fit["B"] - published_fit["B"]),
        "published_fit": published_fit,
    }
    assertions = [
        {
            "name": "csv_points_have_source_fields_and_filter_is_disclosed",
            "passed": len(raw_rows) == 244 and len(points) == 208 and len(excluded) == 36
                      and all(r.get("source") == "Hoffmann2022" and r.get("figure") and r.get("source_url") for r in raw_rows),
            "detail": f"raw={len(raw_rows)}, used={len(points)}, excluded={len(excluded)}",
        },
        {
            "name": "fit_converged_with_positive_exponents_and_small_residual",
            "passed": bool(fit["converged"]) and 0 < fit["alpha"] < 1 and 0 < fit["beta"] < 1
                      and fit["mape"] < 0.02 and fit["rmse"] < 0.05,
            "detail": f"alpha={fit['alpha']:.4f}, beta={fit['beta']:.4f}, MAPE={fit['mape']:.4%}, RMSE={fit['rmse']:.4f}",
        },
        {
            "name": "ratio_filtered_refit_recovers_published_hoffmann_exponents",
            "passed": refit_vs_published["alpha_abs_diff"] < 0.05 and refit_vs_published["beta_abs_diff"] < 0.05,
            "detail": f"refit alpha={fit['alpha']:.4f} vs published {published_fit['alpha']:.2f}; refit beta={fit['beta']:.4f} vs published {published_fit['beta']:.2f}",
        },
        {
            "name": "allocation_satisfies_compute_budget_identity",
            "passed": all(abs(6.0 * r["params"] * r["tokens"] / r["budget_flops"] - 1.0) < 1e-9 for r in alloc_rows),
            "detail": {f"{r['budget_flops']:.0e}": round(6.0 * r["params"] * r["tokens"] / r["budget_flops"], 12) for r in alloc_rows},
        },
        {
            "name": "allocation_is_local_minimum_with_finite_bootstrap_band",
            "passed": all(r["neighbor_check"]["is_local_minimum"] for r in alloc_rows)
                      and all(r["bootstrap_band"]["p05"] is not None and r["bootstrap_band"]["p05"] <= r["bootstrap_band"]["p95"] for r in alloc_rows),
            "detail": {f"{r['budget_flops']:.0e}": r["neighbor_check"]["is_local_minimum"] for r in alloc_rows},
        },
        {
            "name": "extrapolation_boundary_is_flagged",
            "passed": obs["compute_min"] < obs["compute_max"] and first_extrapolated == 1e23
                      and sum(bool(r["extrapolated"]) for r in alloc_rows) == 2,
            "detail": f"observed C=[{obs['compute_min']:.2e},{obs['compute_max']:.2e}], first_extrapolated={first_extrapolated}",
        },
    ]

    runtime = time.perf_counter() - t0
    result = {
        "chapter": "2.7",
        "lab": "scaling",
        "seed": SEED,
        "config": {
            "l_inf": L_INF,
            "ratio_filter": [RATIO_MIN, RATIO_MAX],
            "budgets": BUDGETS,
            "n_boot": N_BOOT,
            "fit_method": "least_squares on log relative residuals, fixed L_inf",
            "cpu_budget_minutes": 5,
        },
        "metrics": {
            "source_notes": source_notes,
            "fit_exponents": fit,
            "residual": residual,
            "allocation": alloc_rows,
            "extrapolation_range": extrapolation_range,
            "sensitivity": {
                "all_points_fit": all_fit,
                "all_points_allocation": [compute_allocation(b, all_fit) for b in BUDGETS],
                "refit_vs_published": refit_vs_published,
            },
            "bootstrap": boot,
            "boundary_note": "公开点由图 4 颜色数字化得到，含约 0.01–0.02 读数误差且并非原始训练日志；主拟合的 D/N∈[1,100] 过滤是显式教学选择。所有指数、残差与分配以本 JSON 实测为准，1e23/1e25 是外推，不能当作真实前沿预测。",
        },
        "assertions": assertions,
        "figures": [str(fig_path.relative_to(ROOT))],
        "runtime_sec": runtime,
    }
    write_json(ROOT / "outputs" / "v02" / "ch07.json", result)
    return result


if __name__ == "__main__":
    out = main()
    print(f"2.7 scaling: runtime={out['runtime_sec']:.3f}s assertions={sum(a['passed'] for a in out['assertions'])}/{len(out['assertions'])}")
    for a in out["assertions"]:
        print(("PASS" if a["passed"] else "FAIL"), a["name"], "-", a["detail"])
    m = out["metrics"]
    print("fit:", {k: round(m["fit_exponents"][k], 4) for k in ("A", "B", "alpha", "beta", "rmse", "mape")})
    for r in m["allocation"]:
        print(f"  C={r['budget_flops']:.0e}: N*={r['params']:.3e}, D*={r['tokens']:.3e}, D/N={r['tokens_per_param']:.2f}, L*={r['predicted_loss']:.4f}, extrap={r['extrapolated']}")