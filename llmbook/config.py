"""全书共用的模型配置与参数量核算。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class GPTConfig:
    """冻结的 GPT 配置字段（与 1.5 一致）。

    n_layer: 层数 L
    d_model: 残差流宽度
    n_head: 查询头数 h
    d_ff: FFN 隐藏维度
    vocab_size: 词表大小
    max_seq_len: 最大序列长度
    tie_embeddings: 输入嵌入与输出头是否共享权重（默认共享）
    """

    n_layer: int = 4
    d_model: int = 128
    n_head: int = 4
    d_ff: int = 512
    vocab_size: int = 1000
    max_seq_len: int = 512
    tie_embeddings: bool = True

    def __post_init__(self) -> None:
        if self.d_model % self.n_head != 0:
            raise ValueError("d_model 必须能被 n_head 整除")
        if min(self.n_layer, self.d_model, self.n_head, self.d_ff, self.vocab_size) <= 0:
            raise ValueError("配置字段必须为正整数")

    @property
    def d_head(self) -> int:
        return self.d_model // self.n_head


def cfg_get(cfg: Any, key: str, default: Any = None) -> Any:
    """同时支持 GPTConfig 与 mapping，便于估算器接收 dict。"""
    if isinstance(cfg, Mapping):
        return cfg.get(key, default)
    return getattr(cfg, key, default)


def param_count(cfg: Any) -> int:
    """按 1.5 口径估算总参数量。

    每层：Q/K/V/O 四个 d_model×d_model 矩阵（4 d^2）+
    SwiGLU 三个 d_model×d_ff 矩阵（3 d d_ff）。
    另加 token embedding（V d）与最后的 RMSNorm（d）；若输出头不共享再 +V d。
    偏置项按 0 计（与 Llama 式无偏置实现一致）。
    """
    L = int(cfg_get(cfg, "n_layer"))
    d = int(cfg_get(cfg, "d_model"))
    d_ff = int(cfg_get(cfg, "d_ff"))
    V = int(cfg_get(cfg, "vocab_size"))
    tie = bool(cfg_get(cfg, "tie_embeddings", True))
    per_layer = 4 * d * d + 3 * d * d_ff
    total = L * per_layer + V * d + d
    if not tie:
        total += V * d
    return int(total)