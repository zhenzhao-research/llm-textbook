"""0.4 CPU Lab：稳定 softmax/交叉熵 + FLOPs/显存/算术强度核算。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.special import logsumexp

from llmbook.foundations.numerics import stable_cross_entropy, stable_softmax
from llmbook.perf.cost import arithmetic_intensity, bottleneck_type, flops_mlp, memory_bytes
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def main() -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)
    logits = rng.normal(0, 1.0, size=(32, 20))
    logits[0, :] = 1e3 * np.array([1.0, 0.5, -1.0] + [0.0] * 17)
    logits[1, :] = -1e3
    logits[2, 3] = 1e3
    targets = rng.integers(0, 20, size=32); targets[0] = 0; targets[1] = 2; targets[2] = 3

    with np.errstate(over="ignore", invalid="ignore"):
        naive = np.exp(logits)
        naive_probs = naive / naive.sum(axis=1, keepdims=True)
    naive_overflow = bool(np.isnan(naive_probs).any() or np.isinf(naive_probs).any())

    probs = stable_softmax(logits, axis=-1)
    z = logits - logits.max(axis=1, keepdims=True)
    ref_probs = np.exp(z - logsumexp(z, axis=1, keepdims=True))
    max_abs_diff = float(np.max(np.abs(probs - ref_probs)))
    loss, grad = stable_cross_entropy(logits, targets)

    # 资源核算：两层 MLP 512->1024->512->20，tokens=128
    mlp = flops_mlp(512, [1024, 512], 20, 128)
    mlp_2x = flops_mlp(512, [1024, 512], 20, 256)
    params = int(mlp["params"])
    act_elems = 128 * (512 + 1024 + 512)
    mem = memory_bytes(params, 4.0, act_elems, 4.0)
    # 推理时读参数一次 + 读输入/写输出（隐层激活留在片上，不计入外存流量）
    bytes_moved = mem["param_bytes"] + 2 * 4.0 * 128 * 512
    intensity = arithmetic_intensity(mlp["flops"], bytes_moved)
    bottleneck = bottleneck_type(intensity)
    token_sweep = []
    for tok in (16, 64, 128, 512, 2048, 8192):
        f = flops_mlp(512, [1024, 512], 20, tok)
        p = int(f["params"])
        bm = 4.0 * p + 2 * 4.0 * tok * 512
        inten = arithmetic_intensity(f["flops"], bm)
        token_sweep.append({"tokens": tok, "flops": f["flops"], "bytes_moved": bm,
                            "intensity": inten, "bottleneck": bottleneck_type(inten)})

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar(np.arange(20), probs[0], color="#5b8ff9")
    axes[0].set_yscale("log"); axes[0].set_xlabel("token id"); axes[0].set_ylabel("softmax prob (log)")
    axes[0].set_title(f"row with +1e3 logit: stable softmax (max_abs_diff={max_abs_diff:.1e})")
    axes[1].semilogx([r["tokens"] for r in token_sweep], [r["intensity"] for r in token_sweep], "o-")
    axes[1].axhline(200, color="red", ls="--", label="ridge=200 FLOPs/byte (illustrative)")
    axes[1].set_xlabel("tokens (batch*seq)"); axes[1].set_ylabel("arithmetic intensity FLOPs/byte")
    axes[1].set_title("MLP 512->1024->512->20: memory vs compute bound"); axes[1].legend(fontsize=8); axes[1].grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v00_ch04_numerics.svg"); plt.close(fig)

    expected_params = (512 * 1024 + 1024) + (1024 * 512 + 512) + (512 * 20 + 20)
    expected_flops = 2 * 128 * (512 * 1024 + 1024 * 512 + 512 * 20)
    assertions = [
        {"name": "naive_overflows_stable_finite", "expected": "naive softmax NaN/Inf, stable finite & sums to 1",
         "actual": f"naive_overflow={naive_overflow}, finite={bool(np.isfinite(probs).all())}, rowsum_err={float(np.max(np.abs(probs.sum(1)-1))):.1e}",
         "passed": bool(naive_overflow and np.isfinite(probs).all() and np.max(np.abs(probs.sum(1) - 1)) < 1e-12)},
        {"name": "matches_scipy_reference", "expected": "max_abs_diff < 1e-10 vs logsumexp reference",
         "actual": f"max_abs_diff={max_abs_diff:.2e}, loss={loss:.6f}, grad_shape={grad.shape}",
         "passed": bool(max_abs_diff < 1e-10 and grad.shape == logits.shape)},
        {"name": "mlp_flops_params_hand_check", "expected": f"params={expected_params}, flops={expected_flops}, 2x tokens -> 2x flops",
         "actual": f"params={params}, flops={int(mlp['flops'])}, flops_2x={int(mlp_2x['flops'])}",
         "passed": bool(params == expected_params and int(mlp["flops"]) == expected_flops and mlp_2x["flops"] == 2 * mlp["flops"])},
        {"name": "memory_and_intensity_accounting", "expected": "training bytes=4*params+act; intensity=flops/bytes; threshold label consistent",
         "actual": f"param={mem['param_bytes']:.0f}, act={mem['activation_bytes']:.0f}, train={mem['total_training_bytes']:.0f}, intensity={intensity:.1f}, {bottleneck}",
         "passed": bool(mem["total_training_bytes"] == 4 * mem["param_bytes"] + mem["activation_bytes"]
                        and abs(intensity - mlp["flops"] / bytes_moved) < 1e-9
                        and bottleneck == ("compute-bound" if intensity >= 200 else "memory-bound")
                        and token_sweep[0]["bottleneck"] == "memory-bound" and token_sweep[-1]["bottleneck"] == "compute-bound")},
    ]
    data = {
        "chapter": "0.4", "lab": "stable_softmax_cost_accounting", "seed": SEED,
        "config": {"logits_shape": [32, 20], "mlp": {"d_in": 512, "d_hidden": [1024, 512], "d_out": 20, "tokens": 128},
                   "bytes_per_param": 4.0, "ridge_flops_per_byte_assumed": 200.0},
        "metrics": {"naive_overflow": naive_overflow, "max_abs_diff": max_abs_diff, "loss": loss,
                    "flops": mlp["flops"], "param_count": params, "flops_per_layer": mlp["per_layer"],
                    "param_bytes": mem["param_bytes"], "activation_bytes": mem["activation_bytes"],
                    "optimizer_state_bytes": mem["optimizer_state_bytes"],
                    "total_inference_bytes": mem["total_inference_bytes"],
                    "total_training_bytes": mem["total_training_bytes"],
                    "bytes_moved_estimate": bytes_moved, "arithmetic_intensity": intensity,
                    "bottleneck": bottleneck, "token_sweep": token_sweep,
                    "note": "ridge=200 为教学示意，真实硬件拐点由峰值算力/带宽决定"},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v00_ch04_numerics.svg"],
    }
    write_json(ROOT / "outputs/v00/ch04.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print("diff", max_abs_diff, "params", params, "flops", mlp["flops"], "intensity", intensity, bottleneck)
    print([(r["tokens"], round(r["intensity"], 1), r["bottleneck"]) for r in token_sweep])
    return data


if __name__ == "__main__":
    main()