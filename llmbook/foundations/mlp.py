"""0.6 深度学习与自动微分：手写 NumPy MLP 反向传播 + PyTorch 对照（float64）。"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


def make_spiral(n_per_class: int = 100, n_classes: int = 3, noise: float = 0.12, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """二维多类螺旋数据，供 0.6 与卷 0 综合项目共用。"""
    rng = np.random.default_rng(seed)
    xs, ys = [], []
    for c in range(n_classes):
        r = np.linspace(0.15, 1.0, n_per_class)
        theta = np.linspace(c * 2 * np.pi / n_classes, (c + 1.6) * 2 * np.pi / n_classes, n_per_class) + rng.normal(0, noise, n_per_class)
        xs.append(np.stack([r * np.cos(theta), r * np.sin(theta)], axis=1))
        ys.append(np.full(n_per_class, c, dtype=np.int64))
    X = np.concatenate(xs, axis=0) + rng.normal(0, noise * 0.35, (n_classes * n_per_class, 2))
    y = np.concatenate(ys, axis=0)
    perm = rng.permutation(len(y))
    return X[perm], y[perm]


def softmax(logits: np.ndarray) -> np.ndarray:
    z = logits - logits.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


class NumpyMLP:
    """ReLU 隐藏层 + 线性输出的全连接网络；梯度存于 `grads`。"""

    def __init__(self, sizes: list[int], seed: int = 42):
        if len(sizes) < 2:
            raise ValueError("sizes 至少含输入与输出")
        self.sizes = list(sizes)
        rng = np.random.default_rng(seed)
        self.params: dict[str, np.ndarray] = {}
        for i, (a, b) in enumerate(zip(sizes[:-1], sizes[1:])):
            self.params[f"W{i}"] = rng.normal(0, np.sqrt(2.0 / a), size=(a, b))
            self.params[f"b{i}"] = np.zeros(b)
        self.grads: dict[str, np.ndarray] = {}
        self._cache: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
        self._logits: np.ndarray | None = None

    def parameters(self) -> dict[str, np.ndarray]:
        return self.params

    def forward(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype=np.float64)
        if X.ndim == 1:
            X = X[None, :]
        A = X
        self._cache = []
        n_layers = len(self.sizes) - 1
        for i in range(n_layers):
            Z = A @ self.params[f"W{i}"] + self.params[f"b{i}"]
            self._cache.append((A, Z, A))       # A_prev, Z_pre, placeholder
            if i < n_layers - 1:
                A = np.maximum(0.0, Z)           # ReLU 前向
            else:
                A = Z
        self._logits = A
        return A

    def loss(self, logits: np.ndarray, y: np.ndarray) -> float:
        p = softmax(logits)
        y = np.asarray(y, dtype=np.int64)
        return float(-np.mean(np.log(p[np.arange(len(y)), y] + 1e-300)))

    def backward(self, y: np.ndarray) -> dict[str, np.ndarray]:
        if self._logits is None:
            raise RuntimeError("先调用 forward")
        y = np.asarray(y, dtype=np.int64)
        n = len(y)
        p = softmax(self._logits)
        dz = p.copy()
        dz[np.arange(n), y] -= 1.0
        dz /= n                                  # 输出层：softmax+CE 对 logits 梯度 = p - y
        n_layers = len(self.sizes) - 1
        self.grads = {}
        for i in reversed(range(n_layers)):
            A_prev, Z, _ = self._cache[i]
            self.grads[f"W{i}"] = A_prev.T @ dz
            self.grads[f"b{i}"] = dz.sum(axis=0)
            if i > 0:
                dA_prev = dz @ self.params[f"W{i}"].T
                Z_prev = self._cache[i - 1][1]
                dz = dA_prev * (Z_prev > 0)      # ReLU 局部导数：1{z>0}
        return self.grads

    def predict(self, X: np.ndarray) -> np.ndarray:
        return softmax(self.forward(X)).argmax(axis=1)

    def accuracy(self, X: np.ndarray, y: np.ndarray) -> float:
        return float(np.mean(self.predict(X) == np.asarray(y)))


class TorchMLP(nn.Module):
    """与 NumpyMLP 同结构的 torch 对照（float64），用于 autograd 梯度对齐。"""

    def __init__(self, sizes: list[int], seed: int = 42):
        super().__init__()
        torch.manual_seed(seed)
        layers: list[nn.Module] = []
        for i, (a, b) in enumerate(zip(sizes[:-1], sizes[1:])):
            lin = nn.Linear(a, b, dtype=torch.float64)
            layers.append(lin)
            if i < len(sizes) - 2:
                layers.append(nn.ReLU())
        self.net = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    def load_from_numpy(self, mlp: NumpyMLP) -> None:
        with torch.no_grad():
            li = 0
            for m in self.net:
                if isinstance(m, nn.Linear):
                    m.weight.copy_(torch.from_numpy(mlp.params[f"W{li}"].T))
                    m.bias.copy_(torch.from_numpy(mlp.params[f"b{li}"]))
                    li += 1

    def loss(self, logits: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        return F.cross_entropy(logits, y)


def gradcheck(numpy_mlp: NumpyMLP, torch_mlp: TorchMLP, X: np.ndarray, y: np.ndarray, tol: float = 1e-8) -> dict:
    """把同一组参数装进 torch，比较手写 backward 与 autograd 的逐层梯度。"""
    torch_mlp.load_from_numpy(numpy_mlp)
    torch_mlp.zero_grad()
    xt = torch.from_numpy(np.asarray(X, dtype=np.float64))
    yt = torch.from_numpy(np.asarray(y, dtype=np.int64))
    logits_t = torch_mlp(xt)
    loss_t = torch_mlp.loss(logits_t, yt)
    loss_t.backward()
    logits_np = numpy_mlp.forward(X)
    loss_np = numpy_mlp.loss(logits_np, y)
    numpy_mlp.backward(y)
    per_layer = {}
    li = 0
    for m in torch_mlp.net:
        if isinstance(m, nn.Linear):
            dw = np.max(np.abs(numpy_mlp.grads[f"W{li}"] - m.weight.grad.numpy().T))
            db = np.max(np.abs(numpy_mlp.grads[f"b{li}"] - m.bias.grad.numpy()))
            per_layer[f"layer{li}"] = float(max(dw, db))
            li += 1
    max_diff = float(max(per_layer.values()))
    return {"max_grad_diff": max_diff, "per_layer_grad_diff": per_layer,
            "max_loss_diff": float(abs(loss_np - loss_t.item())), "passed": bool(max_diff < tol and abs(loss_np - loss_t.item()) < tol)}