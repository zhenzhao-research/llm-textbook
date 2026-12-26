"""0.6 CPU Lab：手写 MLP 反向传播、gradcheck 对齐 autograd、AdamW 训练三螺旋分类。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from llmbook.foundations.mlp import NumpyMLP, TorchMLP, gradcheck, make_spiral, softmax
from llmbook.foundations.optim import AdamW
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def main() -> dict:
    t0 = time.perf_counter()
    torch.set_num_threads(1)
    X_tr, y_tr = make_spiral(100, 3, 0.10, seed=SEED)
    X_te, y_te = make_spiral(40, 3, 0.10, seed=SEED + 1)
    sizes = [2, 32, 32, 3]
    mlp = NumpyMLP(sizes, seed=SEED)
    tmlp = TorchMLP(sizes, seed=SEED)
    gc = gradcheck(mlp, tmlp, X_tr[:8], y_tr[:8], tol=1e-8)

    n_params = sum(p.size for p in mlp.params.values())
    opt = AdamW(list(mlp.params.values()), lr=0.05, weight_decay=1e-3)
    losses, acc_curve = [], []
    n_steps = 300
    for step in range(n_steps):
        logits = mlp.forward(X_tr)
        loss = mlp.loss(logits, y_tr)
        mlp.backward(y_tr)
        for k in mlp.params:
            opt.grads[list(mlp.params.keys()).index(k)][:] = mlp.grads[k]
        opt.step()
        if step % 15 == 0:
            losses.append(loss); acc_curve.append(mlp.accuracy(X_tr, y_tr))
    final_logits = mlp.forward(X_tr)
    final_loss = mlp.loss(final_logits, y_tr)
    train_acc = mlp.accuracy(X_tr, y_tr)
    test_acc = mlp.accuracy(X_te, y_te)

    # 决策边界图
    gx, gy = np.meshgrid(np.linspace(-1.4, 1.4, 140), np.linspace(-1.4, 1.4, 140))
    grid = np.stack([gx.ravel(), gy.ravel()], axis=1)
    pred_grid = softmax(mlp.forward(grid)).reshape(140, 140, 3)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].contourf(gx, gy, pred_grid.argmax(axis=2), levels=[-0.5, 0.5, 1.5, 2.5], colors=["#c9daf8", "#f4cccc", "#d9ead3"], alpha=0.7)
    axes[0].scatter(X_tr[:, 0], X_tr[:, 1], c=y_tr, cmap="tab10", s=10, edgecolors="k", linewidths=0.2)
    axes[0].set_title(f"numpy MLP decision boundary (test acc={test_acc:.3f})"); axes[0].set_aspect("equal")
    axes[1].plot(np.arange(len(losses)) * 15, losses, label="train loss")
    axes[1].set_xlabel("step"); axes[1].set_ylabel("cross-entropy"); axes[1].set_title("hand-written backward + AdamW")
    axes[1].grid(alpha=0.25)
    ax2 = axes[1].twinx(); ax2.plot(np.arange(len(acc_curve)) * 15, acc_curve, color="#d95f5f", label="train acc"); ax2.set_ylabel("train acc")
    axes[1].legend(loc="upper right", fontsize=8); ax2.legend(loc="lower right", fontsize=8)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v00_ch06_mlp.svg"); plt.close(fig)

    assertions = [
        {"name": "gradcheck_matches_autograd", "expected": "max_grad_diff < 1e-8 (float64)",
         "actual": f"max={gc['max_grad_diff']:.2e}, per_layer={gc['per_layer_grad_diff']}, loss_diff={gc['max_loss_diff']:.2e}",
         "passed": bool(gc["passed"])},
        {"name": "loss_decreases_strongly", "expected": "final_loss < 0.35 * first_loss",
         "actual": f"{losses[0]:.3f} -> {final_loss:.3f}",
         "passed": bool(final_loss < 0.35 * losses[0])},
        {"name": "accuracy_above_random", "expected": "train_acc >= 0.9 and test_acc >= 0.85 (random=1/3)",
         "actual": f"train={train_acc:.3f}, test={test_acc:.3f}",
         "passed": bool(train_acc >= 0.9 and test_acc >= 0.85)},
        {"name": "param_count_formula", "expected": "2*32+32 + 32*32+32 + 32*3+3 = 1251",
         "actual": f"n_params={n_params}, sizes={sizes}",
         "passed": bool(n_params == 1251)},
    ]
    data = {
        "chapter": "0.6", "lab": "numpy_mlp_gradcheck", "seed": SEED,
        "config": {"sizes": sizes, "n_train": len(y_tr), "n_test": len(y_te), "n_steps": 300,
                   "optimizer": "AdamW(lr=0.05, weight_decay=1e-3)", "dtype": "float64"},
        "metrics": {"seed": SEED, "sizes": sizes, "n_params": n_params, "n_steps": n_steps,
                    "final_loss": final_loss, "initial_loss": losses[0], "train_acc": train_acc, "test_acc": test_acc,
                    "max_grad_diff": gc["max_grad_diff"], "per_layer_grad_diff": gc["per_layer_grad_diff"],
                    "max_loss_diff": gc["max_loss_diff"], "losses": losses, "acc_curve": acc_curve},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v00_ch06_mlp.svg"],
    }
    write_json(ROOT / "outputs/v00/ch06.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print("grad", gc, "loss", losses[0], final_loss, "acc", train_acc, test_acc, "params", n_params)
    return data


if __name__ == "__main__":
    main()