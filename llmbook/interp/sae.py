"""8.4 稀疏自编码器（SAE）：ReLU 编码器 + 线性解码器 + L1 稀疏约束。"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F


class SAEModule(nn.Module):
    """z = ReLU(W_enc h + b_enc)，h_hat = W_dec z + b_dec；损失 = MSE + λ·mean|z|。"""

    def __init__(self, d_in: int, d_dict: int, l1_coef: float):
        super().__init__()
        if d_in <= 0 or d_dict <= 0:
            raise ValueError("维度需为正")
        self.d_in = int(d_in); self.d_dict = int(d_dict); self.l1_coef = float(l1_coef)
        self.encoder = nn.Linear(d_in, d_dict)
        self.decoder = nn.Linear(d_dict, d_in)
        nn.init.xavier_uniform_(self.encoder.weight)
        nn.init.zeros_(self.encoder.bias)
        nn.init.xavier_uniform_(self.decoder.weight)
        nn.init.zeros_(self.decoder.bias)

    def forward(self, h: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        z = F.relu(self.encoder(h))
        h_hat = self.decoder(z)
        return h_hat, z

    def loss(self, h: torch.Tensor) -> tuple[torch.Tensor, dict]:
        h_hat, z = self.forward(h)
        recon = F.mse_loss(h_hat, h)
        l1 = z.abs().mean()
        total = recon + self.l1_coef * l1
        return total, {"loss": float(total.detach()), "recon": float(recon.detach()), "l1": float(l1.detach())}


def train_sae(activations: np.ndarray, d_dict: int, l1_coef: float, steps: int, seed: int = 0,
              lr: float = 2e-2, batch_size: int = 64, eval_every: int = 50) -> tuple[SAEModule, dict]:
    """在 CPU 上训练小型 SAE，返回 (SAEModule, 训练摘要含逐段重建/稀疏曲线)。"""
    X = torch.tensor(np.asarray(activations, dtype=np.float32))
    if X.ndim != 2:
        raise ValueError("activations 需为 [N,d]")
    torch.manual_seed(seed)
    sae = SAEModule(X.shape[1], d_dict, l1_coef)
    opt = torch.optim.Adam(sae.parameters(), lr=lr)
    rng = np.random.default_rng(seed)
    N = X.shape[0]
    hist = {"step": [], "loss": [], "recon": [], "l1": [], "mean_l0": []}
    init_hat, init_z = sae(X)
    init_recon = float(F.mse_loss(init_hat, X).detach())
    for step in range(1, steps + 1):
        idx = rng.integers(0, N, size=min(batch_size, N))
        xb = X[idx]
        opt.zero_grad()
        total, parts = sae.loss(xb)
        total.backward(); opt.step()
        if step == 1 or step % eval_every == 0 or step == steps:
            with torch.no_grad():
                hat, z = sae(X)
                hist["step"].append(step)
                hist["loss"].append(float((F.mse_loss(hat, X) + l1_coef * z.abs().mean()).detach()))
                hist["recon"].append(float(F.mse_loss(hat, X).detach()))
                hist["l1"].append(float(z.abs().mean().detach()))
                hist["mean_l0"].append(float((z > 1e-8).float().sum(dim=1).mean().detach()))
    with torch.no_grad():
        hat, z = sae(X)
        recon_final = float(F.mse_loss(hat, X).detach())
        active = (z > 1e-8).float().mean(dim=0)
        info = {
            "d_in": int(X.shape[1]), "d_dict": int(d_dict), "l1_coef": float(l1_coef), "steps": int(steps),
            "init_recon": init_recon, "final_recon": recon_final,
            "final_l1": float(z.abs().mean().detach()),
            "mean_l0": float((z > 1e-8).float().sum(dim=1).mean().detach()),
            "l0_fraction": float(((z > 1e-8).float().sum(dim=1).mean() / d_dict).detach()),
            "dead_features": int((active == 0).sum().item()),
            "max_feature_freq": float(active.max().detach()),
            "feature_freq_top10": [float(v) for v in torch.topk(active, k=min(10, d_dict)).values.tolist()],
            "history": hist, "n_activations": int(N),
        }
    return sae, info


def sae_without_l1(activations: np.ndarray, d_dict: int, steps: int, seed: int = 0) -> dict:
    """对照：λ=0 时重建更低但平均激活特征数显著更多（消融用）。"""
    _, info = train_sae(activations, d_dict, 0.0, steps, seed=seed)
    return {"final_recon": info["final_recon"], "mean_l0": info["mean_l0"], "dead_features": info["dead_features"]}