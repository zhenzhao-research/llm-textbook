"""7.1 CPU Lab：小型 ViT 分类 + CLIP 式相似度（合成 16×16 几何图）。

运行：python -m labs.v07.ch01_vision
输出：outputs/v07/ch01.json，plots/v07_ch01_vision.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn.functional as F

from llmbook.multimodal.vision import SmallViT, info_nce_loss, patchify, siglip_loss
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def make_images(n: int = 640, seed: int = 0) -> tuple[torch.Tensor, torch.Tensor]:
    g = torch.Generator().manual_seed(seed)
    r = torch.arange(16).view(16, 1)
    c = torch.arange(16).view(1, 16)
    patterns = [
        ((r % 4 < 2).expand(16, 16)),
        ((c % 4 < 2).expand(16, 16)),
        (((r + c) % 4 < 2)),
        ((r < 2) | (r >= 14) | (c < 2) | (c >= 14)),
    ]
    y = torch.arange(n) % 4
    x = torch.stack([patterns[int(k)].float() for k in y]).unsqueeze(1)
    x = x + 0.12 * torch.randn(x.shape, generator=g)
    return x, y


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    torch.set_num_threads(1)
    xtr, ytr = make_images(640, seed=SEED)
    xte, yte = make_images(128, seed=SEED + 1)
    xtr, ytr, xte, yte = xtr[:512], ytr[:512], xte[:128], yte[:128]
    model = SmallViT(in_ch=1, patch=4, d=32, depth=2, n_heads=4, n_classes=4, img_size=16)
    opt = torch.optim.Adam(model.parameters(), lr=3e-3)
    g = torch.Generator().manual_seed(SEED)
    losses, accs = [], []
    for epoch in range(8):
        perm = torch.randperm(512, generator=g)
        ep_loss = 0.0
        for i in range(0, 512, 64):
            idx = perm[i:i + 64]
            opt.zero_grad()
            logits = model(xtr[idx])
            loss = F.cross_entropy(logits, ytr[idx])
            loss.backward()
            opt.step()
            ep_loss += float(loss.item()) * len(idx)
        losses.append(ep_loss / 512)
        with torch.no_grad():
            accs.append(float((model(xte).argmax(-1) == yte).float().mean().item()))
    with torch.no_grad():
        logits, emb = model(xte, return_embed=True)
        acc = float((logits.argmax(-1) == yte).float().mean().item())
        # 合成文本原型：与图像类质心对齐的小扰动（仅演示对齐后的相似度矩阵形态）
        prototypes = []
        g2 = torch.Generator().manual_seed(SEED + 2)
        for k in range(4):
            center = emb[yte == k].mean(dim=0)
            proto = center + 0.15 * torch.randn(32, generator=g2)
            prototypes.append(F.normalize(proto, dim=-1))
        txt = torch.stack(prototypes)
        sim = emb[:8] @ txt.T
        pos = float(sim.diagonal().mean()) if False else float(sum(sim[i, int(yte[i])] for i in range(8)) / 8)
        neg_vals = [sim[i, j] for i in range(8) for j in range(4) if j != int(yte[i])]
        nce = float(info_nce_loss(emb[:8], txt[yte[:8]], tau=0.1).item())
        sig = float(siglip_loss(emb[:8], txt[yte[:8]], tau=0.1).item())
    patch_tokens = patchify(xtr[:1], 4).shape
    param_count = sum(p.numel() for p in model.parameters())

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(range(1, len(losses) + 1), losses, marker="o", label="train loss")
    axes[0].set_xlabel("epoch"); axes[0].set_ylabel("cross-entropy"); axes[0].set_title("SmallViT training")
    axes[0].grid(alpha=0.25); axes[0].legend(fontsize=8)
    axes[0].text(0.98, 0.95, f"test acc={acc:.2f}", transform=axes[0].transAxes, ha="right")
    im = axes[1].imshow(sim.detach().numpy(), cmap="viridis", vmin=-1, vmax=1)
    axes[1].set_xlabel("text prototype class"); axes[1].set_ylabel("image index")
    axes[1].set_title("image-text cosine similarity (synthetic)")
    fig.colorbar(im, ax=axes[1], fraction=0.046)
    fig.tight_layout()
    fig_path = ROOT / "plots/v07_ch01_vision.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {"name": "vit_classification_learns", "expected": "test acc >= 0.85 and loss decreases",
         "actual": f"acc={acc:.3f}, loss {losses[0]:.3f}->{losses[-1]:.3f}",
         "passed": bool(acc >= 0.85 and losses[-1] < losses[0])},
        {"name": "positive_sim_exceeds_negative", "expected": "pos > neg",
         "actual": f"{pos:.3f} > {sum(neg_vals)/len(neg_vals):.3f}",
         "passed": bool(pos > sum(neg_vals) / len(neg_vals))},
        {"name": "patch_token_count", "expected": "N=16 patches, dim=16",
         "actual": f"N={patch_tokens[1]}, dim={patch_tokens[2]}",
         "passed": bool(patch_tokens[1] == 16 and patch_tokens[2] == 16)},
        {"name": "losses_finite", "expected": "info_nce and siglip finite positive",
         "actual": f"nce={nce:.3f}, siglip={sig:.3f}",
         "passed": bool(nce > 0 and sig > 0 and torch.isfinite(torch.tensor(nce + sig)))},
    ]
    data = {
        "chapter": "7.1", "lab": "lab_small_vit_clip", "seed": SEED,
        "config": {"patch": 4, "img_size": 16, "d": 32, "depth": 2, "n_heads": 4,
                   "n_classes": 4, "train": 512, "test": 128, "epochs": 8,
                   "note": "合成几何图与合成文本原型；不代表真实图文对齐效果"},
        "metrics": {"initial_loss": losses[0], "final_loss": losses[-1], "losses": losses,
                    "test_accuracy": acc, "accuracy_curve": accs,
                    "similarity_matrix": sim.detach().tolist(),
                    "positive_mean": pos, "negative_mean": sum(neg_vals) / len(neg_vals),
                    "info_nce": nce, "siglip": sig, "n_patches": int(patch_tokens[1]),
                    "patch_dim": int(patch_tokens[2]), "params": param_count,
                    "attention_note": "16 个 patch 的注意力矩阵为 16x16；分辨率翻倍则 patch 数 x4、注意力元素 x16"},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v07_ch01_vision.svg"],
    }
    write_json(ROOT / "outputs/v07/ch01.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"], "acc", acc)
    return data


if __name__ == "__main__":
    main()