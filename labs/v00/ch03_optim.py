"""0.3 CPU Lab：手写 AdamW 与 SGD/Momentum 优化轨迹对比。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.foundations.optim import AdamW, optimization_trajectory, quadratic_matrix, rosenbrock
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def main() -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)
    A = quadratic_matrix(50.0, 0.4)
    n_steps = 200
    runs = {
        "SGD": optimization_trajectory("SGD", 0.03, n_steps, rng),
        "Momentum": optimization_trajectory("Momentum", 0.012, n_steps, rng),
        "AdamW": optimization_trajectory("AdamW", 0.1, n_steps, rng),
    }
    lr_sweep = [optimization_trajectory("AdamW", lr, 100, rng) for lr in (1e-3, 1e-2, 1e-1)]
    wd_sweep = [optimization_trajectory("AdamW", 0.05, n_steps, rng, weight_decay=wd) for wd in (0.0, 0.01, 0.1)]

    # Rosenbrock：从 (-1.2, 1) 出发 AdamW 下降 + 解析梯度数值校验
    x = np.array([-1.2, 1.0])
    opt = AdamW([x], lr=0.01)
    rb_losses = []
    for _ in range(300):
        f, g = rosenbrock(x)
        rb_losses.append(f)
        opt.zero_grad(); opt.grads[0][:] = g; opt.step()
    f_final, g_final = rosenbrock(x)
    eps = 1e-6
    fd = np.array([(rosenbrock(np.array([-1.2 + eps, 1.0]))[0] - rosenbrock(np.array([-1.2 - eps, 1.0]))[0]) / (2 * eps),
                   (rosenbrock(np.array([-1.2, 1.0 + eps]))[0] - rosenbrock(np.array([-1.2, 1.0 - eps]))[0]) / (2 * eps)])
    fd_err = float(np.max(np.abs(fd - rosenbrock(np.array([-1.2, 1.0]))[1])))

    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    xs = np.linspace(-1.3, 1.3, 200); ys = np.linspace(-1.3, 1.3, 200)
    X, Y = np.meshgrid(xs, ys)
    Z = 0.5 * (A[0, 0] * X ** 2 + 2 * A[0, 1] * X * Y + A[1, 1] * Y ** 2)
    axes[0].contour(X, Y, Z, levels=np.logspace(-2, 1.2, 14), cmap="Greys", linewidths=0.6)
    for name, r in runs.items():
        pts = np.array([s["x"] for s in r["trajectory"]])
        axes[0].plot(pts[:, 0], pts[:, 1], label=f"{name} (final {r['final_loss']:.2e})", lw=1.2)
    axes[0].set_title("ill-conditioned quadratic (cond=50)"); axes[0].legend(fontsize=7); axes[0].set_xlim(-1.3, 1.3); axes[0].set_ylim(-1.3, 1.3)
    for name, r in runs.items():
        axes[1].semilogy([s["step"] for s in r["trajectory"]], [max(s["loss"], 1e-12) for s in r["trajectory"]], label=name)
    axes[1].set_xlabel("step"); axes[1].set_ylabel("f(x)"); axes[1].set_title("loss trajectories"); axes[1].legend(fontsize=8); axes[1].grid(alpha=0.25)
    axes[2].semilogy(range(len(rb_losses)), rb_losses)
    axes[2].set_xlabel("step"); axes[2].set_ylabel("Rosenbrock f"); axes[2].set_title("AdamW on Rosenbrock (-1.2, 1)"); axes[2].grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v00_ch03_optim.svg"); plt.close(fig)

    sgd, adam, mom = runs["SGD"], runs["AdamW"], runs["Momentum"]
    assertions = [
        {"name": "adamw_beats_sgd_ill_conditioned", "expected": "AdamW final_loss < 0.1 * SGD final_loss",
         "actual": f"AdamW={adam['final_loss']:.3e}, SGD={sgd['final_loss']:.3e}, Momentum={mom['final_loss']:.3e}",
         "passed": bool(adam["final_loss"] < 0.1 * sgd["final_loss"])},
        {"name": "weight_decay_shrinks_norm", "expected": "weight_norm(wd=0.1) < weight_norm(wd=0)",
         "actual": f"wd0={wd_sweep[0]['weight_norm']:.4f}, wd.01={wd_sweep[1]['weight_norm']:.4f}, wd.1={wd_sweep[2]['weight_norm']:.4f}",
         "passed": bool(wd_sweep[2]["weight_norm"] < wd_sweep[0]["weight_norm"] and wd_sweep[1]["weight_norm"] < wd_sweep[0]["weight_norm"])},
        {"name": "lr_sweep_direction", "expected": "final_loss(1e-1) < final_loss(1e-2) < final_loss(1e-3)",
         "actual": str([round(r["final_loss"], 5) for r in lr_sweep]),
         "passed": bool(lr_sweep[2]["final_loss"] < lr_sweep[1]["final_loss"] < lr_sweep[0]["final_loss"])},
        {"name": "rosenbrock_grad_and_descent", "expected": "analytic grad matches finite diff (<1e-4); loss decreases",
         "actual": f"fd_err={fd_err:.2e}, loss {rb_losses[0]:.3f}->{f_final:.4f}, grad_norm={np.linalg.norm(g_final):.4f}",
         "passed": bool(fd_err < 1e-4 and f_final < rb_losses[0])},
    ]
    data = {
        "chapter": "0.3", "lab": "adamw_trajectories", "seed": SEED,
        "config": {"quadratic_cond": 50.0, "n_steps": 200, "lr_by_optimizer": {"SGD": 0.03, "Momentum": 0.012, "AdamW": 0.1},
                   "lr_sweep": [1e-3, 1e-2, 1e-1], "wd_sweep": [0.0, 0.01, 0.1], "rosenbrock_steps": 300},
        "metrics": {"optimizer": "AdamW", "lr": 0.1, "final_loss": adam["final_loss"], "grad_norm": adam["grad_norm"],
                    "weight_norm": adam["weight_norm"], "n_steps": n_steps,
                    "runs": {k: {kk: vv for kk, vv in v.items() if kk != "trajectory"} for k, v in runs.items()},
                    "lr_sweep": [{k: v[k] for k in ("lr", "final_loss", "grad_norm")} for v in lr_sweep],
                    "wd_sweep": [{k: v[k] for k in ("weight_decay", "final_loss", "weight_norm")} for v in wd_sweep],
                    "rosenbrock": {"loss_start": rb_losses[0], "loss_end": f_final, "finite_diff_err": fd_err,
                                   "final_x": x.tolist()},
                    "trajectory": adam["trajectory"]},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v00_ch03_optim.svg"],
    }
    write_json(ROOT / "outputs/v00/ch03.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for k, v in runs.items():
        print(k, v["final_loss"], v["weight_norm"])
    print("lr", [(r["lr"], round(r["final_loss"], 4)) for r in lr_sweep])
    print("wd", [(r["weight_decay"], round(r["weight_norm"], 4)) for r in wd_sweep])
    print("rosen", rb_losses[0], f_final, fd_err)
    return data


if __name__ == "__main__":
    main()