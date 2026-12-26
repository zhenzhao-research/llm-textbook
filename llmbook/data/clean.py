"""2.2 规则清洗与 PII 占位：纯 Python 实现，可在 CPU 上复现。"""

from __future__ import annotations

import re
from collections import Counter

DEFAULT_RULES = {
    "min_chars": 40,
    "min_words": 6,
    "max_symbol_ratio": 0.35,
    "max_digit_ratio": 0.40,
    "max_repeated_line_ratio": 0.50,
}

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d{9}(?!\d)")
_ID_RE = re.compile(r"(?<![0-9A-Za-z])\d{17}[\dXx](?![0-9A-Za-z])")
_WORD_RE = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]")


def _symbols(text: str) -> int:
    return sum(1 for ch in text if not (ch.isalnum() or ch.isspace() or "\u4e00" <= ch <= "\u9fff"))


def _repeat_line_ratio(text: str) -> float:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) <= 1:
        return 0.0
    return 1.0 - len(set(lines)) / len(lines)


def heuristic_filter(texts: list[str], rules: dict | None = None) -> list[bool]:
    """返回与输入等长的 keep 布尔列表（True=保留）。

    规则：非空、最小字符/词数、符号占比、数字占比、重复行比例。默认阈值面向
    网页/故事/对话等自然文本；代码和短对话可能被误伤，章内会讨论这一边界。
    """
    cfg = dict(DEFAULT_RULES)
    if rules:
        cfg.update({k: v for k, v in rules.items() if k in cfg})
    out: list[bool] = []
    for text in texts:
        if not isinstance(text, str) or not text.strip():
            out.append(False)
            continue
        stripped = text.strip()
        n_chars = len(stripped)
        n_words = len(_WORD_RE.findall(stripped))
        symbol_ratio = _symbols(stripped) / max(1, n_chars)
        digit_ratio = sum(ch.isdigit() for ch in stripped) / max(1, n_chars)
        repeat_ratio = _repeat_line_ratio(stripped)
        keep = (
            n_chars >= cfg["min_chars"]
            and n_words >= cfg["min_words"]
            and symbol_ratio <= cfg["max_symbol_ratio"]
            and digit_ratio <= cfg["max_digit_ratio"]
            and repeat_ratio <= cfg["max_repeated_line_ratio"]
        )
        out.append(bool(keep))
    return out


def filter_reason(text: str, rules: dict | None = None) -> str | None:
    """返回第一条触发的删除原因；保留时返回 None。"""
    cfg = dict(DEFAULT_RULES)
    if rules:
        cfg.update({k: v for k, v in rules.items() if k in cfg})
    if not isinstance(text, str) or not text.strip():
        return "empty"
    stripped = text.strip()
    n_chars = len(stripped)
    n_words = len(_WORD_RE.findall(stripped))
    if n_chars < cfg["min_chars"]:
        return "too_short"
    if n_words < cfg["min_words"]:
        return "too_few_words"
    if _symbols(stripped) / max(1, n_chars) > cfg["max_symbol_ratio"]:
        return "high_symbol_ratio"
    if sum(ch.isdigit() for ch in stripped) / max(1, n_chars) > cfg["max_digit_ratio"]:
        return "high_digit_ratio"
    if _repeat_line_ratio(stripped) > cfg["max_repeated_line_ratio"]:
        return "repeated_lines"
    return None


def find_pii(text: str) -> dict[str, int]:
    """统计三类 PII 命中次数；只做模式检测，不能当作完整脱敏合规方案。"""
    return {
        "email": len(_EMAIL_RE.findall(text)),
        "phone": len(_PHONE_RE.findall(text)),
        "id": len(_ID_RE.findall(text)),
    }


def mask_pii(text: str) -> str:
    """把邮箱、中国大陆手机号、18 位身份证号替换为固定占位符。"""
    text = _EMAIL_RE.sub("<EMAIL>", text)
    text = _ID_RE.sub("<ID>", text)
    text = _PHONE_RE.sub("<PHONE>", text)
    return text


def flag_contamination(
    train: list[str],
    bench: list[str],
    threshold: float = 0.5,
    n: int = 8,
) -> list[bool]:
    """基准污染标记：返回与 train 等长的 bool（True=疑似污染）。

    对每条基准样例取字符 n-gram 集合，计算其被训练文档覆盖的比例
    `|G(bench) ∩ G(doc)| / |G(bench)|`，达到阈值即标记。这里检测的是字符串
    重叠，不能覆盖语义改写型污染（见章内“软污染”边界）。
    """
    if not 0 < threshold <= 1:
        raise ValueError("threshold 必须在 (0,1] 内")
    if n < 1:
        raise ValueError("n 必须 >=1")
    bench_sets = []
    for b in bench:
        norm = " ".join(b.lower().split())
        shingles = {norm[i:i + n] for i in range(max(1, len(norm) - n + 1))}
        bench_sets.append(shingles)
    flags: list[bool] = []
    for doc in train:
        norm = " ".join(doc.lower().split())
        dshingles = {norm[i:i + n] for i in range(max(1, len(norm) - n + 1))}
        flagged = False
        for bset in bench_sets:
            if not bset:
                continue
            covered = len(bset & dshingles) / len(bset)
            if covered >= threshold:
                flagged = True
                break
        flags.append(flagged)
    return flags


def contamination_score(train_doc: str, bench_item: str, n: int = 8) -> float:
    """单篇训练文档对单条基准样例的字符 n-gram 覆盖率。"""
    a = " ".join(bench_item.lower().split())
    b = " ".join(train_doc.lower().split())
    aset = {a[i:i + n] for i in range(max(1, len(a) - n + 1))}
    bset = {b[i:i + n] for i in range(max(1, len(b) - n + 1))}
    return len(aset & bset) / max(1, len(aset))


__all__ = [
    "DEFAULT_RULES", "contamination_score", "filter_reason", "find_pii",
    "flag_contamination", "heuristic_filter", "mask_pii",
]