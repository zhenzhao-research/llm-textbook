"""《大模型教科书》配套代码包。

所有模块只依赖 CPU；公共接口如下：
- llmbook.nn.attention: ScaledDotProductAttention, MultiHeadAttention, softmax_grad
- llmbook.nn.rope: apply_rope
- llmbook.posttrain.grpo: grpo_advantages, grpo_loss, kl_penalty
- llmbook.inference.kvcache: kv_cache_bytes
- llmbook.perf.roofline: inference_estimate
- llmbook.perf.flops: count_flops, flops_mlp, roofline
"""

__version__ = "0.1.0-b0"