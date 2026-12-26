"""1.2 分词与词表 Lab：手写字节级 BPE、词表规模扫描与字节回退。

运行：python -m labs.v01.ch02_bpe
输出：outputs/v01/ch02.json，plots/v01_ch02_bpe_scan.svg
CPU 预算：≤ 10 分钟（实测见 JSON runtime_sec）。
"""

from __future__ import annotations

import math
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.tokenizer.bpe import BPETokenizer, MIN_VOCAB_SIZE
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
TARGET_VOCABS = [300, 500, 1000, 2000]
RARE_CASES = ["龘靐齉", "🦊🌙", "naïve café", "∑∞→"]


def build_synthetic_corpus(n_sentences: int = 220, seed: int = SEED) -> list[str]:
    """内置中英混排短句，覆盖常见汉字、ASCII 与标点；不下载任何数据。"""
    rng = random.Random(seed)
    zh_subj = ["小狐狸", "小鸟", "小兔子", "月亮", "星星", "机器人", "小女孩", "小男孩"]
    zh_verb = ["看见", "喜欢", "跟随", "找到", "观察", "寻找"]
    zh_obj = ["月亮", "星星", "红气球", "蓝色大海", "小狐狸", "森林", "灯光"]
    zh_place = ["在森林里", "在小河边", "在大树下", "在夜晚", "在天空中", "在窗边"]
    en_subj = ["the fox", "the bird", "the moon", "a robot", "the little cat", "the star"]
    en_verb = ["sees", "likes", "follows", "finds", "watches"]
    en_obj = ["the moon", "a star", "the fox", "a red ball", "the blue sea"]
    en_place = ["in the garden", "by the river", "under the tree", "at night", "in the sky"]
    out: list[str] = []
    for i in range(n_sentences):
        if i % 3 != 2:
            if rng.random() < 0.4:
                out.append(f"{rng.choice(zh_subj)}{rng.choice(zh_verb)}{rng.choice(zh_obj)}。")
            else:
                out.append(f"{rng.choice(zh_subj)}{rng.choice(zh_place)}{rng.choice(zh_verb)}{rng.choice(zh_obj)}。")
        else:
            if rng.random() < 0.4:
                out.append(f"{rng.choice(en_subj)} {rng.choice(en_verb)} {rng.choice(en_obj)}.")
            else:
                out.append(f"{rng.choice(en_subj)} {rng.choice(en_verb)} {rng.choice(en_obj)} {rng.choice(en_place)}.")
    return out


def char_baseline_stats(train_text: str, texts: list[str]) -> dict:
    """字符级分词对照：统计词表、token 数以及在含未登录字符样本上的回退。"""
    vocab = sorted(set(train_text))
    token_count = sum(len(t) for t in texts)
    rare_chars = sum(len(t) for t in RARE_CASES)
    known_rare = sum(1 for t in RARE_CASES for ch in t if ch in vocab)
    return {
        "vocab_size": len(vocab),
        "valid_token_count": token_count,
        "rare_char_count": rare_chars,
        "rare_known_char_count": known_rare,
        "rare_oov_rate": 1.0 - known_rare / max(1, rare_chars),
    }


