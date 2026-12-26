"""0.3 微积分与优化：手写 AdamW、SGD/Momentum、Rosenbrock 与二维二次函数轨迹（numpy）。"""

from __future__ import annotations

import numpy as np


class AdamW:
    """解耦权重衰减 AdamW，参数数组原地更新。梯度放在 `self.grads`。"""

    def __init__(self, params: list[np.ndarray], lr: float, betas: tuple[float, float] = (0.9, 0.999),
                 eps: float = 1e-8, weight_decay: float = 0.0):
        if lr <= 0:
            raise ValueError("lr 需 > 0")
        self.params = params
        self.lr, self.betas, self.eps, self.weight_decay = lr, betas, eps, weight_decay
        self.grads = [np.zeros_like(p) for p in params]
        self.m = [np.zeros_like(p) for p in params]
        self.v = [np.zeros_like(p) for p in params]
        self.t = 0

    def zero_grad(self) -> None:
        for g in self.grads:
            g.fill(0.0)

    def step(self) -> None:
        self.t += 1
        b1, b2 = self.betas
        for p, g, m, v in zip(self.params, self.grads, self.m, self.v):
            m *= b1; m += (1 - b1) * g
            v *= b2; v += (1 - b2) * (g * g)
            mhat = m / (1 - b1 ** self.t)
            vhat = v / (1 - b2 ** self.t)
            if self.weight_decay:
                p *= (1.0 - self.lr * self.weight_decay)      # 解耦：先独立衰减
            p -= self.lr * mhat / (np.sqrt(vhat) + self.eps)


def rosenbrock(x: np.ndarray) -> tuple[float, np.ndarray]:
    """f(x,y)=100(y-x^2)^2+(1-x)^2 及其解析梯度。"""
    x = np.asarray(x, dtype=np.float64).reshape(2)
    a, b = x
    f = 100.0 * (b - a * a) ** 2 + (1.0 - a) ** 2
    grad = np.array([-400.0 * a * (b - a * a) - 2.0 * (1.0 - a), 200.0 * (b - a * a)])
    return float(f), grad


def quadratic_matrix(cond: float = 50.0, angle: float = 0.4) -> np.ndarray:
    """条件数 cond 的 2x2 旋转二次型矩阵，特征值 1 与 cond。"""
    c, s = np.cos(angle), np.sin(angle)
    Q = np.array([[c, -s], [s, c]])
    return Q @ np.diag([1.0, cond]) @ Q.T


def _run_quad(opt_name: str, lr: float, n_steps: int, weight_decay: float = 0.0,
              A: np.ndarray | None = None, start: tuple[float, float] = (1.0, 1.0)) -> dict:
    A = quadratic_matrix() if A is None else A
    p = np.array(start, dtype=np.float64)
    x = p.copy()
    velocity = np.zeros_like(x)
    opt = AdamW([p], lr=lr, weight_decay=weight_decay) if opt_name == "AdamW" else None
    traj = []
    for t in range(n_steps):
        grad = A @ x
        loss = float(0.5 * x @ A @ x)
        traj.append({"step": t, "x": x.tolist(), "loss": loss})
        if opt_name == "SGD":
            x = x - lr * grad
        elif opt_name == "Momentum":
            velocity = 0.9 * velocity - lr * grad
            x = x + velocity
        elif opt_name == "AdamW":
            opt.params[0][:] = x; opt.grads[0][:] = grad; opt.step(); x = opt.params[0].copy()
        else:
            raise ValueError(f"unknown optimizer {opt_name}")
    final_loss = float(0.5 * x @ A @ x)
    return {"optimizer": opt_name, "lr": lr, "n_steps": n_steps, "weight_decay": weight_decay,
            "final_loss": final_loss, "grad_norm": float(np.linalg.norm(A @ x)),
            "weight_norm": float(np.linalg.norm(x)), "final_x": x.tolist(), "trajectory": traj}


def optimization_trajectory(opt_name: str, lr: float, n_steps: int, rng: np.random.Generator | None = None,
                            weight_decay: float = 0.0) -> dict:
    """在固定病态二次函数上跑 SGD/Momentum/AdamW 轨迹；rng 仅为接口一致保留（本函数全批确定性）。"""
    return _run_quad(opt_name, lr, n_steps, weight_decay=weight_decay)