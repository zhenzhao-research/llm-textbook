"""后训练子包：SFT、偏好优化（RLHF/DPO）与 RLVR/GRPO 的 CPU 参考实现。"""

from .dpo import beta_sweep, dpo_loss, dpo_objective, implicit_reward
from .grpo import (
    categorical_entropy,
    grpo_advantages,
    grpo_loss,
    grpo_token_loss,
    kl_penalty as grpo_kl_penalty,
)
from .ppo import bt_loss, compute_advantage, gae, kl_penalty, ppo_loss
from .sft import (
    SFTConfig,
    TinyCausalLM,
    build_conversation,
    collate_conversations,
    evaluate_format_compliance,
    sequence_sft_loss,
    sft_loss,
    train_sft,
)

__all__ = [
    "SFTConfig", "TinyCausalLM", "build_conversation", "collate_conversations",
    "evaluate_format_compliance", "sequence_sft_loss", "sft_loss", "train_sft",
    "bt_loss", "compute_advantage", "gae", "kl_penalty", "ppo_loss",
    "dpo_loss", "dpo_objective", "implicit_reward", "beta_sweep",
    "categorical_entropy", "grpo_advantages", "grpo_loss", "grpo_token_loss",
    "grpo_kl_penalty",
]