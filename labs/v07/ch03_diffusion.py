"""7.3 CPU Lab：2D 八高斯环上的 DDPM 与 flow matching。

运行：python -m labs.v07.ch03_diffusion
输出：outputs/v07/ch03.json，plots/v07_ch03_diffusion.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn.functional as F

from llmbook.multimodal.diffusion import (ForwardSchedule, TimeMLP, cfg_combine, ddim_sample,
                                          ddpm_loss, flow_path, fm_loss, make_ring_data, sample_ode)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_MODES = 8


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    torch.set_num_threads(1)
    x0_all, labels_all, centers = make_ring_data(2048, N_MODES, seed=SEED)
    g = torch.Generator().manual_seed(SEED)
    sched = ForwardSchedule(1e-4, 0.05, T=40)

    # DDPM: 条件模式 one-hot，30% 概率丢弃为 null（供 CFG）
    eps_model = TimeMLP(x_dim=2, cond_dim=N_MODES, hidden=96)
    opt = torch.optim.Adam(eps_model.parameters(), lr=2e-3)
    ddpm_losses = []
    for step in range(500):
        idx = torch.randint(0, len(x0_all), (128,), generator=g)
        x0 = x0_all[idx]
        t = torch.randint(0, sched.T, (128,), generator=g)
        eps = torch.randn(128, 2, generator=g)
        cond = F.one_hot(labels_all[idx], N_MODES).float()
        drop = (torch.rand(128, generator=g) < 0.3).unsqueeze(1)
        cond = cond.masked_fill(drop, 0.0)
        opt.zero_grad()
        loss = ddpm_loss(eps_model, x0, t, eps, sched, cond=cond)
        loss.backward()
        opt.step()
        if step % 25 == 0:
            ddpm_losses.append(float(loss.item()))
    # FM
    vel_model = TimeMLP(x_dim=2, cond_dim=N_MODES, hidden=96)
    opt2 = torch.optim.Adam(vel_model.parameters(), lr=2e-3)
    fm_losses = []
    for step in range(500):
        idx = torch.randint(0, len(x0_all), (128,), generator=g)
        x0 = x0_all[idx]
        x1 = torch.randn(128, 2, generator=g)
        t = torch.rand(128, generator=g)
        cond = F.one_hot(labels_all[idx], N_MODES).float()
        drop = (torch.rand(128, generator=g) < 0.3).unsqueeze(1)
        cond = cond.masked_fill(drop, 0.0)
        opt2.zero_grad()
        loss = fm_loss(vel_model, x0, x1, t, cond=cond)
        loss.backward()
        opt2.step()
        if step % 25 == 0:
            fm_losses.append(float(loss.item()))

    mode_centers = centers[:N_MODES]
    eval_labels = torch.arange(128) % N_MODES
    cond_eval = F.one_hot(eval_labels, N_MODES).float()
    with torch.no_grad():
        ddpm_samples = ddim_sample(eps_model, sched, 128, cond=cond_eval, w=1.0, seed=SEED + 1)
        fm_samples = sample_ode(vel_model, torch.randn(128, 2, generator=g), steps=20, cond=cond_eval, w=1.0)
        nearest = torch.cdist(ddpm_samples, mode_centers).min(dim=1).values
        ddpm_mode_dist = float(nearest.mean().item())
        nearest_fm = torch.cdist(fm_samples, mode_centers).min(dim=1).values
        fm_mode_dist = float(nearest_fm.mean().item())

        cfg_rows = []
        for w in (0.0, 1.0, 3.0):
            s = ddim_sample(eps_model, sched, 128, cond=cond_eval, w=w, seed=SEED + 2)
            d_req = (s - mode_centers[eval_labels]).norm(dim=1)
            nearest_idx = torch.cdist(s, mode_centers).argmin(dim=1)
            purity = float((nearest_idx == eval_labels).float().mean().item())
            cfg_rows.append({"w": w, "spread_to_requested_mode": float(d_req.mean().item()),
                             "mode_purity": purity, "sample_std": float(s.std(dim=0).mean().item())})
        # 无条件下无条件模型输出（fitness 到任一模式中心的距离）
        null = torch.zeros(128, N_MODES)
        uncond = ddim_sample(eps_model, sched, 128, cond=null, w=0.0, seed=SEED + 3)
        uncond_dist = float(torch.cdist(uncond, mode_centers).min(dim=1).values.mean().item())

    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    axes[0].plot([i * 25 for i in range(len(ddpm_losses))], ddpm_losses, label="DDPM ε loss")
    axes[0].plot([i * 25 for i in range(len(fm_losses))], fm_losses, label="FM velocity loss")
    axes[0].set_xlabel("training step"); axes[0].set_title("loss curves (2D ring)")
    axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    axes[1].scatter(x0_all[:, 0], x0_all[:, 1], s=2, alpha=0.25, label="data")
    axes[1].scatter(fm_samples[:, 0], fm_samples[:, 1], s=6, alpha=0.6, label="FM samples")
    axes[1].set_title("FM ODE samples"); axes[1].legend(fontsize=8); axes[1].set_aspect("equal")
    axes[2].scatter(ddpm_samples[:, 0], ddpm_samples[:, 1], s=6, c=eval_labels.numpy(), cmap="tab10")
    axes[2].set_title("DDPM (DDIM inversion) samples, w=1"); axes[2].set_aspect("equal")
    fig.tight_layout()
    fig_path = ROOT / "plots/v07_ch03_diffusion.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "ddpm_loss_decreases", "expected": "last < 0.7 * first",
         "actual": f"{ddpm_losses[0]:.3f} -> {ddpm_losses[-1]:.3f}",
         "passed": bool(ddpm_losses[-1] < 0.7 * ddpm_losses[0])},
        {"name": "fm_loss_decreases", "expected": "last < 0.7 * first",
         "actual": f"{fm_losses[0]:.3f} -> {fm_losses[-1]:.3f}",
         "passed": bool(fm_losses[-1] < 0.7 * fm_losses[0])},
        {"name": "samples_near_data_modes", "expected": "mean nearest-mode dist < 0.65 for both",
         "actual": f"ddpm={ddpm_mode_dist:.3f}, fm={fm_mode_dist:.3f}",
         "passed": bool(ddpm_mode_dist < 0.65 and fm_mode_dist < 0.65)},
        {"name": "cfg_sharpens_condition", "expected": "w=3 spread < w=0 spread and purity w=3 > w=0",
         "actual": f"spread {cfg_rows[0]['spread_to_requested_mode']:.3f}->{cfg_rows[-1]['spread_to_requested_mode']:.3f}, purity {cfg_rows[0]['mode_purity']:.3f}->{cfg_rows[-1]['mode_purity']:.3f}",
         "passed": bool(cfg_rows[-1]["spread_to_requested_mode"] < cfg_rows[0]["spread_to_requested_mode"]
                        and cfg_rows[-1]["mode_purity"] > cfg_rows[0]["mode_purity"])},
    ]
    data = {
        "chapter": "7.3", "lab": "lab_diffusion_flow_2d", "seed": SEED,
        "config": {"n_data": 2048, "n_modes": N_MODES, "radius": 2.0, "T": 40,
                   "ddpm_steps": 500, "fm_steps": 500, "batch": 128, "ode_steps": 20},
        "metrics": {"ddpm_losses": ddpm_losses, "fm_losses": fm_losses,
                    "ddpm_loss_start": ddpm_losses[0], "ddpm_loss_end": ddpm_losses[-1],
                    "fm_loss_start": fm_losses[0], "fm_loss_end": fm_losses[-1],
                    "ddpm_mean_nearest_mode_dist": ddpm_mode_dist,
                    "fm_mean_nearest_mode_dist": fm_mode_dist,
                    "uncond_mean_nearest_mode_dist": uncond_dist,
                    "cfg_sweep": cfg_rows,
                    "eps_to_score_identity": "score = -eps / sqrt(1-alpha_bar_t)"},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v07_ch03_diffusion.svg"],
    }
    write_json(ROOT / "outputs/v07/ch03.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print("ddpm", ddpm_losses[0], ddpm_losses[-1], ddpm_mode_dist)
    print("fm", fm_losses[0], fm_losses[-1], fm_mode_dist)
    print(cfg_rows, "uncond", uncond_dist)
    return data


if __name__ == "__main__":
    main()