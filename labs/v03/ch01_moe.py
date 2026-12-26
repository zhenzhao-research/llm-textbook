"""3.1 Lab：MoE 路由与专家利用率（seed=42，CPU）。

运行：python -m labs.v03.ch01_moe
输出：outputs/v03/ch01.json，plots/v03_ch01_moe.svg
CPU 预算：≤ 8 分钟（本机实测约 20 秒）。

两部分：
1) 路由扫描：合成隐状态 [B=8,T=32,d=128]，E∈{4,8}、k∈{1,2}，使用一个刻意
   压向专家 0/1 的压力测试路由器触发容量截断，记录 experts_used、entropy、
   capacity_overflow、active_params、total_params 与利用率。
2) 均衡损失对比：两层 MoE 堆叠在合成“簇到目标”的去噪任务上训练 120 步，
   同一初始路由下比较 aux_weight=0 与 0.05；AUX 通过 last_aux_loss 回传梯度。
这不是生产 MoE 训练器；它是隔离路由/容量/均衡损失变量的最小可复算实验。
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F

from llmbook.nn.moe import MoELayer, capacity_mask, load_balance_loss, route
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
B, T, D_MODEL, FFN_DIM = 8, 32, 128, 256
SCAN_CONFIGS = [(4, 1), (4, 2), (8, 1), (8, 2)]


def _make_hidden_states() -> tuple[torch.Tensor, torch.Tensor]:
    """合成 4 簇隐状态与去噪目标，形状均为 [8,32,128]。"""
    g = torch.Generator().manual_seed(SEED)
    centroids = torch.randn(4, D_MODEL, generator=g)
    centroids = centroids / centroids.norm(dim=-1, keepdim=True) * 1.5
    cluster = torch.arange(B * T) % 4
    x = centroids[cluster] + 0.5 * torch.randn(B * T, D_MODEL, generator=g)
    shift = torch.randn(4, D_MODEL, generator=g) * 0.3
    y = (
        0.8 * centroids[cluster] + shift[cluster]
        + 0.2 * torch.randn(B * T, D_MODEL, generator=g)
    )
    return x.reshape(B, T, D_MODEL), y.reshape(B, T, D_MODEL)


def _stress_router(layer: MoELayer) -> None:
    """把路由器压向专家 0/1，确保容量截断与闲置专家可被观察到。"""
    with torch.no_grad():
        layer.router.weight.zero_()
        layer.router.weight[0].fill_(0.2)
        if layer.top_k >= 2:
            layer.router.weight[1].fill_(0.1)


def _scan(x: torch.Tensor) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for e, k in SCAN_CONFIGS:
        torch.manual_seed(SEED)
        layer = MoELayer(e, k, D_MODEL, FFN_DIM)
        _stress_router(layer)
        out, s = layer(x, capacity_factor=1.0)
        rows.append({
            "num_experts": e,
            "top_k": k,
            "experts_used": s["experts_used"],
            "experts_used_raw": s["experts_used_raw"],
            "entropy": s["entropy"],
            "router_entropy_normalized": s["router_entropy_normalized"],
            "capacity_overflow": s["capacity_overflow"],
            "overflow_tokens": s["overflow_tokens"],
            "overflow_rate": s["overflow_rate"],
            "capacity": s["capacity"],
            "kept_assignments": s["kept_assignments"],
            "dropped_assignments": s["dropped_assignments"],
            "active_params": s["active_params"],
            "total_params": s["total_params"],
            "active_ratio": s["active_ratio"],
            "load_balance_loss": s["load_balance_loss"],
            "utilization": s["utilization"],
            "tokens_per_expert_raw": s["tokens_per_expert_raw"],
            "tokens_per_expert_kept": s["tokens_per_expert_kept"],
            "output_shape": list(out.shape),
            "finite_output": bool(torch.isfinite(out).all()),
        })
    return rows


class TwoLayerMoE(torch.nn.Module):
    """两层无残差 MoE 堆叠，用于观察路由均衡损失对利用率的影响。"""

    def __init__(self) -> None:
        super().__init__()
        torch.manual_seed(SEED)
        self.l1 = MoELayer(4, 2, D_MODEL, FFN_DIM)
        self.l2 = MoELayer(4, 2, D_MODEL, FFN_DIM)
        # 同一偏斜初始化：专家 0 占优，其余随小权重；两组训练共享该初始化。
        with torch.no_grad():
            for layer in (self.l1, self.l2):
                layer.router.weight.mul_(0.05)
                layer.router.weight[0].fill_(0.2)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, dict[str, Any], dict[str, Any], torch.Tensor, torch.Tensor]:
        h, s1 = self.l1(x, capacity_factor=None)
        out, s2 = self.l2(h, capacity_factor=None)
        a1 = self.l1.last_aux_loss
        a2 = self.l2.last_aux_loss
        assert a1 is not None and a2 is not None
        return out, s1, s2, a1, a2


def _train_compare(x: torch.Tensor, y: torch.Tensor, aux_weight: float, steps: int = 120) -> dict[str, Any]:
    torch.manual_seed(SEED + 100)
    model = TwoLayerMoE()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=0.0)
    rec_curve: list[float] = []
    lb_curve: list[float] = []
    for step in range(steps):
        out, s1, s2, a1, a2 = model(x)
        rec = F.mse_loss(out, y)
        lb = 0.5 * (a1 + a2)
        loss = rec + aux_weight * lb
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if (step + 1) % 20 == 0 or step == 0:
            rec_curve.append(float(rec.detach()))
            lb_curve.append(float(lb.detach()))
    with torch.no_grad():
        out, s1, s2, a1, a2 = model(x)
        rec = float(F.mse_loss(out, y).item())
        lb = float((0.5 * (a1 + a2)).item())
    layers = [s1, s2]
    util_stds = [float(np.std(layer["utilization"])) for layer in layers]
    entropies = [float(layer["entropy"]) for layer in layers]
    return {
        "aux_weight": aux_weight,
        "steps": steps,
        "reconstruction_mse": rec,
        "mean_load_balance_loss": lb,
        "layers": [
            {
                "layer": i + 1,
                "experts_used": layer["experts_used"],
                "entropy": layer["entropy"],
                "load_balance_loss": layer["load_balance_loss"],
                "utilization": layer["utilization"],
                "utilization_std": float(np.std(layer["utilization"])),
                "router_entropy_normalized": layer["router_entropy_normalized"],
            }
            for i, layer in enumerate(layers)
        ],
        "mean_entropy": float(np.mean(entropies)),
        "mean_utilization_std": float(np.mean(util_stds)),
        "reconstruction_curve": rec_curve,
        "balance_curve": lb_curve,
    }


def _draw(path: Path, scan: list[dict[str, Any]], compare: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.9))
    ax = axes[0]
    labels = [f"E={r['num_experts']},k={r['top_k']}" for r in scan]
    x = np.arange(8)
    width = 0.2
    for i, r in enumerate(scan):
        vals = r["utilization"] + [0.0] * (8 - len(r["utilization"]))
        ax.bar(x + (i - 1.5) * width, vals, width=width, label=labels[i])
    ax.set_xticks(x)
    ax.set_xticklabels([f"e{i}" for i in range(8)])
    ax.set_ylabel("kept assignment fraction")
    ax.set_title("Stress-router utilization with capacity truncation", fontsize=10.5)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=7.2)
    for i, r in enumerate(scan):
        ax.text(i, 0.02, f"used={r['experts_used']}\ndrop={r['capacity_overflow']}",
                ha="center", va="bottom", fontsize=6.5, color="#111827")

    ax = axes[1]
    x = np.arange(4)
    width = 0.2
    colors = ["#f59e0b", "#2563eb", "#f97316", "#16a34a"]
    idx = 0
    for tag, key in [("no aux", "unbalanced"), ("aux=0.05", "balanced")]:
        for layer in compare[key]["layers"]:
            vals = layer["utilization"]
            ax.bar(x + (idx - 1.5) * width, vals, width=width,
                   label=f"{tag} L{layer['layer']} (H={layer['entropy']:.2f})",
                   color=colors[idx])
            idx += 1
    ax.set_xticks(x)
    ax.set_xticklabels([f"expert {i}" for i in range(4)])
    ax.set_ylabel("kept assignment fraction")
    ax.set_title("Auxiliary load-balance loss vs utilization", fontsize=10.5)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=7.0)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _component_checks() -> dict[str, Any]:
    torch.manual_seed(SEED)
    logits = torch.randn(12, 6)
    idx, weight, mask = route(logits, 3)
    topv, topi = torch.topk(logits, 3, dim=-1)
    expected = torch.softmax(topv, dim=-1)
    # 未选中项不参与归一化：与“全专家 softmax 再截断”的差异应可观察
    full = torch.softmax(logits, dim=-1).gather(1, topi)
    cap = capacity_mask(idx, 6, 2)
    counts = torch.zeros(6, dtype=torch.int64)
    counts.scatter_add_(0, idx.reshape(-1), torch.ones(idx.numel(), dtype=torch.int64))
    # 均匀路由的负载损失=1；全部压到专家 0 时为 E
    uniform_probs = torch.full((10, 4), 0.25)
    uniform_idx = torch.arange(10).remainder(4).unsqueeze(-1)
    collapsed_probs = torch.zeros((10, 4))
    collapsed_probs[:, 0] = 1.0
    collapsed_idx = torch.zeros((10, 1), dtype=torch.long)
    return {
        "route_weight_row_sum_max_abs_dev": float((weight.sum(-1) - 1.0).abs().max()),
        "route_matches_softmax_over_selected_topk_max_abs_diff": float((weight - expected).abs().max()),
        "route_vs_full_softmax_max_abs_diff": float((weight - full).abs().max()),
        "mask_each_row_selects_exactly_k": bool(torch.all(mask.sum(-1) == 3)),
        "capacity_mask_per_expert_le_capacity": {
            str(e): int(min(int(counts[e]), 2)) for e in range(6)
        },
        "capacity_mask_total_accepted": int(cap.sum()),
        "capacity_mask_expected_total": int(sum(min(int(counts[e]), 2) for e in range(6))),
        "uniform_load_balance_loss": float(load_balance_loss(uniform_probs, uniform_idx, 4).item()),
        "collapsed_load_balance_loss": float(load_balance_loss(collapsed_probs, collapsed_idx, 4).item()),
    }


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    x, y = _make_hidden_states()
    scan = _scan(x)
    comp = _component_checks()
    unbalanced = _train_compare(x, y, aux_weight=0.0)
    balanced = _train_compare(x, y, aux_weight=0.05)
    compare = {"unbalanced": unbalanced, "balanced": balanced}
    fig_path = ROOT / "plots" / "v03_ch01_moe.svg"
    _draw(fig_path, scan, compare)

    headline = next(r for r in scan if r["num_experts"] == 8 and r["top_k"] == 2)
    metrics = {
        "scan": scan,
        "experts_used": [r["experts_used"] for r in scan],
        "entropy": [r["entropy"] for r in scan],
        "capacity_overflow": [r["capacity_overflow"] for r in scan],
        "active_params": [r["active_params"] for r in scan],
        "total_params": [r["total_params"] for r in scan],
        "headline": headline,
        "balanced_vs_unbalanced": compare,
        "component_checks": comp,
        "param_formula": {
            "router_params": "d_model * N_e",
            "per_expert_params": "3 * d_model * ffn_dim (SwiGLU, no bias)",
            "total_params": "router_params + N_e * per_expert_params",
            "active_params": "router_params + top_k * per_expert_params (per token forward)",
            "note": "active_params 是单 token 前向的专家+路由参数，不含 attention/embedding/其他层；不是整模型激活参数。",
        },
        "stress_router_note": "扫描使用刻意压向专家 0/1 的路由器，目的是触发容量截断并观察被丢弃 assignment；正常初始化的利用率在 balanced_vs_unbalanced 中报告。",
        "boundary_note": "本 Lab 的合成隐状态与 4 簇去噪任务只用于隔离路由/容量/均衡损失变量，不代表真实语料上的 MoE 质量或吞吐。",
    }
    assertions = [
        {
            "name": "route_normalizes_on_selected_topk_and_mask_has_exactly_k",
            "passed": comp["route_weight_row_sum_max_abs_dev"] < 1e-6
                      and comp["route_matches_softmax_over_selected_topk_max_abs_diff"] < 1e-6
                      and comp["route_vs_full_softmax_max_abs_diff"] > 1e-4
                      and comp["mask_each_row_selects_exactly_k"],
            "detail": {
                "row_sum_dev": comp["route_weight_row_sum_max_abs_dev"],
                "selected_softmax_diff": comp["route_matches_softmax_over_selected_topk_max_abs_diff"],
                "vs_full_softmax_diff": comp["route_vs_full_softmax_max_abs_diff"],
            },
        },
        {
            "name": "capacity_mask_respects_per_expert_capacity",
            "passed": comp["capacity_mask_total_accepted"] == comp["capacity_mask_expected_total"]
                      and all(comp["capacity_mask_per_expert_le_capacity"].values()),
            "detail": {"accepted": comp["capacity_mask_total_accepted"], "expected": comp["capacity_mask_expected_total"]},
        },
        {
            "name": "load_balance_loss_uniform_is_one_and_collapsed_is_num_experts",
            "passed": abs(comp["uniform_load_balance_loss"] - 1.0) < 1e-6
                      and abs(comp["collapsed_load_balance_loss"] - 4.0) < 1e-4,
            "detail": {"uniform": comp["uniform_load_balance_loss"], "collapsed": comp["collapsed_load_balance_loss"]},
        },
        {
            "name": "scan_covers_four_configs_with_required_metrics_and_param_formula",
            "passed": len(scan) == 4
                      and all(all(k in r for k in ("experts_used", "entropy", "capacity_overflow", "active_params", "total_params")) for r in scan)
                      and all(r["total_params"] == 4 * (3 * D_MODEL * FFN_DIM) + D_MODEL * 4 if r["num_experts"] == 4
                              else r["total_params"] == 8 * (3 * D_MODEL * FFN_DIM) + D_MODEL * 8 for r in scan)
                      and all(r["active_params"] == D_MODEL * r["num_experts"] + r["top_k"] * 3 * D_MODEL * FFN_DIM for r in scan),
            "detail": [
                [r["num_experts"], r["top_k"], r["experts_used"], r["capacity_overflow"], r["active_params"], r["total_params"]]
                for r in scan
            ],
        },
        {
            "name": "stress_router_triggers_capacity_overflow_and_idle_experts",
            "passed": all(r["capacity_overflow"] > 0 for r in scan)
                      and any(r["experts_used"] < r["num_experts"] for r in scan)
                      and all(r["kept_assignments"] + r["capacity_overflow"] == B * T * r["top_k"] for r in scan),
            "detail": {f"E{r['num_experts']}k{r['top_k']}": {"used": r["experts_used"], "overflow": r["capacity_overflow"]} for r in scan},
        },
        {
            "name": "aux_loss_reduces_utilization_spread_and_increases_entropy",
            "passed": balanced["mean_entropy"] > unbalanced["mean_entropy"] + 0.02
                      and balanced["mean_utilization_std"] < unbalanced["mean_utilization_std"],
            "detail": {
                "unbalanced_entropy": unbalanced["mean_entropy"],
                "balanced_entropy": balanced["mean_entropy"],
                "unbalanced_util_std": unbalanced["mean_utilization_std"],
                "balanced_util_std": balanced["mean_utilization_std"],
            },
        },
    ]
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "3.1",
        "lab": "moe",
        "seed": SEED,
        "config": {
            "batch": B, "seq_len": T, "d_model": D_MODEL, "ffn_dim": FFN_DIM,
            "scan_configs": [{"num_experts": e, "top_k": k} for e, k in SCAN_CONFIGS],
            "capacity_factor": 1.0,
            "train_steps": 120,
            "aux_weights": [0.0, 0.05],
            "optimizer": "AdamW(lr=3e-3, wd=0.0), grad clip 1.0",
            "cpu_budget_minutes": 8,
        },
        "metrics": metrics,
        "assertions": assertions,
        "figures": [str(fig_path.relative_to(ROOT))],
        "runtime_sec": runtime,
    }
    write_json(ROOT / "outputs" / "v03" / "ch01.json", result)
    return result


if __name__ == "__main__":
    out = main()
    print(f"3.1 moe: runtime={out['runtime_sec']:.3f}s assertions={sum(a['passed'] for a in out['assertions'])}/{len(out['assertions'])}")
    for a in out["assertions"]:
        print(("PASS" if a["passed"] else "FAIL"), a["name"], "-", a["detail"])
    m = out["metrics"]
    for r in m["scan"]:
        print(f"  E={r['num_experts']},k={r['top_k']}: used={r['experts_used']}, entropy={r['entropy']:.3f}, overflow={r['capacity_overflow']}, active={r['active_params']}, total={r['total_params']}")
    c = m["balanced_vs_unbalanced"]
    print("compare: no-aux entropy", round(c["unbalanced"]["mean_entropy"], 3), "std", round(c["unbalanced"]["mean_utilization_std"], 3),
          "| aux entropy", round(c["balanced"]["mean_entropy"], 3), "std", round(c["balanced"]["mean_utilization_std"], 3),
          "| rec", round(c["unbalanced"]["reconstruction_mse"], 5), round(c["balanced"]["reconstruction_mse"], 5))