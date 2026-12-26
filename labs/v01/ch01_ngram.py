"""1.1 语言模型 Lab：字符级 n-gram、平滑/回退、神经 LM 对照与 PPL 曲线。

运行：python -m labs.v01.ch01_ngram
输出：outputs/v01/ch01.json，plots/v01_ch01_ngram_ppl.svg
CPU 预算：≤ 10 分钟（实测见 JSON runtime_sec）。
"""

from __future__ import annotations

import math
import random
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from torch import nn

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
BOS = "<s>"
BACKOFF_DISCOUNT = 0.75


def build_synthetic_corpus(n_sentences: int = 360, seed: int = SEED) -> list[str]:
    """内置合成短句语料：模板化、可学习、无需下载。"""
    rng = random.Random(seed)
    subjects = ["the cat", "the fox", "a bird", "the moon", "the star", "a robot"]
    verbs = ["sees", "likes", "follows", "finds", "watches"]
    objects = ["the moon", "a star", "the fox", "a red ball", "the blue sea", "the little cat"]
    places = ["in the garden", "by the river", "under the tree", "at night", "in the sky"]
    sentences = []
    for _ in range(n_sentences):
        if rng.random() < 0.35:
            s = f"{rng.choice(subjects)} {rng.choice(verbs)} {rng.choice(objects)}."
        else:
            s = f"{rng.choice(subjects)} {rng.choice(verbs)} {rng.choice(objects)} {rng.choice(places)}."
        sentences.append(s.lower())
    return sentences


@dataclass
class NGramModel:
    """字符级 n-gram 计数表容器。tables[k] 的键是长度 k-1 的上下文。"""

    n: int
    tables: dict[int, dict[tuple[str, ...], Counter]] = field(default_factory=dict)
    vocab: list[str] = field(default_factory=list)
    bos: str = BOS
    kind: str = "additive"   # additive | backoff
    alpha: float = 1.0
    discount: float = BACKOFF_DISCOUNT

    @property
    def vocab_size(self) -> int:
        return len(self.vocab)


def build_ngram_counts(text: str, n: int, bos: str = BOS) -> NGramModel:
    """统计 1..n 阶字符 n-gram 计数；序列前补 n-1 个 `<s>` 以统一首字符预测。"""
    if not isinstance(text, str) or text == "":
        raise ValueError("text 必须是非空字符串")
    if not isinstance(n, int) or n < 1:
        raise ValueError("n 必须是 >=1 的整数")
    vocab = sorted(set(text))
    tables: dict[int, dict[tuple[str, ...], Counter]] = {k: defaultdict(Counter) for k in range(1, n + 1)}
    padded = [bos] * (n - 1) + list(text)
    for k in range(1, n + 1):
        for t in range(len(text)):
            context = tuple(padded[t:t + k - 1])
            tables[k][context][text[t]] += 1
    return NGramModel(n=n, tables=tables, vocab=vocab, bos=bos)


def _normalise_context(model: NGramModel, context: Sequence[str] | str) -> tuple[str, ...]:
    ctx = tuple(context) if not isinstance(context, str) else tuple(context)
    width = model.n - 1
    if len(ctx) > width:
        ctx = ctx[-width:] if width > 0 else ()
    elif len(ctx) < width:
        ctx = (model.bos,) * (width - len(ctx)) + ctx
    return ctx if width > 0 else ()


def _backoff_prob(
    counts: NGramModel,
    context: tuple[str, ...],
    w: str,
    order: int,
    alpha: float,
    discount: float,
) -> float:
    """归一化绝对折扣回退：未见 w 时把剩余概率质量交给低一阶分布。"""
    if order == 1:
        row = counts.tables[1].get((), {})
        total = sum(row.values())
        V = counts.vocab_size
        base_n = V + 1  # 词表外字符占一个平滑桶，保证留出集出现新字符时仍有正概率
        if w in row:
            return (row[w] + alpha) / (total + alpha * base_n)
        if w in counts.vocab:
            return alpha / (total + alpha * base_n)
        return alpha / (total + alpha * base_n)

    ctx = context[-(order - 1):]
    if len(ctx) < order - 1:
        ctx = (counts.bos,) * (order - 1 - len(ctx)) + ctx
    row = counts.tables[order].get(ctx, {})
    total = sum(row.values())
    if total == 0:
        return _backoff_prob(counts, ctx[1:], w, order - 1, alpha, discount)

    c = row.get(w, 0)
    if c > 0:
        return max(c - discount, 0.0) / total
    kept = sum(max(v - discount, 0.0) for v in row.values())
    leftover = max(0.0, 1.0 - kept / total)
    return leftover * _backoff_prob(counts, ctx[1:], w, order - 1, alpha, discount)