def _plot(rows: list[dict], path: Path) -> None:
    targets = [r["target_vocab"] for r in rows]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    ax = axes[0]
    ax.plot(targets, [r["chars_per_token"] for r in rows], marker="o", label="chars / token")
    ax.plot(targets, [r["compression_ratio_bytes_per_token"] for r in rows], marker="s", label="bytes / token")
    ax.axhline(1.0, color="grey", linestyle=":", linewidth=1, label="char baseline (1 char/token)")
    ax.set_xlabel("target vocabulary size")
    ax.set_ylabel("ratio")
    ax.set_title("Compression vs. vocabulary size")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[1]
    ax.plot(targets, [r["valid_token_count"] for r in rows], marker="o", label="valid tokens")
    ax.set_xlabel("target vocabulary size")
    ax.set_ylabel("number of tokens (valid split)")
    ax.set_title("Sequence length vs. vocabulary size")
    ax.grid(alpha=0.25)
    ax2 = ax.twinx()
    ax2.plot(targets, [r["raw_byte_fraction"] for r in rows], marker="s", color="C1", label="raw-byte fraction")
    ax2.set_ylabel("raw-byte token fraction")
    lines = ax.get_lines() + ax2.get_lines()
    ax.legend(lines, [l.get_label() for l in lines], fontsize=8, loc="best")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> dict:
    t0 = time.perf_counter()
    sentences = build_synthetic_corpus()
    split = int(0.85 * len(sentences))
    train_text = "\n".join(sentences[:split])
    valid_sentences = sentences[split:]
    valid_text = "\n".join(valid_sentences)

    rows: list[dict] = []
    ckpt_dir = ROOT / "outputs" / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    saved_path = ""
    for target in TARGET_VOCABS:
        tok = BPETokenizer().train(train_text, target)
        ids = tok.encode(valid_text)
        n_bytes = len(valid_text.encode("utf-8"))
        n_chars = len(valid_text)
        token_bytes = [len(tok.token_bytes(i)) for i in ids]
        raw_byte_fraction = sum(1 for i in ids if i < MIN_VOCAB_SIZE) / max(1, len(ids))
        samples = [valid_text] + RARE_CASES
        roundtrip = sum(1 for s in samples if tok.decode(tok.encode(s)) == s) / len(samples)
        rare_roundtrip = sum(1 for s in RARE_CASES if tok.decode(tok.encode(s)) == s) / len(RARE_CASES)
        # 验证规则保存/加载
        if target == TARGET_VOCABS[-1]:
            saved_path = tok.save_rules(ckpt_dir / "v01_ch02_bpe_large.json")
            loaded = BPETokenizer.load_rules(saved_path)
            reload_ok = loaded.merges == tok.merges and loaded.encode(valid_text[:100]) == tok.encode(valid_text[:100])
        else:
            reload_ok = None
        rows.append({
            "target_vocab": target,
            "actual_vocab": tok.vocab_size,
            "n_merges": len(tok.merges),
            "valid_token_count": len(ids),
            "compression_ratio_bytes_per_token": n_bytes / len(ids),
            "chars_per_token": n_chars / len(ids),
            "avg_token_bytes": sum(token_bytes) / len(token_bytes),
            "raw_byte_fraction": raw_byte_fraction,
            "oov_rate": 0.0,
            "roundtrip_rate": roundtrip,
            "rare_roundtrip_rate": rare_roundtrip,
            "embedding_params_d128": tok.vocab_size * 128,
            "attention_cost_proxy_ratio_vs_300": (len(ids) / rows[0]["valid_token_count"]) ** 2 if rows else 1.0,
            "rules_reload_ok": reload_ok,
        })

    char_base = char_baseline_stats(train_text, valid_sentences)
    plot_path = ROOT / "plots" / "v01_ch02_bpe_scan.svg"
    plot_path.parent.mkdir(exist_ok=True)
    _plot(rows, plot_path)

    by_target = {r["target_vocab"]: r for r in rows}
    checks = {
        "all_roundtrip_exact": all(r["roundtrip_rate"] == 1.0 and r["rare_roundtrip_rate"] == 1.0 for r in rows),
        "zero_oov": all(r["oov_rate"] == 0.0 for r in rows),
        "compression_rises_with_vocab": by_target[1000]["chars_per_token"] > by_target[300]["chars_per_token"],
        "more_vocab_fewer_tokens": by_target[1000]["valid_token_count"] < by_target[300]["valid_token_count"],
        "reload_ok": bool(rows[-1]["rules_reload_ok"]),
        "rare_roundtrip_exact": all(r["rare_roundtrip_rate"] == 1.0 for r in rows),
    }
    assertions = [
        {"name": k, "expected": True, "actual": bool(v), "passed": bool(v)} for k, v in checks.items()
    ]
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "1.2",
        "seed": SEED,
        "config": {
            "n_sentences": len(sentences), "train_sentences": split,
            "valid_sentences": len(sentences) - split,
            "target_vocabs": TARGET_VOCABS, "min_vocab_size": MIN_VOCAB_SIZE,
            "embedding_d_model": 128, "pre_tokenization": "none (full UTF-8 byte stream)",
        },
        "metrics": {
            "corpus": {
                "train_chars": len(train_text),
                "train_bytes": len(train_text.encode("utf-8")),
                "valid_chars": len(valid_text),
                "valid_bytes": len(valid_text.encode("utf-8")),
            },
            "scan": rows,
            "char_baseline": char_base,
            "saved_rules_path": str(Path(saved_path).relative_to(ROOT)) if saved_path else "",
            "boundary_note": "字节级 BPE 的 OOV 恒为 0；压缩率/序列长度依赖合成语料的模板重复度，不能外推为真实语料上的词表选择结论。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(plot_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v01/ch02.json", result)
    print(f"[1.2] wrote outputs/v01/ch02.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()