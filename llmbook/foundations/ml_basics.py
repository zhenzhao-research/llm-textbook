"""0.5 机器学习基础：合成回归、岭回归多项式拟合、学习曲线与偏差-方差分解（numpy）。"""

from __future__ import annotations

import numpy as np


def make_synthetic_data(n: int, noise: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """一维回归：x~U(-3,3)，y=sin(x)+N(0,noise^2)。"""
    x = rng.uniform(-3.0, 3.0, size=n)
    y = np.sin(x) + noise * rng.standard_normal(n)
    return x, y


def poly_features(x: np.ndarray, degree: int) -> np.ndarray:
    """原始特征先缩放到 [-1,1]（u=x/3）再取幂，避免高阶多项式病态；不改变模型族。"""
    x = np.asarray(x, dtype=np.float64).reshape(-1) / 3.0
    return np.stack([x ** k for k in range(degree + 1)], axis=1)


def fit_polynomial(x: np.ndarray, y: np.ndarray, degree: int, ridge: float) -> np.ndarray:
    """闭式岭回归；不惩罚截距项。返回升幂系数 w=[b, w1, ..., wd]。"""
    X = poly_features(x, degree)
    reg = ridge * np.eye(degree + 1)
    reg[0, 0] = 0.0
    return np.linalg.solve(X.T @ X + reg, X.T @ np.asarray(y, dtype=np.float64))


def predict_polynomial(w: np.ndarray, x: np.ndarray) -> np.ndarray:
    return poly_features(x, len(w) - 1) @ w


def mse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2))


def learning_curve(degrees: list[int], ridge_grid: list[float], n_train_grid: list[int],
                   rng: np.random.Generator, n_test: int = 800, noise: float = 0.25) -> dict:
    """在小验证集上选 (degree, ridge)，再扫训练集大小记录 train/test MSE。"""
    x_val, y_val = make_synthetic_data(300, noise, rng)
    x_test, y_test = make_synthetic_data(n_test, noise, rng)
    best = None
    for d in degrees:
        for lam in ridge_grid:
            w = fit_polynomial(x_val, y_val, d, lam)
            val = mse(y_val, predict_polynomial(w, x_val))
            if best is None or val < best["val_mse"]:
                best = {"degree": d, "ridge": lam, "val_mse": val}
    curve = []
    for n in n_train_grid:
        x_tr, y_tr = make_synthetic_data(n, noise, rng)
        w = fit_polynomial(x_tr, y_tr, best["degree"], best["ridge"])
        curve.append({"n_train": n, "train_mse": mse(y_tr, predict_polynomial(w, x_tr)),
                      "test_mse": mse(y_test, predict_polynomial(w, x_test))})
    return {"selected": best, "curve": curve}


def bias_variance_decomp(model_fn, x_test: np.ndarray, y_test: np.ndarray, n_repeats: int,
                         seed: int = 42) -> dict[str, float]:
    """对回归做重复采样：bias² = mean((mean_pred - y_test)²)，variance = mean(var(pred))。"""
    preds = np.stack([model_fn(seed + r) for r in range(n_repeats)], axis=0)
    mean_pred = preds.mean(axis=0)
    bias2 = float(np.mean((mean_pred - y_test) ** 2))
    variance = float(np.mean(preds.var(axis=0)))
    return {"bias2": bias2, "variance": variance, "total_expected_mse": float(np.mean((preds - y_test[None, :]) ** 2))}