def smoothed_prob(
    counts: NGramModel,
    context: Sequence[str] | str,
    w: str,
    kind: str = "additive",
    alpha: float = 1.0,
) -> float:
    """计算 P(context→w)。

    kind="additive": 加性平滑 (c+α)/(c_ctx+αV)，任何上下文都有正概率。
    kind="backoff": 归一化绝对折扣回退（absolute-discount backoff）——上下文内
    见过的词用 max(c-d,0)/c_ctx，未见词用剩余概率质量乘低一阶概率；unigram
    用加性平滑并给词表外字符留一个平滑桶。它是 Katz 回退的教学简化版，
    概率和严格为 1（在 V+1 个桶上）。
    """
    if alpha <= 0:
        raise ValueError("alpha 必须 > 0")
    if not isinstance(counts, NGramModel):
        raise TypeError("counts 必须是 build_ngram_counts 返回的 NGramModel")

    if kind == "additive":
        ctx = tuple(context) if not isinstance(context, str) else tuple(context)
        width = counts.n - 1
        if len(ctx) > width:
            ctx = ctx[-width:] if width > 0 else ()
        elif len(ctx) < width:
            ctx = (counts.bos,) * (width - len(ctx)) + ctx
        table = counts.tables[counts.n]
        row = table.get(ctx, {})
        total = sum(row.values())
        V = counts.vocab_size
        return float((row.get(w, 0) + alpha) / (total + alpha * V))

    if kind == "backoff":
        raw = tuple(context) if not isinstance(context, str) else tuple(context)
        if len(raw) > counts.n - 1:
            raw = raw[-(counts.n - 1):] if counts.n > 1 else ()
        return float(_backoff_prob(counts, raw, w, counts.n, alpha, counts.discount))

    raise ValueError(f"未知平滑方式: {kind!r}（支持 additive / backoff）")

def compute_ppl(model: NGramModel, text: str) -> float:
    """在 text 上计算字符级困惑度 PPL = exp(平均负对数似然)。"""
    if not text:
        raise ValueError("text 不能为空")
    padded = [model.bos] * (model.n - 1) + list(text)
    nll = 0.0
    for t in range(len(text)):
        context = tuple(padded[t:t + model.n - 1]) if model.n > 1 else ()
        w = text[t]
        p = smoothed_prob(model, context, w, kind=model.kind, alpha=model.alpha)
        nll -= math.log(max(p, 1e-300))
    return float(math.exp(nll / len(text)))


def zero_context_rate(model: NGramModel, text: str) -> float:
    """留出集上，完整 n-1 阶上下文在训练计数中从未出现的比例。"""
    if model.n == 1:
        return 0.0
    padded = [model.bos] * (model.n - 1) + list(text)
    unseen = 0
    table = model.tables[model.n]
    for t in range(len(text)):
        ctx = tuple(padded[t:t + model.n - 1])
        if sum(table.get(ctx, {}).values()) == 0:
            unseen += 1
    return float(unseen / len(text))


def ngram_pairs(text: str, context_len: int, bos: str = BOS) -> list[tuple[tuple[str, ...], str]]:
    padded = [bos] * context_len + list(text)
    return [(tuple(padded[t:t + context_len]), text[t]) for t in range(len(text))]


