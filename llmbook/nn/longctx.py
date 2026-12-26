"""2.8 长上下文与上下文学习：RoPE 缩放、位置插值、needle 评测辅助。

本模块只实现训练/推理机制中的可复算部分：
- `rope_apply`：在已有 `apply_rope` 之上支持位置缩放（PI）与 NTK-aware base 缩放；
- `interpolate_pos`：把长度 L_target 的位置映射回训练窗口 L_train；
- `needle_eval`：把一根 needle 事实插入长文本的不同相对位置，生成可评分实例。

`needle_eval` 不绑定具体模型：传入 `predict(prompt)->str` 才计算准确率；不传时只返回
构造好的实例，便于单元测试与离线检查。
"""

from __future__ import annotations

import math
from typing import Any, Callable, Iterable, Sequence

import torch
from torch import Tensor

from .rope import apply_rope


def rope_apply(
    x: Tensor,
    pos: Tensor | Sequence[float],
    factor: float = 1.0,
    *,
    base: float = 10000.0,
    mode: str = "pi",
) -> Tensor:
    """对 [B,n,h,d_h] 的 Q/K 张量施加缩放 RoPE。

    参数
    ----
    x : [B,n,h,d_h]，d_h 必须为偶数。
    pos : 长度 n 的原始位置（通常为 0..n-1）。
    factor : 缩放因子。`mode="pi"` 时角度用 pos/factor（位置插值）；
              `mode="ntk"` 时位置不变，把 base 放大为 base * factor^(d_h/(d_h-2))。
    base : RoPE 基频，默认 10000。

    注意：PI 与 NTK 都只改变 Q/K 的旋转角，不改变 V；二者都保持同一序列内
    “旋转角只依赖位置差”的相对性，但压缩的是不同的频率分量。
    """
    if x.ndim != 4:
        raise ValueError(f"x 需要 4 维 [B,n,h,d_h]，收到 {tuple(x.shape)}")
    d_h = int(x.shape[-1])
    if d_h % 2 != 0:
        raise ValueError("RoPE 要求 d_h 为偶数")
    n = int(x.shape[1])
    factor = float(factor)
    if not math.isfinite(factor) or factor <= 0:
        raise ValueError("factor 必须是正的有限数")
    if isinstance(pos, Tensor):
        p = pos.to(device=x.device, dtype=torch.float64).flatten()
    else:
        p = torch.as_tensor(list(pos), device=x.device, dtype=torch.float64).flatten()
    if p.numel() != n:
        raise ValueError(f"pos 长度必须等于 n={n}，收到 {p.numel()}")
    mode_l = str(mode).lower()
    if mode_l == "pi":
        eff_pos = p / factor
        eff_base = float(base)
    elif mode_l == "ntk":
        if d_h <= 2:
            raise ValueError("NTK-aware 缩放要求 d_h > 2")
        eff_pos = p
        eff_base = float(base) * factor ** (d_h / (d_h - 2))
    else:
        raise ValueError("mode 只支持 'pi' 或 'ntk'")
    return apply_rope(x, positions=eff_pos.to(dtype=x.dtype), base=eff_base)


def interpolate_pos(
    pos: Tensor | Sequence[float] | float,
    L_train: int,
    L_target: int,
) -> Tensor:
    """位置插值：把目标长度位置映射到训练窗口。

    返回 `pos * (L_train / L_target)`；当 L_target > L_train 时，位置间距被压缩，
    原本落在训练窗口外的相对距离被压回训练时见过的范围。
    """
    lt = int(L_train)
    lT = int(L_target)
    if lt <= 0 or lT <= 0:
        raise ValueError("L_train 与 L_target 必须为正整数")
    if isinstance(pos, Tensor):
        p = pos.to(dtype=torch.float32)
    else:
        p = torch.as_tensor(pos, dtype=torch.float32)
    return p * (float(lt) / float(lT))


def _boundary_index(text: str, frac: float) -> int:
    """把 [0,1] 的相对位置吸附到最近的空白/句子边界，避免把 needle 插入词中。"""
    frac = min(max(float(frac), 0.0), 1.0)
    if not text:
        return 0
    raw = int(round(frac * len(text)))
    if raw <= 0:
        return 0
    if raw >= len(text):
        return len(text)
    # 先找右侧边界；找不到再向左；极端长词时退回 raw。
    for i in range(raw, len(text)):
        if text[i].isspace() or text[i] in ".!?;":
            return i + 1 if text[i] in ".!?" else i
    for i in range(raw - 1, -1, -1):
        if text[i].isspace() or text[i] in ".!?;":
            return i + 1 if text[i] in ".!?" else i
    return raw


def _insert_at(text: str, needle: str, frac: float) -> tuple[str, int]:
    idx = _boundary_index(text, frac)
    left = text[:idx]
    right = text[idx:]
    if left and not left[-1].isspace():
        left += " "
    if right and not right[0].isspace():
        right = " " + right
    return left + needle.strip() + right, idx


def needle_eval(
    text: str,
    needle: str,
    positions: Iterable[float],
    *,
    query: str = "",
    predict: Callable[[str], str] | None = None,
    target: str | None = None,
) -> dict[str, Any]:
    """在长文本的多个相对位置注入 needle，并可选地用 `predict` 评分。

    `text` 是背景长文，`needle` 是要注入的事实句，`query` 是追加在文末的问题。
    `positions` 是 0..1 的相对位置（头/中/尾分别可取 0.05/0.5/0.95）。
    返回每个位置的 prompt、注入字符下标、相对位置，以及可选准确率；不会修改原文本。
    """
    if not isinstance(text, str) or not text:
        raise ValueError("text 必须是非空字符串")
    if not isinstance(needle, str) or not needle.strip():
        raise ValueError("needle 必须是非空字符串")
    pos_list = [float(p) for p in positions]
    if not pos_list:
        raise ValueError("positions 不能为空")
    if any((not math.isfinite(p)) or p < 0.0 or p > 1.0 for p in pos_list):
        raise ValueError("positions 每个值必须在 [0, 1] 内")
    instances: list[dict[str, Any]] = []
    for p in pos_list:
        prompt_body, idx = _insert_at(text, needle, p)
        prompt = prompt_body + query
        inst: dict[str, Any] = {
            "relative_pos": p,
            "insert_index": int(idx),
            "prompt": prompt,
            "answer": target,
        }
        if predict is not None:
            if not callable(predict):
                raise TypeError("predict 必须可调用")
            pred = predict(prompt)
            pred_str = "" if pred is None else str(pred)
            inst["prediction"] = pred_str
            if target is not None:
                inst["correct"] = bool(str(target) in pred_str)
        instances.append(inst)
    out: dict[str, Any] = {
        "needle": needle,
        "query": query,
        "positions": pos_list,
        "instances": instances,
        "n": len(instances),
    }
    if predict is not None and target is not None:
        acc = [1.0 if inst["correct"] else 0.0 for inst in instances]
        out["accuracy_by_position"] = [
            {"relative_pos": p, "accuracy": a}
            for p, a in zip(pos_list, acc)
        ]
        out["mean_accuracy"] = float(sum(acc) / len(acc))
    return out


__all__ = ["rope_apply", "interpolate_pos", "needle_eval"]