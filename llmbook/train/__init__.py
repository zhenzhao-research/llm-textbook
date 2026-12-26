"""训练模块：1.6 训练器、2.4 预训练目标与 2.5 优化稳定性组件。"""

from .objectives import (
    collate_masked_examples,
    loss_on_targets,
    mask_clm,
    mask_fim,
    mask_mlm,
    pack_sequences,
    packing_leakage_check,
)
from .stability import build_schedule, detect_spike, train_with_accum, z_loss
from .trainer import Trainer, token_cross_entropy

__all__ = [
    "Trainer",
    "token_cross_entropy",
    "mask_clm",
    "mask_mlm",
    "mask_fim",
    "collate_masked_examples",
    "loss_on_targets",
    "pack_sequences",
    "packing_leakage_check",
    "build_schedule",
    "train_with_accum",
    "detect_spike",
    "z_loss",
]
