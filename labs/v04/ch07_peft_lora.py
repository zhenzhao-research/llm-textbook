"""4.7 CPU Lab：LoRA 注入、合并等价与秩/参数量扫描。

运行：python -m labs.v04.ch07_peft_lora
输出：outputs/v04/ch07.json，plots/v04_ch07_lora_scan.svg
"""

from __future__ import annotations

import copy
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
import torch.nn.functional as F

from llmbook.posttrain.lora import (
    count_parameters,
    inject_lora,
    merge_lora,
    verify_merge_equivalence,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def make_data(n: int, seed: int = SEED):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 16, generator=g)
    # 基座任务：前 8 维 vs 后 8 维；目标任务：前 8 维的 2 个分组
    y_base = (x[:, :8].sum(-1) > 0).long() * 2 + (x[:, 8:].sum(-1) > 0).long()
    y_target = (x[:, :4].sum(-1) > 0).long() * 2 + (x[:, 4:8].sum(-1) > 0).long()
    return x, y_base, y_target


def build_model():
    torch.manual_seed(SEED)
    return nn.Sequential(nn.Linear(16, 32), nn.ReLU(), nn.Linear(32, 4))


def train(model, x, y, steps: int, lr: float, seed: int = SEED):
    torch.manual_seed(seed)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.Adam(params, lr=lr)
    for _ in range(steps):
        opt.zero_grad()
        loss = F.cross_entropy(model(x), y)
        loss.backward()
        opt.step()
    with torch.no_grad():
        logits = model(x)
        return {
            "loss": float(F.cross_entropy(logits, y)),
            "accuracy": float((logits.argmax(-1) == y).float().mean()),
        }


def main() -> dict:
    t0 = time.perf_counter()
    torch.set_num_threads(1)  # 固定单线程：固定单线程，避免 LoRA 合并误差 ULP 抖动
    x_tr, y_base_tr, y_tgt_tr = make_data(256, SEED)
    x_va, y_base_va, y_tgt_va = make_data(64, SEED + 1)
    base = build_model()
    base0 = train(base, x_tr, y_base_tr, steps=220, lr=0.02)
    base_valid = train(base, x_va, y_base_va, steps=0, lr=0.0)
    # 保存一份基座权重给每个 r 重新注入
    base_state = copy.deepcopy(base.state_dict())

    scan = []
    for r in (1, 2, 4):
        torch.manual_seed(SEED)
        model = build_model()
        model.load_state_dict(base_state)
        inject_lora(model, r=r, alpha=2.0 * r)
        params = count_parameters(model)
        before_tr = train(model, x_tr, y_tgt_tr, steps=0, lr=0.0)
        after_tr = train(model, x_tr, y_tgt_tr, steps=160, lr=0.05, seed=SEED + r)
        after_va = train(model, x_va, y_tgt_va, steps=0, lr=0.0)
        diff = verify_merge_equivalence(model, x_va[:8], tol=1e-4)
        merged = merge_lora(model)
        merged_ok = bool(torch.allclose(model(x_va), merged(x_va), atol=1e-5))
        scan.append({
            "r": r, "alpha": 2.0 * r, "scaling": 2.0,
            "params": params, "before_loss": before_tr["loss"], "before_acc": before_tr["accuracy"],
            "after_loss": after_tr["loss"], "after_acc": after_tr["accuracy"],
            "valid_acc": after_va["accuracy"], "merge_max_diff": diff,
            "merged_model_equivalent": merged_ok,
        })
        if r == 2:
            headline = model

    fig, ax1 = plt.subplots(figsize=(7.2, 3.8))
    rs = [s["r"] for s in scan]
    ax1.plot(rs, [s["after_loss"] for s in scan], marker="o", label="train loss after LoRA")
    ax1.plot(rs, [s["before_loss"] for s in scan], marker="s", linestyle="--", label="before LoRA")
    ax1.set_xlabel("LoRA rank r (alpha=2r)")
    ax1.set_ylabel("cross-entropy")
    ax1.grid(alpha=0.25)
    ax2 = ax1.twinx()
    ax2.bar([r + 0.12 for r in rs], [s["params"]["trainable"] for s in scan], width=0.2,
            alpha=0.35, color="tab:orange", label="trainable params")
    ax2.set_ylabel("trainable params")
    lines = ax1.get_lines() + [ax2.patches[0]]
    ax1.legend(lines, [l.get_label() for l in lines], fontsize=8)
    ax1.set_title("LoRA rank scan: loss vs trainable parameters")
    fig.tight_layout()
    fig_path = ROOT / "plots/v04_ch07_lora_scan.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "merge_equivalence", "expected": "max diff < 1e-4 and allclose",
         "actual": f"{max(s['merge_max_diff'] for s in scan):.2e}",
         "passed": bool(all(s["merged_model_equivalent"] and s["merge_max_diff"] < 1e-4 for s in scan))},
        {"name": "trainable_fraction_small", "expected": "< 0.20",
         "actual": f"{scan[0]['params']['trainable_fraction']:.3f}",
         "passed": bool(scan[0]["params"]["trainable_fraction"] < 0.20)},
        {"name": "lora_improves_target_loss", "expected": "after < before for all r",
         "actual": "; ".join(f"r{s['r']}:{s['after_loss']:.2f}<{s['before_loss']:.2f}" for s in scan),
         "passed": bool(all(s["after_loss"] < s["before_loss"] for s in scan))},
        {"name": "params_increase_with_rank", "expected": "r4 > r2 > r1",
         "actual": f"{scan[2]['params']['trainable']} > {scan[1]['params']['trainable']} > {scan[0]['params']['trainable']}",
         "passed": bool(scan[2]["params"]["trainable"] > scan[1]["params"]["trainable"] > scan[0]["params"]["trainable"])},
    ]
    data = {
        "chapter": "4.7", "lab": "lab_lora_impl", "seed": SEED,
        "config": {"n_train": 256, "n_valid": 64, "base_steps": 220, "lora_steps": 160,
                   "r_values": [1, 2, 4], "alpha_over_r": 2.0},
        "metrics": {"base_task": base0, "base_valid": base_valid, "lora_scan": scan},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v04_ch07_lora_scan.svg"],
    }
    write_json(ROOT / "outputs/v04/ch07.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions),
          "runtime", data["runtime_sec"])
    for s in scan:
        print(s["r"], s["params"], round(s["before_loss"], 3), round(s["after_loss"], 3),
              round(s["valid_acc"], 3), f"merge {s['merge_max_diff']:.2e}")
    return data


if __name__ == "__main__":
    main()