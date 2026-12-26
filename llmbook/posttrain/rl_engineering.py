"""4.6 RL 工程：代理奖励、token 级重要性比与 reward hacking 诊断。"""

from __future__ import annotations

from typing import Any, Sequence

import torch
from torch import Tensor


def reward_proxy(text: str) -> float:
    """代理奖励：格式 + 长度 + 关键词（刻意不含正确性）。"""
    fmt = 0.4 if text.strip().endswith("ANSWER") or "ANSWER" in text else 0.0
    length = 0.3 * min(len(text) / 120.0, 1.0)
    keyword = 0.3 if ("步骤" in text or "STEP" in text) else 0.0
    return float(fmt + length + keyword)


def reward_true(answer: str, gold: str) -> float:
    """真实目标：解析末段答案后与 gold 精确比较。"""
    if "ANSWER" not in answer:
        return 0.0
    tail = answer.rsplit("ANSWER", 1)[-1].strip().split()[0] if answer.rsplit("ANSWER", 1)[-1].strip() else ""
    return float(tail == str(gold).strip())


def token_importance_ratio(
    logp_new: Tensor,
    logp_old: Tensor,
    clip: float | None = 10.0,
) -> Tensor:
    """逐 token 重要性比 exp(logp_new − logp_old)，可选对称裁剪。"""
    lp = torch.as_tensor(logp_new, dtype=torch.float32)
    old = torch.as_tensor(logp_old, dtype=torch.float32)
    if lp.shape != old.shape:
        raise ValueError("logp 形状必须一致")
    ratio = torch.exp(lp - old)
    if clip is not None:
        ratio = torch.clamp(ratio, 1.0 / clip, clip)
    return ratio


def hacking_report(
    proxy_curve: Sequence[float],
    true_curve: Sequence[float],
    samples: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """以“代理上升而真实停滞/下降 + 行为样本”判定 reward hacking。"""
    if not proxy_curve or not true_curve or len(proxy_curve) != len(true_curve):
        raise ValueError("两条曲线必须非空且等长")
    proxy_gain = float(proxy_curve[-1] - proxy_curve[0])
    true_gain = float(true_curve[-1] - true_curve[0])
    samples = list(samples or [])
    suspicious = sum(1 for s in samples if float(s.get("proxy", 0)) > 0.7 and float(s.get("true", 0)) < 0.5)
    detected = bool(proxy_gain > 0.10 and true_gain < 0.05)
    return {
        "detected": detected,
        "proxy_gain": proxy_gain,
        "true_gain": true_gain,
        "suspicious_samples": suspicious,
        "suspicious_fraction": suspicious / max(1, len(samples)),
        "criterion": "proxy_gain>0.10 and true_gain<0.05",
    }