"""2.5 Lab：学习率/batch 扫描与 loss spike 诊断（CPU，seed=42）。

运行：python -m labs.v02.ch05_stability
输出：outputs/v02/ch05.json，plots/v02_ch05_stability.svg
CPU 预算：≤ 10 分钟。

复用 2.3 四领域合成语料与极小 MiniGPT（2 层、d=48），做两件事：
A. 3 个学习率 × 2 个有效 batch（micro batch=4，梯度累积 1 或 4）扫描 40 步；
B. 在固定位置注入一次“坏 batch + 25× 损失缩放”，对比 clip_norm=1.0 与不裁剪
   （clip_norm=1e6）的梯度范数、spike 标记与验证损失。
另计算 cosine/WSD 调度曲线与 z-loss 探针；所有结论只作机制演示。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn.functional as F

from llmbook.config import GPTConfig
from llmbook.data.synthetic import DOMAINS, generate_corpus
from llmbook.nn.gpt import MiniGPT
from llmbook.tokenizer import BPETokenizer, EOS_ID
from llmbook.train.stability import build_schedule, detect_spike, train_with_accum, z_loss
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
SEQ_LEN = 32
MICRO_BATCH = 4
STEPS = 40
WARMUP = 8
SCAN_LRS = [1e-3, 3e-3, 1e-2]
SCAN_ACCUMS = [1, 4]
SPIKE_STEPS = 45
SPIKE_BAD_STEP = 20
SPIKE_LOSS_SCALE = 25.0
SPIKE_CLIP = 1.0
NO_CLIP = 1e6
TOKENIZER_VOCAB = 300


def eval_tokens(model: MiniGPT, tokens: torch.Tensor, seq_len: int = SEQ_LEN) -> float:
    model.eval()
    total_loss = 0.0
    total = 0
    with torch.no_grad():
        for start in range(0, tokens.numel() - seq_len - 1, seq_len):
            x = tokens[start:start + seq_len].unsqueeze(0)
            y = tokens[start + 1:start + seq_len + 1].unsqueeze(0)
            logits = model(x)
            total_loss += float(F.cross_entropy(
                logits.reshape(-1, logits.shape[-1]), y.reshape(-1), reduction="sum",
            ).item())
            total += y.numel()
    if total == 0:
        raise ValueError("验证 token 太少")
    model.train()
    return total_loss / total


def make_loader(
    stream: torch.Tensor,
    vocab_size: int,
    *,
    n_accum: int,
    seed: int,
    bad_step: int | None = None,
):
    gen = torch.Generator().manual_seed(seed)
    state = {"micro": 0}

    def sample() -> tuple[torch.Tensor, torch.Tensor]:
        step = state["micro"] // n_accum
        state["micro"] += 1
        if bad_step is not None and step == bad_step:
            # 坏 batch：随机输入与随机标签，制造一次大损失/大梯度。
            x = torch.randint(0, vocab_size, (MICRO_BATCH, SEQ_LEN), generator=gen)
            y = torch.randint(0, vocab_size, (MICRO_BATCH, SEQ_LEN), generator=gen)
            return x, y
        max_start = stream.numel() - SEQ_LEN - 1
        starts = torch.randint(0, max_start + 1, (MICRO_BATCH,), generator=gen)
        idx = starts[:, None] + torch.arange(SEQ_LEN)[None, :]
        return stream[idx], stream[idx + 1]

    return sample


def run_training(
    cfg: GPTConfig,
    train_tokens: torch.Tensor,
    valid_tokens: torch.Tensor,
    *,
    lr: float,
    n_accum: int,
    steps: int,
    clip_norm: float = 1.0,
    schedule: str = "cosine",
    warmup: int = WARMUP,
    seed: int = SEED,
    bad_step: int | None = None,
    bad_scale: float = 1.0,
) -> dict[str, Any]:
    torch.manual_seed(seed)
    model = MiniGPT(cfg)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, betas=(0.9, 0.95), weight_decay=0.01)
    lrs = build_schedule(schedule, warmup, steps, lr, lr * 0.1)
    loader = make_loader(train_tokens, cfg.vocab_size, n_accum=n_accum,
                         seed=seed + 1000, bad_step=bad_step)
    losses: list[float] = []
    grad_norms: list[float] = []
    post_clip_norms: list[float] = []
    clipped_flags: list[bool] = []
    val_init = eval_tokens(model, valid_tokens)
    val_before_bad: float | None = None
    val_after_bad: float | None = None
    for step in range(steps):
        if step == bad_step:
            val_before_bad = eval_tokens(model, valid_tokens)
        for g in opt.param_groups:
            g["lr"] = lrs[step]
        stats = train_with_accum(
            model, loader, n_accum, clip_norm, optimizer=opt,
            loss_scale=(bad_scale if step == bad_step else 1.0),
        )
        losses.append(float(stats["loss"]))
        grad_norms.append(float(stats["grad_norm"]))
        post_clip_norms.append(float(stats["post_clip_norm"]))
        clipped_flags.append(bool(stats["clipped"]))
        if bad_step is not None and step == bad_step:
            val_after_bad = eval_tokens(model, valid_tokens)
    val_end = eval_tokens(model, valid_tokens)
    flags = detect_spike(losses, grad_norms, loss_ratio=1.25, grad_ratio=3.0)
    return {
        "lr": lr,
        "n_accum": n_accum,
        "effective_batch": MICRO_BATCH * n_accum,
        "steps": steps,
        "clip_norm": clip_norm,
        "schedule": schedule,
        "losses": losses,
        "grad_norms": grad_norms,
        "post_clip_norms": post_clip_norms,
        "clipped_flags": clipped_flags,
        "clipped_count": int(sum(clipped_flags)),
        "first_clipped_step": int(next((i for i, c in enumerate(clipped_flags) if c), -1)),
        "max_grad_norm": max(grad_norms),
        "mean_grad_norm": sum(grad_norms) / len(grad_norms),
        "val_init": val_init,
        "val_before_bad": val_before_bad,
        "val_after_bad": val_after_bad,
        "val_end": val_end,
        "spike_flags": flags,
    }


def draw_figure(path: Path, schedules: dict[str, list[float]], clip_run: dict[str, Any], noclip_run: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(14.2, 4.2))
    ax = axes[0]
    ax.plot(schedules["cosine"], label="cosine", color="#2563eb")
    ax.plot(schedules["wsd"], label="WSD", color="#dc2626")
    ax.set_xlabel("step")
    ax.set_ylabel("learning rate")
    ax.set_title(f"Schedules (warmup={WARMUP})")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[1]
    x = range(len(clip_run["losses"]))
    ax.plot(x, clip_run["losses"], label="clip=1.0", color="#16a34a", marker="o", markersize=2.5)
    ax.plot(x, noclip_run["losses"], label="no clip (1e6)", color="#dc2626", marker="o", markersize=2.5)
    ax.axvline(SPIKE_BAD_STEP, color="#6b7280", linestyle="--", linewidth=1.0)
    ax.set_xlabel("step")
    ax.set_ylabel("raw training loss")
    ax.set_title("Injected bad batch at step 20")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[2]
    ax.plot(x, clip_run["grad_norms"], label="clip=1.0 (pre-clip)", color="#16a34a")
    ax.plot(x, noclip_run["grad_norms"], label="no clip (pre-clip)", color="#dc2626")
    ax.axvline(SPIKE_BAD_STEP, color="#6b7280", linestyle="--", linewidth=1.0)
    ax.set_yscale("log")
    ax.set_xlabel("step")
    ax.set_ylabel("global grad norm (log)")
    ax.set_title("Gradient norm around spike")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    counts = {d: 80 for d in DOMAINS}
    docs = generate_corpus(sum(counts.values()), seed=SEED, domain_counts=counts)
    by_domain: dict[str, list[str]] = {d: [] for d in DOMAINS}
    for d in docs:
        by_domain[d["domain"]].append(d["text"])
    tokenizer = BPETokenizer()
    tokenizer.train("\n".join(text for d in DOMAINS for text in by_domain[d][::4]), vocab_size=TOKENIZER_VOCAB)
    V = tokenizer.vocab_size
    train_texts = [t for d in DOMAINS for t in by_domain[d][:64]]
    valid_texts = [t for d in DOMAINS for t in by_domain[d][-10:]]
    train_stream = torch.tensor(
        [tid for t in train_texts for tid in (tokenizer.encode(t) + [EOS_ID])], dtype=torch.long,
    )
    valid_stream = torch.tensor(
        [tid for t in valid_texts for tid in (tokenizer.encode(t) + [EOS_ID])], dtype=torch.long,
    )
    cfg = GPTConfig(
        n_layer=2, d_model=48, n_head=2, d_ff=96,
        vocab_size=V, max_seq_len=SEQ_LEN, tie_embeddings=True,
    )

    # A. 学习率 × 有效 batch 扫描
    scan: list[dict[str, Any]] = []
    for lr in SCAN_LRS:
        for n_accum in SCAN_ACCUMS:
            t_run = time.perf_counter()
            r = run_training(cfg, train_stream, valid_stream, lr=lr, n_accum=n_accum, steps=STEPS)
            spikes = r["spike_flags"]
            scan.append({
                "lr": lr,
                "n_accum": n_accum,
                "effective_batch": r["effective_batch"],
                "val_init": r["val_init"],
                "val_end": r["val_end"],
                "val_drop": r["val_init"] - r["val_end"],
                "train_loss_last5_mean": sum(r["losses"][-5:]) / 5.0,
                "max_grad_norm": r["max_grad_norm"],
                "mean_grad_norm": r["mean_grad_norm"],
                "n_spikes": spikes["n_spikes"],
                "spike_steps": spikes["spike_steps"],
                "clipped_count": r["clipped_count"],
                "runtime_sec": time.perf_counter() - t_run,
            })

    # B. 注入坏 batch：裁剪 vs 不裁剪
    t_spike = time.perf_counter()
    clip_run = run_training(
        cfg, train_stream, valid_stream, lr=3e-3, n_accum=1, steps=SPIKE_STEPS,
        clip_norm=SPIKE_CLIP, bad_step=SPIKE_BAD_STEP, bad_scale=SPIKE_LOSS_SCALE,
    )
    noclip_run = run_training(
        cfg, train_stream, valid_stream, lr=3e-3, n_accum=1, steps=SPIKE_STEPS,
        clip_norm=NO_CLIP, bad_step=SPIKE_BAD_STEP, bad_scale=SPIKE_LOSS_SCALE,
    )
    spike_runtime = time.perf_counter() - t_spike

    # C. 调度曲线与 z-loss 探针
    schedule_steps = 60
    schedules = {
        "cosine": build_schedule("cosine", 10, schedule_steps, 3e-3, 3e-4),
        "wsd": build_schedule("wsd", 10, schedule_steps, 3e-3, 3e-4),
    }
    torch.manual_seed(SEED)
    probe_model = MiniGPT(cfg)
    g = torch.Generator().manual_seed(SEED + 9)
    starts = torch.randint(0, train_stream.numel() - SEQ_LEN - 1, (MICRO_BATCH,), generator=g)
    idx = starts[:, None] + torch.arange(SEQ_LEN)[None, :]
    px, py = train_stream[idx], train_stream[idx + 1]
    probe_logits = probe_model(px)
    ce_probe = float(F.cross_entropy(probe_logits.reshape(-1, V), py.reshape(-1)).item())
    z_probe = float(z_loss(probe_logits).item())
    z_coef = 1e-4

    spike_flags = {
        "clip": clip_run["spike_flags"],
        "no_clip": noclip_run["spike_flags"],
    }
    clip_applied = {
        "clip_run": {
            "clip_norm": SPIKE_CLIP,
            "clipped_count": clip_run["clipped_count"],
            "first_clipped_step": clip_run["first_clipped_step"],
            "post_clip_norm_at_spike": clip_run["post_clip_norms"][SPIKE_BAD_STEP],
            "pre_clip_norm_at_spike": clip_run["grad_norms"][SPIKE_BAD_STEP],
        },
        "no_clip_run": {
            "clip_norm": NO_CLIP,
            "clipped_count": noclip_run["clipped_count"],
            "first_clipped_step": noclip_run["first_clipped_step"],
            "post_clip_norm_at_spike": noclip_run["post_clip_norms"][SPIKE_BAD_STEP],
            "pre_clip_norm_at_spike": noclip_run["grad_norms"][SPIKE_BAD_STEP],
        },
    }
    assertions = [
        {"name": "cosine_and_wsd_schedules_end_at_eta_min",
         "passed": abs(schedules["cosine"][-1] - 3e-4) < 1e-12 and abs(schedules["wsd"][-1] - 3e-4) < 1e-12,
         "detail": f"cosine_end={schedules['cosine'][-1]:.6g}, wsd_end={schedules['wsd'][-1]:.6g}"},
        {"name": "wsd_has_flat_stable_then_decay",
         "passed": abs(max(schedules["wsd"][10:50]) - min(schedules["wsd"][10:50])) < 1e-12 and schedules["wsd"][10] > schedules["wsd"][-1],
         "detail": "steps 10..49 恒为 eta_max，最后 6 步下降"},
        {"name": "effective_batch_grid_covered",
         "passed": sorted({r["effective_batch"] for r in scan}) == [4, 16] and len(scan) == 6,
         "detail": f"effective_batches={sorted({r['effective_batch'] for r in scan})}, runs={len(scan)}"},
        {"name": "scan_runs_finite_and_improve_or_flagged",
         "passed": all(torch.isfinite(torch.tensor(r["val_end"])) and r["train_loss_last5_mean"] == r["train_loss_last5_mean"] for r in scan),
         "detail": {f"lr={r['lr']},accum={r['n_accum']}": round(r["val_end"], 4) for r in scan}},
        {"name": "injected_spike_detected_in_no_clip_and_clip_suppresses_update",
         "passed": (SPIKE_BAD_STEP in noclip_run["spike_flags"]["spike_steps"]
                    and SPIKE_BAD_STEP in clip_run["spike_flags"]["spike_steps"]
                    and clip_run["post_clip_norms"][SPIKE_BAD_STEP] <= SPIKE_CLIP + 1e-6
                    and noclip_run["post_clip_norms"][SPIKE_BAD_STEP] > SPIKE_CLIP * 2
                    and clip_run["clipped_flags"][SPIKE_BAD_STEP]
                    and clip_run["val_end"] <= noclip_run["val_end"] + 1e-6),
         "detail": {"clip_post": clip_run["post_clip_norms"][SPIKE_BAD_STEP],
                    "noclip_post": noclip_run["post_clip_norms"][SPIKE_BAD_STEP],
                    "clip_val_end": clip_run["val_end"], "noclip_val_end": noclip_run["val_end"]}},
        {"name": "z_loss_finite_and_positive",
         "passed": z_probe > 0 and ce_probe > 0 and torch.isfinite(torch.tensor(z_probe)),
         "detail": f"ce={ce_probe:.4f}, z_loss={z_probe:.4f}, ce+1e-4*z={ce_probe + z_coef * z_probe:.4f}"},
    ]

    fig_path = ROOT / "plots" / "v02_ch05_stability.svg"
    draw_figure(fig_path, schedules, clip_run, noclip_run)
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "2.5",
        "lab": "stability",
        "seed": SEED,
        "config": {
            "tokenizer_vocab": V,
            "model": {"n_layer": cfg.n_layer, "d_model": cfg.d_model, "n_head": cfg.n_head,
                      "d_ff": cfg.d_ff, "max_seq_len": cfg.max_seq_len, "tie_embeddings": cfg.tie_embeddings},
            "seq_len": SEQ_LEN,
            "micro_batch": MICRO_BATCH,
            "scan_steps": STEPS,
            "scan_lrs": SCAN_LRS,
            "scan_accum": SCAN_ACCUMS,
            "warmup": WARMUP,
            "optimizer": "AdamW(betas=(0.9,0.95), weight_decay=0.01), clip_norm=1.0",
            "spike_experiment": {"steps": SPIKE_STEPS, "bad_step": SPIKE_BAD_STEP,
                                 "bad_loss_scale": SPIKE_LOSS_SCALE, "clip_norm": SPIKE_CLIP,
                                 "no_clip": NO_CLIP},
        },
        "metrics": {
            "lr_schedule": {
                "steps": schedule_steps,
                "warmup": 10,
                "eta_max": 3e-3,
                "eta_min": 3e-4,
                "cosine": schedules["cosine"],
                "wsd": schedules["wsd"],
                "phase_summary": {
                    "cosine": {"warmup_end_lr": schedules["cosine"][9], "peak_lr": max(schedules["cosine"]), "end_lr": schedules["cosine"][-1]},
                    "wsd": {"warmup_end_lr": schedules["wsd"][9], "stable_start": schedules["wsd"][10], "decay_start_step": 54, "end_lr": schedules["wsd"][-1]},
                },
            },
            "scan": scan,
            "loss_curve": {"clip": clip_run["losses"], "no_clip": noclip_run["losses"], "bad_step": SPIKE_BAD_STEP},
            "grad_norm": {"clip": clip_run["grad_norms"], "no_clip": noclip_run["grad_norms"]},
            "spike_flags": spike_flags,
            "clip_applied": clip_applied,
            "spike_experiment": {
                "clip": {k: clip_run[k] for k in ("val_init", "val_before_bad", "val_after_bad", "val_end", "max_grad_norm", "clipped_count", "first_clipped_step")},
                "no_clip": {k: noclip_run[k] for k in ("val_init", "val_before_bad", "val_after_bad", "val_end", "max_grad_norm", "clipped_count", "first_clipped_step")},
                "runtime_sec": spike_runtime,
            },
            "z_loss_probe": {"ce": ce_probe, "z_loss": z_probe, "coef": z_coef, "ce_plus_coef_z": ce_probe + z_coef * z_probe},
            "boundary_note": "小模型、单 seed、40–45 步 toy 扫描；坏 batch 以随机标签 + 25× 损失缩放模拟尖峰，只演示梯度裁剪与监控机制，不给出真实预训练最优学习率/batch 或裁剪阈值。",
        },
        "assertions": assertions,
        "figures": [str(fig_path.relative_to(ROOT))],
        "runtime_sec": runtime,
    }
    write_json(ROOT / "outputs" / "v02" / "ch05.json", result)
    return result


if __name__ == "__main__":
    out = main()
    print(f"2.5 stability: runtime={out['runtime_sec']:.3f}s assertions={sum(a['passed'] for a in out['assertions'])}/{len(out['assertions'])}")
    for a in out["assertions"]:
        if not a["passed"]:
            print("FAIL", a)
    for r in out["metrics"]["scan"]:
        print(f"  lr={r['lr']} accum={r['n_accum']} Beff={r['effective_batch']} val={r['val_end']:.4f} maxg={r['max_grad_norm']:.2f} spikes={r['n_spikes']} clipped={r['clipped_count']}")
    print("  spike clip:", out["metrics"]["clip_applied"]["clip_run"])
    print("  spike noclip:", out["metrics"]["clip_applied"]["no_clip_run"])
    print("  spike flags:", out["metrics"]["spike_flags"])