class CharMLP(nn.Module):
    """字符级小神经 LM：3 字符上下文嵌入 → tanh 隐层 → 下一字符 logits。"""

    def __init__(self, vocab_size: int, context_len: int = 3, emb_dim: int = 16, hidden: int = 64):
        super().__init__()
        self.context_len = context_len
        self.emb = nn.Embedding(vocab_size, emb_dim)
        self.fc1 = nn.Linear(context_len * emb_dim, hidden)
        self.fc2 = nn.Linear(hidden, vocab_size)

    def forward(self, context_ids: torch.Tensor) -> torch.Tensor:
        x = self.emb(context_ids).reshape(context_ids.shape[0], -1)
        return self.fc2(torch.tanh(self.fc1(x)))


def train_neural_lm(train_text: str, valid_text: str, steps: int = 500, seed: int = SEED) -> dict:
    torch.manual_seed(seed)
    random.seed(seed)
    vocab = sorted(set(train_text))
    stoi = {c: i for i, c in enumerate(vocab)}
    context_len = 3

    def to_xy(text: str):
        pairs = ngram_pairs(text, context_len, bos=BOS)
        x = [[stoi.get(ch, 0) for ch in ctx] for ctx, _ in pairs]
        y = [stoi.get(w, 0) for _, w in pairs]
        return torch.tensor(x, dtype=torch.long), torch.tensor(y, dtype=torch.long)

    x_tr, y_tr = to_xy(train_text)
    x_va, y_va = to_xy(valid_text)
    model = CharMLP(len(vocab), context_len=context_len)
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    gen = torch.Generator().manual_seed(seed)
    batch = 128
    for _ in range(steps):
        idx = torch.randint(0, x_tr.shape[0], (batch,), generator=gen)
        logits = model(x_tr[idx])
        loss = nn.functional.cross_entropy(logits, y_tr[idx])
        opt.zero_grad()
        loss.backward()
        opt.step()

    def eval_ppl(x: torch.Tensor, y: torch.Tensor) -> float:
        model.eval()
        with torch.no_grad():
            loss = nn.functional.cross_entropy(model(x), y).item()
        return float(math.exp(loss))

    return {
        "valid_ppl": eval_ppl(x_va, y_va),
        "train_ppl": eval_ppl(x_tr, y_tr),
        "params": int(sum(p.numel() for p in model.parameters())),
        "steps": steps,
        "context_len": context_len,
    }


