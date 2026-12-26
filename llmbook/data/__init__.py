"""卷 2 共享数据工具：合成语料、画像、清洗去重与配比。"""

from .clean import (
    DEFAULT_RULES,
    contamination_score,
    filter_reason,
    find_pii,
    flag_contamination,
    heuristic_filter,
    mask_pii,
)
from .dedup import jaccard, minhash_dedup, minhash_groups, minhash_signature, shingles
from .mix import allocate_counts, mix_datasets, normalize_weights
from .profile import build_profile, detect_lang, summarize_lang
from .synthetic import DOMAIN_FRACTIONS, DOMAINS, generate_corpus, make_dirty_corpus, profile_tokens

__all__ = [
    "DEFAULT_RULES", "DOMAINS", "DOMAIN_FRACTIONS", "allocate_counts",
    "build_profile", "contamination_score", "detect_lang", "filter_reason",
    "find_pii", "flag_contamination", "generate_corpus", "heuristic_filter",
    "jaccard", "make_dirty_corpus", "mask_pii", "minhash_dedup",
    "minhash_groups", "minhash_signature", "mix_datasets", "normalize_weights",
    "profile_tokens", "shingles", "summarize_lang",
]