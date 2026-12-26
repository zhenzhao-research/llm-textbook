"""2.1 小语料画像：文档/词元计数、长度分位数、领域与语言占比。"""

from __future__ import annotations

import math
import re
from collections import Counter

from .synthetic import profile_tokens

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_LATIN_RE = re.compile(r"[A-Za-z]")


def detect_lang(text: str) -> str:
    """粗粒度语言判定：优先看文字系统，不依赖外部模型。

    汉字占 CJK+拉丁字母的比例 > 0.2 判为 zh，拉丁字母占优判为 en；
    两者都很少（纯符号/数字）判为 und。
    """
    cjk = len(_CJK_RE.findall(text))
    latin = len(_LATIN_RE.findall(text))
    if cjk + latin == 0:
        return "und"
    return "zh" if cjk / (cjk + latin) > 0.2 else "en"


def summarize_lang(texts: list[str]) -> dict:
    """返回按文档数与按画像 token 数的语言占比（两者都归一化到 1）。"""
    doc_counts: Counter[str] = Counter()
    token_counts: Counter[str] = Counter()
    for text in texts:
        lang = detect_lang(text)
        doc_counts[lang] += 1
        token_counts[lang] += profile_tokens(text)
    n_docs = max(1, len(texts))
    n_tokens = max(1, sum(token_counts.values()))
    langs = sorted(set(doc_counts) | set(token_counts))
    return {
        "n_docs": len(texts),
        "by_docs": {k: doc_counts[k] / n_docs for k in langs},
        "by_tokens": {k: token_counts[k] / n_tokens for k in langs},
    }


def _percentile(sorted_vals: list[int], q: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac)


def build_profile(corpus: list[str] | list[dict]) -> dict:
    """构建小语料画像。

    `corpus` 可以是字符串列表（此时 domain 统一记为 unknown），也可以是含
    `text`/`domain`/`lang` 字段的文档记录列表。所有占比按**画像 token 数**计，
    同时给出按文档数的对照，专门用于暴露“文档数 ≠ token 数”的口径差异。
    """
    if not isinstance(corpus, list) or not corpus:
        raise ValueError("corpus 必须是非空 list")
    texts: list[str] = []
    domains: list[str] = []
    langs: list[str] = []
    for item in corpus:
        if isinstance(item, str):
            texts.append(item)
            domains.append("unknown")
            langs.append(detect_lang(item))
        elif isinstance(item, dict) and isinstance(item.get("text"), str):
            text = item["text"]
            texts.append(text)
            domains.append(str(item.get("domain", "unknown")))
            langs.append(str(item.get("lang") or detect_lang(text)))
        else:
            raise TypeError("corpus 元素必须是 str 或含 text 字段的 dict")
    token_lengths = [profile_tokens(t) for t in texts]
    total_tokens = sum(token_lengths)
    n_docs = len(texts)
    sorted_lens = sorted(token_lengths)
    domain_tokens: Counter[str] = Counter()
    for d, n in zip(domains, token_lengths):
        domain_tokens[d] += n
    domain_docs = Counter(domains)
    lang_tokens: Counter[str] = Counter()
    for lg, n in zip(langs, token_lengths):
        lang_tokens[lg] += n
    lang_docs = Counter(langs)
    domain_order = sorted(domain_docs, key=lambda k: (-domain_tokens[k], k))
    lang_order = sorted(lang_docs, key=lambda k: (-lang_tokens[k], k))
    too_short = sum(1 for n in token_lengths if n < 5)
    empty = sum(1 for t in texts if not t.strip())
    return {
        "n_docs": n_docs,
        "token_total": total_tokens,
        "token_definition": "regex word/number/CJK-char/punctuation token (profile_tokens)",
        "len_min": min(sorted_lens) if sorted_lens else 0,
        "len_p25": round(_percentile(sorted_lens, 0.25), 4),
        "len_p50": round(_percentile(sorted_lens, 0.50), 4),
        "len_p75": round(_percentile(sorted_lens, 0.75), 4),
        "len_max": max(sorted_lens) if sorted_lens else 0,
        "len_mean": round(total_tokens / n_docs, 4),
        "domain_share": {k: round(domain_tokens[k] / total_tokens, 6) for k in domain_order},
        "domain_doc_share": {k: round(domain_docs[k] / n_docs, 6) for k in domain_order},
        "domain_token_counts": {k: int(domain_tokens[k]) for k in domain_order},
        "domain_doc_counts": {k: int(domain_docs[k]) for k in domain_order},
        "lang_share": {k: round(lang_tokens[k] / total_tokens, 6) for k in lang_order},
        "lang_doc_share": {k: round(lang_docs[k] / n_docs, 6) for k in lang_order},
        "lang_source": "explicit record labels if present, otherwise detect_lang(text)",
        "quality_flags": {
            "empty_docs": empty,
            "too_short_lt5_tokens": too_short,
            "too_short_rate": round(too_short / n_docs, 6),
        },
    }


__all__ = ["build_profile", "detect_lang", "summarize_lang"]