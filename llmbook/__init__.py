"""《大模型：从原理到系统》配套代码包（B0）。

所有模块只依赖 CPU；B0 冻结以下公共接口：
- llmbook.nn.attention: ScaledDotProductAttention, MultiHeadAttention, softmax_grad
- llmbook.nn.rope: apply_rope
- llmbook.posttrain.grpo: grpo_advantages, grpo_loss, kl_penalty
- llmbook.inference.kvcache: kv_cache_bytes
- llmbook.perf.roofline: inference_estimate
- llmbook.perf.flops: count_flops, flops_mlp, roofline
"""

__version__ = "0.1.0-b0"