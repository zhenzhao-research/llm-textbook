"""2.1 与 2.8/5.1 的共同推理接口。"""

from .sampling import (
    beam_search,
    greedy_decode,
    next_token_logits,
    repetition_penalty,
    sequence_logprob,
    top_k_sample,
    top_p_sample,
)

__all__ = [
    "greedy_decode",
    "beam_search",
    "top_k_sample",
    "top_p_sample",
    "repetition_penalty",
    "next_token_logits",
    "sequence_logprob",
]