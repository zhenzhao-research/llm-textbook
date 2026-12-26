"""7.2 CPU Lab：多模态 projector 实现与参数核算（合成特征，不训练大模型）。

运行：python -m labs.v07.ch02_architecture
输出：outputs/v07/ch02.json，plots/v07_ch02_architecture.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from llmbook.multimodal.projector import LinearProjector, MLPProjector, QFormerLite, count_params
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    B, N, d_v, d_lm, M, n_text = 2, 64, 768, 512, 8, 10
    v = torch.randn(B, N, d_v, requires_grad=False)
    text = torch.randn(B, n_text, d_lm)
    modules = {
        "linear": LinearProjector(d_v, d_lm),
        "mlp": MLPProjector(d_v, d_lm),
        "qformer_lite": QFormerLite(num_queries=M, d=d_lm, n_heads=4, d_in=d_v),
    }
    outputs, chains, params = {}, {}, {}
    for name, mod in modules.items():
        mod.eval()
        with torch.no_grad():
            out = mod(v)
        outputs[name] = tuple(out.shape)
        chains[name] = f"({B},{N},{d_v}) -> {chains_shape(out)}"
        params[name] = count_params(mod)
    for name, mod in modules.items():
        with torch.no_grad():
            with_text = torch.cat([mod(v), text], dim=1)
        chains[name] += f" --cat text({n_text})--> ({B},{with_text.shape[1]},{d_lm})"

    ratio = M / (M + n_text)
    formula_linear = d_v * d_lm + d_lm
    formula_mlp = (d_v * d_lm + d_lm) + (d_lm * d_lm + d_lm)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    names = list(params)
    axes[0].bar(names, [params[n] / 1e6 for n in names], color=["#5b8ff9", "#61ddaa", "#f6bd16"])
    axes[0].set_ylabel("parameters (M)"); axes[0].set_title("projector parameter count")
    for i, n in enumerate(names):
        axes[0].text(i, params[n] / 1e6 + 0.05, f"{params[n]/1e6:.2f}M", ha="center")
    axes[0].grid(axis="y", alpha=0.25)
    ratios = [M / (M + n_text), N / (N + n_text)]
    axes[1].bar(["after projection\n(8 vision tokens)", "before projection\n(64 vision tokens)"], ratios,
                color=["#5b8ff9", "#e8684a"])
    axes[1].set_ylabel("vision token share of context"); axes[1].set_ylim(0, 1)
    axes[1].set_title("context budget (8 queries + 10 text tokens)")
    for i, r in enumerate(ratios):
        axes[1].text(i, r + 0.02, f"{r:.2f}", ha="center")
    axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig_path = ROOT / "plots/v07_ch02_architecture.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "projector_shapes_and_dims", "expected": "linear/mlp (2,64,512), qformer (2,8,512), all d=512",
         "actual": str(outputs),
         "passed": bool(outputs["linear"] == (B, N, d_lm) and outputs["mlp"] == (B, N, d_lm)
                        and outputs["qformer_lite"] == (B, M, d_lm))},
        {"name": "linear_param_formula_matches", "expected": f"{formula_linear}",
         "actual": str(params["linear"]), "passed": bool(params["linear"] == formula_linear)},
        {"name": "mlp_param_formula_matches", "expected": f"{formula_mlp}",
         "actual": str(params["mlp"]), "passed": bool(params["mlp"] == formula_mlp)},
        {"name": "qformer_heavier_but_shortens_context", "expected": "params qformer > mlp and vision share < 0.5",
         "actual": f"{params['qformer_lite']} > {params['mlp']}, share={ratio:.2f}",
         "passed": bool(params["qformer_lite"] > params["mlp"] and ratio < 0.5)},
    ]
    data = {
        "chapter": "7.2", "lab": "lab_multimodal_projector", "seed": SEED,
        "config": {"B": B, "vision_tokens": N, "dv": d_v, "d_lm": d_lm, "queries": M, "n_text": n_text,
                   "note": "随机合成特征；只验证形状与参数量，不代表真实图文对齐效果"},
        "metrics": {"params": params, "output_shapes": outputs, "forward_chains": chains,
                    "formula_linear": formula_linear, "formula_mlp": formula_mlp,
                    "vision_context_share_before": N / (N + n_text), "vision_context_share_after": ratio,
                    "stages": {"alignment": "对比/投影匹配", "pretrain": "大规模图文下一 token 预测",
                               "sft": "对话交叉熵 + 文本外 mask", "rl": "4.2/4.4 奖励 + KL 约束"}},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v07_ch02_architecture.svg"],
    }
    write_json(ROOT / "outputs/v07/ch02.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print(params, outputs, chains)
    return data


def chains_shape(out: torch.Tensor) -> str:
    return "(" + ",".join(map(str, out.shape)) + ")"


if __name__ == "__main__":
    main()