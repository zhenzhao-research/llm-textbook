"""8.4 CPU Lab：toy GPT 的 logit lens / activation patching / 归纳头 / 小型 SAE。

数据：随机长度前缀 + 重复 motif 的合成语料（前缀长度 1..5 循环），任务为预测第二遍 motif 的
第 6 个 token；只有通过 token 匹配（归纳）而不是固定位置偏移才能泛化到所有前缀长度。
"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F

from llmbook.config import GPTConfig
from llmbook.interp.heads import detect_induction_heads
from llmbook.interp.logit_lens import all_layers_logits, forward_with_cache, layer_entropies
from llmbook.interp.patching import activation_patching
from llmbook.interp.sae import sae_without_l1, train_sae
from llmbook.nn.gpt import MiniGPT
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 2
K = 5            # motif 长度 6；输入含 motif 全部 6 个 token 再 + motif[:5]，target=motif[5]
VOCAB = 24
T_STEPS = 1200
BATCH = 64


def make_bucket(rng: np.random.Generator, n: int, r: int) -> list[tuple[list[int], int]]:
    out = []
    for _ in range(n):
        perms = rng.permutation(np.arange(1, VOCAB - 1))
        motif = perms[:K + 1].tolist()
        filler = perms[K + 1:K + 1 + r].tolist()
        out.append((filler + motif + motif[:K], motif[K]))
    return out


def train_toy_model() -> tuple[MiniGPT, dict]:
    torch.manual_seed(SEED); torch.set_num_threads(2)
    cfg = GPTConfig(n_layer=2, d_model=32, n_head=4, d_ff=64, vocab_size=VOCAB, max_seq_len=32, tie_embeddings=True)
    model = MiniGPT(cfg, dropout=0.0)
    rng = np.random.default_rng(SEED)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=1e-3)
    losses = []
    for step in range(1, T_STEPS + 1):
        r = (step % 5) + 1
        batch = make_bucket(rng, BATCH, r)
        X = torch.tensor([b[0] for b in batch]); Y = torch.tensor([b[1] for b in batch])
        loss = F.cross_entropy(model(X)[:, -1, :], Y)
        opt.zero_grad(); loss.backward(); opt.step()
        if step % 200 == 0:
            losses.append({"step": step, "loss": round(float(loss.detach()), 4)})
    return model, {"steps": T_STEPS, "batch_size": BATCH, "final_loss": losses[-1]["loss"], "loss_log": losses,
                   "params": model.num_parameters()}


def main() -> dict:
    t0 = time.perf_counter()
    model, train_info = train_toy_model()
    model.eval()
    gen = np.random.default_rng(SEED + 100)
    eval_sets = {r: make_bucket(gen, 12, r) for r in range(1, 6)}
    eval_all = [x for r in range(1, 6) for x in eval_sets[r]]

    # 1) 测试准确率 + logit lens 逐层熵
    correct = 0
    ent_rows = []          # [layer][sample]
    top1_rows = []
    with torch.no_grad():
        for seq, target in eval_all:
            logits = model(torch.tensor(seq)[None])[0, -1]
            pred = int(logits.argmax()); correct += int(pred == target)
            alls = all_layers_logits(model, seq)
            ent_rows.append([float(layer_entropies(a)[-1]) for a in alls])
            top1_rows.append([int(a[-1].argmax()) for a in alls])
    test_acc = correct / len(eval_all)
    ent_mean = np.array(ent_rows).mean(axis=0).tolist()
    top1_acc_layers = [float(np.mean([top1_rows[i][l] == eval_all[i][1] for i in range(len(eval_all))])) for l in range(3)]
    lens_example = {"seq": eval_all[0][0], "target": eval_all[0][1], "layer_entropies": ent_rows[0],
                    "layer_top1": top1_rows[0]}

    # 2) 归纳头检测（用训练同分布 30 条序列）
    seqs_for_heads = [x[0] for r in range(1, 6) for x in make_bucket(np.random.default_rng(SEED + 200 + r), 6, r)]
    heads = detect_induction_heads(model, seqs_for_heads)
    top_head = heads[0]
    by_layer = {0: [h for h in heads if h["layer"] == 0], 1: [h for h in heads if h["layer"] == 1]}
    layer0_mean = float(np.mean([h["induction_score"] for h in by_layer[0]]))
    layer1_mean = float(np.mean([h["induction_score"] for h in by_layer[1]]))

    # 3) activation patching：破坏第一遍 motif 的“源位置”（target 所在位置 r+5），
    #    单独修补源位置不恢复，源位置+最后 query 位置一起修补恢复；逐头修补看分布。
    patch_examples = []
    for r in range(1, 6):
        for seq, target in eval_sets[r][:2]:
            p_src = r + K          # 第一遍 motif 的最后一个 token（=target）位置
            corrupt = list(seq)
            g = [v for v in range(1, VOCAB - 1) if v not in seq][0]
            corrupt[p_src] = g
            T = len(seq)
            d_src = {"tokens": seq, "target_token": target, "patch_positions": [p_src]}
            d_both = {"tokens": seq, "target_token": target, "patch_positions": [p_src, T - 1]}
            x_src = {"tokens": corrupt, "target_token": target, "patch_positions": [p_src]}
            x_both = {"tokens": corrupt, "target_token": target, "patch_positions": [p_src, T - 1]}
            rec_src = [activation_patching(model, d_src, x_src, l) for l in range(2)]
            rec_both = [activation_patching(model, d_both, x_both, l) for l in range(2)]
            rec_heads = [activation_patching(model, d_both, x_both, 0, h) for h in range(4)]
            with torch.no_grad():
                lc = model(torch.tensor(seq)[None])[0, -1]; lx = model(torch.tensor(corrupt)[None])[0, -1]
            patch_examples.append({"r": r, "source_pos": p_src, "target": target,
                                   "clean_top1": int(lc.argmax()), "corrupt_top1": int(lx.argmax()),
                                   "delta_target": float(lc[target] - lx[target]),
                                   "rec_source_only": rec_src, "rec_source_and_last": rec_both,
                                   "rec_heads_layer0": rec_heads})
    mean_src = [float(np.mean([e["rec_source_only"][l] for e in patch_examples])) for l in range(2)]
    mean_both = [float(np.mean([e["rec_source_and_last"][l] for e in patch_examples])) for l in range(2)]
    mean_heads = [float(np.mean([e["rec_heads_layer0"][h] for e in patch_examples])) for h in range(4)]
    patching_summary = {"mean_source_only_by_layer": mean_src, "mean_source_and_last_by_layer": mean_both,
                        "mean_head_recovery_layer0": mean_heads, "examples": patch_examples}

    # 4) SAE：抽取 block1 输出残差（residuals[2]），训练 d_dict=64 的 SAE
    acts = []
    for r in range(1, 6):
        for seq, _ in make_bucket(np.random.default_rng(SEED + 300 + r), 40, r):
            acts.append(forward_with_cache(model, seq)["residuals"][2])
    activations = np.concatenate(acts, axis=0).astype(np.float32)
    sae, sae_info = train_sae(activations, d_dict=64, l1_coef=0.05, steps=600, seed=0, lr=2e-2, eval_every=50)
    ablation = sae_without_l1(activations, d_dict=64, steps=600, seed=0)

    train_time = time.perf_counter() - t0
    # 图：左 logit lens 熵曲线；右 patching 柱状（逐层 + 4 头）+ SAE 曲线需要 3 子图
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    layers_axis = [0, 1, 2]
    axes[0].plot(layers_axis, ent_mean, "o-", label="mean entropy (nats)")
    axes[0].plot(layers_axis, [1 - a for a in top1_acc_layers], "s--", label="top-1 error rate")
    axes[0].set_xticks(layers_axis); axes[0].set_xlabel("residual stream layer (0=embedding, 2=final)")
    axes[0].set_title("logit lens: prediction sharpens with depth"); axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    xs = np.arange(6)
    axes[1].bar(xs, mean_src + mean_both + [0.0, 0.0], color=["#9ecae1", "#9ecae1", "#3182bd", "#3182bd", "#cccccc", "#cccccc"])
    axes[1].set_xticks(xs); axes[1].set_xticklabels(["L0 src", "L1 src", "L0 src+last", "L1 src+last", "-", "-"], fontsize=7)
    axes[1].set_ylim(-0.05, 1.15); axes[1].set_title("activation patching recovery"); axes[1].grid(alpha=0.25, axis="y")
    axes[1].text(0.98, 0.96, "head recovery L0: " + ",".join(f"{v:.2f}" for v in mean_heads),
                 transform=axes[1].transAxes, ha="right", va="top", fontsize=7)
    hist = sae_info["history"]
    axes[2].plot(hist["step"], hist["recon"], "o-", label="recon MSE")
    axes[2].set_xlabel("SAE step"); axes[2].set_ylabel("reconstruction MSE", color="#1f77b4")
    ax2 = axes[2].twinx(); ax2.plot(hist["step"], hist["mean_l0"], "s--", color="#d62728", label="mean L0")
    ax2.set_ylabel("mean active features (L0)", color="#d62728")
    axes[2].set_title("SAE: reconstruction vs sparsity"); axes[2].grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v08_ch04_interp.svg"); plt.close(fig)

    assertions = [
        {"name": "toy_model_and_logit_lens", "expected": "test_acc=1.0；末层平均熵 < embedding 层平均熵；末层 top1 准确率接近 1",
         "actual": f"test_acc={test_acc}, layer_entropies={[round(e, 3) for e in ent_mean]}, layer_top1_acc={top1_acc_layers}",
         "passed": bool(test_acc >= 0.98 and ent_mean[2] < ent_mean[0] and top1_acc_layers[2] >= 0.95)},
        {"name": "head_induction_scores_ranked", "expected": "最高 induction score >0.6，且 layer0 平均 > layer1；最高头的 induction 远高于 prev-token score",
         "actual": f"top=(L{top_head['layer']},H{top_head['head']}) score={top_head['induction_score']:.3f} prev={top_head['prev_token_score']:.3f}; L0 mean={layer0_mean:.3f}, L1 mean={layer1_mean:.3f}",
         "passed": bool(top_head["induction_score"] > 0.6 and layer0_mean > layer1_mean and top_head["induction_score"] > top_head["prev_token_score"] + 0.3)},
        {"name": "patching_localizes_source", "expected": "只补源位置恢复率≈0；补源+末位置两层均>0.95；单头恢复率不完全饱和且不全为 0",
         "actual": f"source_only={[round(x, 3) for x in mean_src]}, source+last={[round(x, 3) for x in mean_both]}, heads={[round(x, 3) for x in mean_heads]}",
         "passed": bool(max(abs(x) for x in mean_src) < 0.05 and min(mean_both) > 0.95 and 0.2 < max(mean_heads) < 0.99 and min(mean_heads) < 0.2)},
        {"name": "sae_reduces_recon_and_is_sparse", "expected": "final_recon < 0.5*init_recon 且 <0.1；mean_l0 < 0.7*d_dict；λ=0 对照的 L0 高于 λ=0.05",
         "actual": f"init={sae_info['init_recon']:.3f}, final={sae_info['final_recon']:.4f}, mean_l0={sae_info['mean_l0']:.2f}, dead={sae_info['dead_features']}; ablation(l1=0) l0={ablation['mean_l0']:.2f}, recon={ablation['final_recon']:.4f}",
         "passed": bool(sae_info["final_recon"] < 0.5 * sae_info["init_recon"] and sae_info["final_recon"] < 0.1
                        and sae_info["mean_l0"] < 0.7 * 64 and ablation["mean_l0"] > sae_info["mean_l0"])},
    ]
    data = {
        "chapter": "8.4", "lab": "toy_transformer_mechanistic_analysis", "seed": SEED,
        "config": {"n_layer": 2, "d_model": 32, "n_head": 4, "d_ff": 64, "vocab_size": VOCAB, "motif_len": K + 1,
                   "prefix_len_range": [1, 5], "train_steps": T_STEPS, "batch_size": BATCH, "sae_d_dict": 64,
                   "sae_l1_coef": 0.05, "sae_steps": 600, "n_eval": len(eval_all), "n_sae_activations": int(activations.shape[0])},
        "metrics": {"params": train_info["params"], "train": train_info, "test_acc": test_acc,
                    "logit_lens": {"layer_entropy_mean": ent_mean, "layer_top1_acc": top1_acc_layers, "example_last": lens_example},
                    "induction_heads": {"top_head": top_head, "ranking": heads, "layer0_mean_score": layer0_mean,
                                        "layer1_mean_score": layer1_mean},
                    "patching": patching_summary,
                    "sae": {k: v for k, v in sae_info.items() if k != "history"}, "sae_history": sae_info["history"],
                    "sae_ablation_no_l1": ablation},
        "assertions": assertions, "runtime_sec": round(train_time, 2), "figures": ["plots/v08_ch04_interp.svg"],
    }
    write_json(ROOT / "outputs/v08/ch04.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    print("SAE", {k: round(v, 4) if isinstance(v, float) else v for k, v in sae_info.items() if k != "history"}, "ablation", ablation)
    return data


if __name__ == "__main__":
    main()