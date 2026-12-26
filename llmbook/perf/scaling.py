"""2.7 Scaling Laws：公开数据点读取、幂律拟合、算力分配与外推边界。

拟合模型采用 Hoffmann 等（2022）的多变量形式：
    L(N, D) = L_inf + A * N^{-alpha} + B * D^{-beta}
其中 N 为参数数、D 为训练 token 数、L 为交叉熵损失（nats/token）。固定 L_inf 后，
对 (log A, log B, alpha, beta) 做对数残差最小二乘。数据点可带噪，因此本模块只承诺
给出与数据一致的拟合和可复算的分配，不把任何一组拟合指数当作普适常数。
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
from scipy.optimize import least_squares

Point = tuple[float, float, float]


def load_points(csv_path: str | Path) -> list[Point]:
    """从 CSV 读取 (params, tokens, loss) 点集。

    期望列名为 `model_params`、`training_tokens`、`loss`（兼容 `params`、`tokens`）；
    每行必须为正的有限数。来源、图号等元信息保留在 CSV 中，本函数只返回数值三元组，
    因为拟合函数不应依赖来源列的具体文本。
    """
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"找不到数据点文件：{path}")
    points: list[Point] = []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV 缺少表头")
        names = {name.strip().lower(): name for name in reader.fieldnames}
        n_col = names.get("model_params") or names.get("params") or names.get("n")
        d_col = names.get("training_tokens") or names.get("tokens") or names.get("d")
        l_col = names.get("loss") or names.get("l")
        if not (n_col and d_col and l_col):
            raise ValueError("CSV 需要 model_params/params、training_tokens/tokens、loss 三列")
        for line_no, row in enumerate(reader, start=2):
            try:
                n = float(row[n_col])
                d = float(row[d_col])
                loss = float(row[l_col])
            except (TypeError, ValueError, KeyError) as exc:
                raise ValueError(f"第 {line_no} 行数值无法解析：{row}") from exc
            if not (math.isfinite(n) and math.isfinite(d) and math.isfinite(loss)):
                raise ValueError(f"第 {line_no} 行含非有限值")
            if n <= 0 or d <= 0:
                raise ValueError(f"第 {line_no} 行 params/tokens 必须为正：N={n}, D={d}")
            points.append((n, d, loss))
    if len(points) < 3:
        raise ValueError(f"至少需要 3 个数据点才能拟合多变量幂律，收到 {len(points)}")
    return points


def _as_arrays(points: Sequence[Point]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if len(points) < 3:
        raise ValueError("至少需要 3 个 (N, D, L) 数据点")
    arr = np.asarray(points, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 3:
        raise ValueError("points 每个元素需要是 (N, D, L)")
    n, d, loss = arr[:, 0], arr[:, 1], arr[:, 2]
    if not (np.all(np.isfinite(arr)) and np.all(n > 0) and np.all(d > 0)):
        raise ValueError("数据点必须为正的有限数")
    return n, d, loss


def predict_loss(params: float, tokens: float, fit: dict[str, Any]) -> float:
    """按拟合结果预测损失 L(N, D)。"""
    n = float(params)
    d = float(tokens)
    if n <= 0 or d <= 0:
        raise ValueError("params/tokens 必须为正")
    return float(
        fit["l_inf"]
        + fit["A"] * n ** (-fit["alpha"])
        + fit["B"] * d ** (-fit["beta"])
    )


def fit_powerlaw(
    points: Sequence[Point],
    l_inf: float,
    *,
    max_nfev: int = 20000,
    n_starts: int = 3,
) -> dict[str, Any]:
    """固定不可约损失 `l_inf`，拟合 A、B、alpha、beta。

    目标函数是 log 空间的相对误差：
        r_i = log(L_hat(N_i, D_i)) - log(L_i)
    优化变量为 log A、log B、alpha、beta。固定 L_inf 是必要的：若把 L_inf 与指数
    同时放开，在有限尺度数据上会强烈共线，指数和 L_inf 可互相补偿。返回值为纯
    Python 标量/字典，便于直接写 JSON。
    """
    n, d, loss = _as_arrays(points)
    l_inf = float(l_inf)
    if not math.isfinite(l_inf):
        raise ValueError("l_inf 必须是有限数")
    if l_inf >= float(np.min(loss)):
        raise ValueError(f"l_inf={l_inf:g} 必须小于所有观测损失（最小 {np.min(loss):g}）")
    if max_nfev < 1:
        raise ValueError("max_nfev 必须为正")

    starts = [
        (400.0, 400.0, 0.34, 0.28),
        (50.0, 1.0e5, 0.20, 0.55),
        (500.0, 500.0, 0.30, 0.30),
    ][: max(1, int(n_starts))]

    def residual(theta: np.ndarray) -> np.ndarray:
        A = math.exp(float(theta[0]))
        B = math.exp(float(theta[1]))
        alpha = float(theta[2])
        beta = float(theta[3])
        pred = l_inf + A * n ** (-alpha) + B * d ** (-beta)
        # 理论上始终 > l_inf > 0；加一个保护避免极端试探点产生 log(0) 或溢出。
        pred = np.maximum(pred, 1e-12)
        return np.log(pred) - np.log(loss)

    lower = np.array([math.log(1e-12), math.log(1e-12), 0.01, 0.01])
    upper = np.array([math.log(1e15), math.log(1e15), 2.0, 2.0])
    best = None
    for A0, B0, a0, b0 in starts:
        x0 = np.clip(
            np.array([math.log(A0), math.log(B0), a0, b0], dtype=float),
            lower + 1e-9,
            upper - 1e-9,
        )
        sol = least_squares(residual, x0, bounds=(lower, upper), max_nfev=max_nfev)
        if best is None or float(sol.cost) < float(best.cost):
            best = sol
    assert best is not None
    A = math.exp(float(best.x[0]))
    B = math.exp(float(best.x[1]))
    alpha = float(best.x[2])
    beta = float(best.x[3])
    fit = {
        "model": "L(N,D) = L_inf + A * N^(-alpha) + B * D^(-beta)",
        "l_inf": l_inf,
        "A": A,
        "B": B,
        "alpha": alpha,
        "beta": beta,
        "n_points": int(len(points)),
        "converged": bool(best.success),
        "optimizer": "scipy.optimize.least_squares (log-space relative residuals)",
        "cost": float(best.cost),
        "n_starts": len(starts),
    }
    fit.update(_residual_stats(n, d, loss, fit))
    return fit


def _residual_stats(
    n: np.ndarray,
    d: np.ndarray,
    loss: np.ndarray,
    fit: dict[str, Any],
) -> dict[str, Any]:
    pred = fit["l_inf"] + fit["A"] * n ** (-fit["alpha"]) + fit["B"] * d ** (-fit["beta"])
    err = pred - loss
    rel = err / loss
    log_err = np.log(np.maximum(pred, 1e-12)) - np.log(loss)
    return {
        "rmse": float(np.sqrt(np.mean(err**2))),
        "mae": float(np.mean(np.abs(err))),
        "mape": float(np.mean(np.abs(rel))),
        "max_abs_error": float(np.max(np.abs(err))),
        "mean_error": float(np.mean(err)),
        "log_rmse": float(np.sqrt(np.mean(log_err**2))),
        "residual_quantiles": {
            "p05": float(np.quantile(err, 0.05)),
            "p50": float(np.quantile(err, 0.50)),
            "p95": float(np.quantile(err, 0.95)),
        },
    }


def compute_allocation(budget: float, fit: dict[str, Any]) -> dict[str, Any]:
    """给定训练算力预算 C（FLOPs），按 C = 6 N D 求最优 N、D。

    把 D = C/(6N) 代入 L(N, D)，对 log N 求驻点得到闭式解：
        N* = [ (alpha A) / (beta B) ]^{1/(alpha+beta)} * (C/6)^{beta/(alpha+beta)}
        D* = C / (6 N*)
    返回的参数/token 数与预测损失都来自同一 `fit`，不引入额外常数。
    """
    C = float(budget)
    if not math.isfinite(C) or C <= 0:
        raise ValueError("budget 必须是正的有限 FLOPs 数")
    for key in ("A", "B", "alpha", "beta", "l_inf"):
        if key not in fit or not math.isfinite(float(fit[key])):
            raise ValueError(f"fit 缺少或含非有限字段：{key}")
    if fit["A"] <= 0 or fit["B"] <= 0 or fit["alpha"] <= 0 or fit["beta"] <= 0:
        raise ValueError("fit 的 A/B/alpha/beta 必须为正")
    alpha, beta = float(fit["alpha"]), float(fit["beta"])
    A, B = float(fit["A"]), float(fit["B"])
    raw = (alpha * A) / (beta * B)
    if raw <= 0:
        raise ValueError("(alpha*A)/(beta*B) 必须为正")
    n_opt = raw ** (1.0 / (alpha + beta)) * (C / 6.0) ** (beta / (alpha + beta))
    d_opt = C / (6.0 * n_opt)
    loss_opt = predict_loss(n_opt, d_opt, fit)
    return {
        "budget_flops": C,
        "compute_relation": "C = 6 * N * D",
        "params": float(n_opt),
        "tokens": float(d_opt),
        "tokens_per_param": float(d_opt / n_opt),
        "predicted_loss": float(loss_opt),
        "loss_components": {
            "irreducible": float(fit["l_inf"]),
            "params_term": float(A * n_opt ** (-alpha)),
            "data_term": float(B * d_opt ** (-beta)),
        },
        "exponents": {
            "params_on_compute": float(beta / (alpha + beta)),
            "tokens_on_compute": float(alpha / (alpha + beta)),
        },
        "formula": "N*=[(alpha*A)/(beta*B)]^(1/(alpha+beta))*(C/6)^(beta/(alpha+beta)); D*=C/(6N*)",
    }


def bootstrap_fit(
    points: Sequence[Point],
    l_inf: float,
    *,
    n_boot: int = 24,
    seed: int = 42,
    max_nfev: int = 5000,
) -> dict[str, Any]:
    """对数据点做有放回 bootstrap，返回拟合参数的 5/50/95 分位区间。

    这里的区间只反映“从当前这批公开点重新抽样”的拟合波动，不含数字化误差、
    模型族错配或真实训练随机性；它是教学用的敏感性检查，不是严格置信区间。
    """
    if n_boot < 2:
        raise ValueError("n_boot 至少为 2")
    arr = np.asarray(points, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 3 or len(arr) < 3:
        raise ValueError("points 形状不合法")
    rng = np.random.default_rng(int(seed))
    samples: list[dict[str, float]] = []
    for _ in range(int(n_boot)):
        idx = rng.integers(0, len(arr), size=len(arr))
        boot = [(float(arr[i, 0]), float(arr[i, 1]), float(arr[i, 2])) for i in idx]
        try:
            f = fit_powerlaw(boot, l_inf, max_nfev=max_nfev)
        except Exception:  # noqa: BLE001 - 某个重采样失败不应中断整体
            continue
        if f["converged"]:
            samples.append({
                "A": f["A"], "B": f["B"], "alpha": f["alpha"], "beta": f["beta"],
            })
    keys = ("A", "B", "alpha", "beta")
    ci: dict[str, dict[str, float]] = {}
    for key in keys:
        vals = np.asarray([s[key] for s in samples], dtype=float)
        if vals.size == 0:
            ci[key] = {"p05": None, "p50": None, "p95": None, "std": None}
        else:
            ci[key] = {
                "p05": float(np.quantile(vals, 0.05)),
                "p50": float(np.quantile(vals, 0.50)),
                "p95": float(np.quantile(vals, 0.95)),
                "std": float(np.std(vals)),
            }
    return {
        "n_boot": int(n_boot),
        "n_success": len(samples),
        "seed": int(seed),
        "l_inf": float(l_inf),
        "ci": ci,
        "samples": samples,
        "note": "bootstrap over digitized points only; excludes digitization and model-specification uncertainty",
    }


def bootstrap_band(
    bootstrap: dict[str, Any],
    params: float,
    tokens: float,
) -> dict[str, float]:
    """用 bootstrap 拟合样本在给定 (N, D) 上给出预测损失的 5/50/95 分位。"""
    vals = []
    for s in bootstrap.get("samples", []):
        pred = (
            float(bootstrap.get("l_inf", 0.0))
            + s["A"] * float(params) ** (-s["alpha"])
            + s["B"] * float(tokens) ** (-s["beta"])
        )
        if math.isfinite(pred):
            vals.append(pred)
    if not vals:
        return {"p05": None, "p50": None, "p95": None, "n": 0}
    arr = np.asarray(vals, dtype=float)
    return {
        "p05": float(np.quantile(arr, 0.05)),
        "p50": float(np.quantile(arr, 0.50)),
        "p95": float(np.quantile(arr, 0.95)),
        "n": int(arr.size),
    }


def load_published_coefficients(csv_path: str | Path) -> list[dict[str, Any]]:
    """读取论文公开系数表（仅用于正文对照，不参与拟合）。"""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"找不到系数文件：{path}")
    out: list[dict[str, Any]] = []
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            item: dict[str, Any] = dict(row)
            try:
                item["value"] = float(row["value"])
            except (KeyError, TypeError, ValueError):
                pass
            out.append(item)
    return out


__all__ = [
    "Point",
    "load_points",
    "predict_loss",
    "fit_powerlaw",
    "compute_allocation",
    "bootstrap_fit",
    "bootstrap_band",
    "load_published_coefficients",
]