def _plot(results: dict, neural: dict, size_curve: dict, path: Path) -> None:
    ns = sorted(int(k) for k in results)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))

    ax = axes[0]
    ax.plot(ns, [results[str(n)]["valid_ppl_additive"] for n in ns], marker="o", label="additive (valid)")
    ax.plot(ns, [results[str(n)]["valid_ppl_backoff"] for n in ns], marker="s", label="backoff (valid)")
    ax.plot(ns, [results[str(n)]["train_ppl_additive"] for n in ns], marker="o", linestyle="--", alpha=0.65, label="additive (train)")
    ax.axhline(neural["valid_ppl"], color="C3", linestyle=":", label="neural MLP (valid)")
    ax.set_xticks(ns)
    ax.set_xlabel("n-gram order n")
    ax.set_ylabel("perplexity (PPL)")
    ax.set_title("PPL vs. n")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[1]
    fracs = size_curve["fractions"]
    for n in ("2", "3"):
        ax.plot(fracs, size_curve["valid_ppl_additive"][n], marker="o", label=f"{n}-gram additive")
    ax.set_xlabel("fraction of training corpus")
    ax.set_ylabel("valid PPL")
    ax.set_title("PPL vs. training size")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> dict:
    t0 = time.perf_counter()
    sentences = build_synthetic_corpus()
    split = int(0.8 * len(sentences))
    train_text = "\n".join(sentences[:split])
    valid_text = "\n".join(sentences[split:])

    results: dict[str, dict] = {}
    for n in range(1, 9):
        model = build_ngram_counts(train_text, n)
        model.kind = "additive"
        tr_add = compute_ppl(model, train_text)
        va_add = compute_ppl(model, valid_text)
        model.kind = "backoff"
        tr_bo = compute_ppl(model, train_text)
        va_bo = compute_ppl(model, valid_text)
        results[str(n)] = {
            "train_ppl_additive": tr_add,
            "valid_ppl_additive": va_add,
            "train_ppl_backoff": tr_bo,
            "valid_ppl_backoff": va_bo,
            "zero_prob_context_rate": zero_context_rate(model, valid_text),
            "num_full_contexts": len(model.tables[n]),
        }

    neural = train_neural_lm(train_text, valid_text)

    # 训练语料量扫描：固定 2-gram / 3-gram 加性平滑，取训练文本前缀。
    fractions = [0.25, 0.5, 0.75, 1.0]
    size_curve = {"fractions": fractions, "valid_ppl_additive": {"2": [], "3": []}}
    for frac in fractions:
        cut = max(50, int(len(train_text) * frac))
        sub = train_text[:cut]
        for n in (2, 3):
            m = build_ngram_counts(sub, n)
            m.kind = "additive"
            size_curve["valid_ppl_additive"][str(n)].append(compute_ppl(m, valid_text))

    best_n = min(range(1, 9), key=lambda k: results[str(k)]["valid_ppl_additive"])
    plot_path = ROOT / "plots" / "v01_ch01_ngram_ppl.svg"
    plot_path.parent.mkdir(exist_ok=True)
    _plot(results, neural, size_curve, plot_path)

    runtime = time.perf_counter() - t0
    assertions = [
        {"name": "all_ppl_finite_positive",
         "expected": "finite and >0",
         "actual": all(math.isfinite(v[k]) and v[k] > 0 for v in results.values() for k in v if "ppl" in k),
         "passed": all(math.isfinite(v[k]) and v[k] > 0 for v in results.values() for k in v if "ppl" in k)},
        {"name": "valid_ppl_trigram_lt_unigram",
         "expected": "<",
         "actual": [results["3"]["valid_ppl_additive"], results["1"]["valid_ppl_additive"]],
         "passed": results["3"]["valid_ppl_additive"] < results["1"]["valid_ppl_additive"]},
        {"name": "backoff_ppl_finite",
         "expected": "finite",
         "actual": all(math.isfinite(v["valid_ppl_backoff"]) for v in results.values()),
         "passed": all(math.isfinite(v["valid_ppl_backoff"]) for v in results.values())},
        {"name": "neural_lm_ppl_better_than_unigram",
         "expected": "<",
         "actual": [neural["valid_ppl"], results["1"]["valid_ppl_additive"]],
         "passed": neural["valid_ppl"] < results["1"]["valid_ppl_additive"]},
        {"name": "more_data_lowers_3gram_ppl",
         "expected": "last <= first",
         "actual": [size_curve["valid_ppl_additive"]["3"][0], size_curve["valid_ppl_additive"]["3"][-1]],
         "passed": size_curve["valid_ppl_additive"]["3"][-1] <= size_curve["valid_ppl_additive"]["3"][0]},
    ]
    result = {
        "chapter": "1.1",
        "seed": SEED,
        "config": {
            "n_sentences": len(sentences), "train_sentences": split, "valid_sentences": len(sentences) - split,
            "max_n": 8, "smoothing_alpha": 1.0, "backoff_discount": BACKOFF_DISCOUNT,
            "neural_context_len": neural["context_len"], "neural_steps": neural["steps"],
            "size_fractions": fractions,
        },
        "metrics": {
            "corpus": {
                "n_train_chars": len(train_text),
                "n_valid_chars": len(valid_text),
                "vocab_size": len(set(train_text)),
                "n_sentences": len(sentences),
            },
            "ngram": results,
            "best_valid_ngram": {"n": best_n, "ppl": results[str(best_n)]["valid_ppl_additive"]},
            "neural_lm": neural,
            "size_curve": size_curve,
            "boundary_note": "合成模板语料上的字符级 toy 对照；backoff 采用归一化绝对折扣回退（Katz 的教学简化版）；PPL 只用于同语料内相对比较，不可跨语料/词表直接比较。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(plot_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v01/ch01.json", result)
    print(f"[1.1] wrote outputs/v01/ch01.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()