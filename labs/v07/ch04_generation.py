"""7.4 CPU Lab：潜空间占位 + DiT-lite flow matching 的采样步数-质量代理曲线。

运行：python -m labs.v07.ch04_generation
输出：outputs/v07/ch04.json，plots/v07_ch04_generation.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from llmbook.multimodal.diffusion import make_ring_data
from llmbook.multimodal.generation import DiTLite, LatentDummy, pairwise_distance, sample_steps
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_MODES = 8


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    torch.set_num_threads(1)
    latent = LatentDummy(4)
    img = torch.randn(2, 1, 16, 16)
    z = latent(img)
    rec = latent.reconstruct(z)

    x_all, labels_all, centers = make_ring_data(2048, N_MODES, noise=0.1, seed=SEED)
    g = torch.Generator().manual_seed(SEED)
    model = DiTLite(d=32, depth=2, n_heads=4, in_dim=2)
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.Adam(model.parameters(), lr=2e-3)
    losses = []
    for step in range(600):
        idx = torch.randint(0, len(x_all), (128,), generator=g)
        x0 = x_all[idx].unsqueeze(1)             # (B,1,2)
        x1 = torch.randn(128, 1, 2, generator=g)
        t = torch.rand(128, generator=g)
        tt = t.view(-1, 1, 1)
        xt = (1 - tt) * x0 + tt * x1
        target = x1 - x0
        cond_ids = labels_all[idx]
        opt.zero_grad()
        v = model(xt, t, cond_ids)
        loss = torch.mean((v - target) ** 2)
        loss.backward()
        opt.step()
        if step % 30 == 0:
            losses.append(float(loss.item()))

    ref_ids = torch.arange(256) % N_MODES
    # 参考样本：与生成样本同条件分布，从 8 个模式附近真实采样
    g2 = torch.Generator().manual_seed(SEED + 5)
    ref = centers[ref_ids] + 0.1 * torch.randn(256, 2, generator=g2)

    sweep = []
    plot_samples = {}
    with torch.no_grad():
        for n_steps in (2, 4, 8, 16):
            s = sample_steps(model, n_steps, 256, ref_ids, seed=SEED + 10)
            d = pairwise_distance(s, ref)
            var = float(s.var(dim=0).mean().item())
            sweep.append({"n_steps": n_steps, "toy_energy_distance": d, "sample_variance": var})
            plot_samples[n_steps] = s
        probe = torch.zeros(1, 1, 2)
        out_a = model(probe, torch.tensor([0.5]), torch.tensor([0]))
        out_b = model(probe, torch.tensor([0.5]), torch.tensor([3]))
        cond_effect = float((out_a - out_b).norm().item())

    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    steps = [r["n_steps"] for r in sweep]
    axes[0].plot(steps, [r["toy_energy_distance"] for r in sweep], marker="o")
    axes[0].set_xscale("log", base=2); axes[0].set_xticks(steps); axes[0].set_xticklabels(steps)
    axes[0].set_xlabel("Euler steps"); axes[0].set_ylabel("toy energy distance (lower better)")
    axes[0].set_title("steps vs toy distance proxy"); axes[0].grid(alpha=0.25)
    axes[1].scatter(ref[:, 0], ref[:, 1], s=5, alpha=0.35, label="reference")
    axes[1].scatter(plot_samples[16][:, 0], plot_samples[16][:, 1], s=5, alpha=0.6, label="16-step samples")
    axes[1].set_title("conditional samples at 16 steps"); axes[1].legend(fontsize=8); axes[1].set_aspect("equal")
    axes[2].plot([i * 30 for i in range(len(losses))], losses)
    axes[2].set_xlabel("training step"); axes[2].set_title("DiT-lite FM velocity loss"); axes[2].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(ROOT / "plots/v07_ch04_generation.svg")
    plt.close(fig)

    d2, d16 = sweep[0]["toy_energy_distance"], sweep[-1]["toy_energy_distance"]
    assertions = [
        {"name": "latent_compression", "expected": "f=4: 16 tokens vs 256 pixels, ratio 1/16, reconstruct 16x16",
         "actual": f"tokens={latent.token_count()}, ratio={latent.flops_ratio(4)}, rec={tuple(rec.shape)}",
         "passed": bool(latent.token_count() == 16 and abs(latent.flops_ratio(4) - 1 / 16) < 1e-9 and rec.shape == img.shape)},
        {"name": "text_condition_changes_output", "expected": "different text ids produce different velocity predictions",
         "actual": f"||v(id0)-v(id3)||={cond_effect:.4f}", "passed": bool(cond_effect > 1e-3)},
        {"name": "distance_decreases_with_steps", "expected": "d(16) < 0.8 * d(2)",
         "actual": f"d2={d2:.4f} -> d16={d16:.4f}", "passed": bool(d16 < 0.8 * d2)},
        {"name": "plateau_and_noncollapse", "expected": "d(16) <= d(8) and all sample variance > 0.05",
         "actual": f"d8={sweep[2]['toy_energy_distance']:.4f}, d16={d16:.4f}, var={[round(r['sample_variance'], 3) for r in sweep]}",
         "passed": bool(d16 <= sweep[2]["toy_energy_distance"] and all(r["sample_variance"] > 0.05 for r in sweep))},
    ]
    data = {
        "chapter": "7.4", "lab": "lab_generation_steps_proxy", "seed": SEED,
        "config": {"n_data": 2048, "n_modes": N_MODES, "dit_d": 32, "dit_depth": 2, "dit_heads": 4,
                   "train_steps": 600, "batch": 128, "steps_sweep": [2, 4, 8, 16], "n_eval": 256},
        "metrics": {"latent": {"f": 4, "pixels": "16x16=256", "tokens": latent.token_count(),
                               "flops_ratio": latent.flops_ratio(4), "latent_shape": list(z.shape)},
                    "dit_params": n_params, "fm_loss_first": losses[0], "fm_loss_last": losses[-1],
                    "fm_losses": losses, "step_sweep": sweep, "text_condition_effect": cond_effect,
                    "metric_note": "toy_energy_distance 是 2D 能量距离代理，不是 FID；真实 FID 需 Inception 特征与独立参考集"},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v07_ch04_generation.svg"],
    }
    write_json(ROOT / "outputs/v07/ch04.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print("params", n_params, "latent", z.shape, "rec", rec.shape)
    print("loss", losses[0], losses[-1], "cond_effect", cond_effect)
    for r in sweep:
        print(r)
    return data


if __name__ == "__main__":
    main()
