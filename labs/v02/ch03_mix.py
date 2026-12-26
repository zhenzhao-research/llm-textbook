"""2.3 Lab：配比敏感性小实验（CPU，seed=42）。

运行：python -m labs.v02.ch03_mix
输出：outputs/v02/ch03.json，plots/v02_ch03_mix.svg
CPU 预算：≤ 10 分钟。

数据：内置四领域合成语料各 400 篇；对 4 组文档采样权重各训练一个 2 层、
d=64 的 MiniGPT 80 步，比较四领域验证文本拼接后的 token 加权验证损失与领域内验证损失（非宏平均）。小步数结果只用于
展示配比—损失的方向与波动，不外推到真实预训练规模。
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F

from llmbook.config import GPTConfig
from llmbook.data.mix import allocate_counts, mix_datasets
from llmbook.data.synthetic import DOMAINS, generate_corpus
from llmbook.nn.gpt import MiniGPT
from llmbook.tokenizer import BPETokenizer, EOS_ID
from llmbook.train import Trainer
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_PER_DOMAIN = 400
MIXES = {
    "uniform": {"story": 0.25, "code": 0.25, "dialogue": 0.25, "encyclopedia": 0.25},
    "story_heavy": {"story": 0.55, "code": 0.15, "dialogue": 0.15, "encyclopedia": 0.15},
    "code_heavy": {"story": 0.15, "code": 0.55, "dialogue": 0.15, "encyclopedia": 0.15},
    "dialogue_heavy": {"story": 0.15, "code": 0.15, "dialogue": 0.55, "encyclopedia": 0.15},
}
SEQ_LEN = 48
BATCH_SIZE = 8
STEPS = 80
TRAIN_DOCS = 600
VALID_DOCS_PER_DOMAIN = 20
TOKENIZER_VOCAB = 420


def eval_tokens(model: MiniGPT, tokens: torch.Tensor, seq_len: int = SEQ_LEN) -> float:
    """确定性不重叠窗口的平均 token 交叉熵（nats/token）。"""
    model.eval()
    n = tokens.numel()
    if n <= seq_len + 1:
        raise ValueError("valid tokens 太短")
    total_loss = 0.0
    total_tokens = 0
    with torch.no_grad():
        for start in range(0, n - seq_len - 1, seq_len):
            x = tokens[start:start + seq_len].unsqueeze(0)
            y = tokens[start + 1:start + seq_len + 1].unsqueeze(0)
            logits = model(x)
            total_loss += float(F.cross_entropy(
                logits.reshape(-1, logits.shape[-1]), y.reshape(-1), reduction="sum",
            ).item())
            total_tokens += y.numel()
    return total_loss / total_tokens


def main() -> dict:
    t0 = time.perf_counter()
    counts = {d: N_PER_DOMAIN for d in DOMAINS}
    docs = generate_corpus(sum(counts.values()), seed=SEED, domain_counts=counts)
    domains_texts: dict[str, list[str]] = {d: [] for d in DOMAINS}
    lookup: dict[str, str] = {}
    for doc in docs:
        domains_texts[doc["domain"]].append(doc["text"])
        lookup[doc["text"]] = doc["domain"]

    # 分词器只在均衡抽样的 40 docs/domain 上训练，避免对配比结果产生额外偏置
    tok_train_text = "\n".join(
        text for d in DOMAINS for text in domains_texts[d][::10]
    )
    tokenizer = BPETokenizer()
    tokenizer.train(tok_train_text, vocab_size=TOKENIZER_VOCAB)
    vocab_size = tokenizer.vocab_size

    valid_texts_by_domain = {d: domains_texts[d][:VALID_DOCS_PER_DOMAIN] for d in DOMAINS}
    valid_tokens_by_domain = {
        d: torch.tensor(
            [tid for text in valid_texts_by_domain[d] for tid in (tokenizer.encode(text) + [EOS_ID])],
            dtype=torch.long,
        )
        for d in DOMAINS
    }
    unique_tokens_by_domain = {
        d: int(sum(len(tokenizer.encode(t)) + 1 for t in domains_texts[d]))
        for d in DOMAINS
    }
    valid_concat = torch.cat([valid_tokens_by_domain[d] for d in DOMAINS])
    cfg = GPTConfig(
        n_layer=2, d_model=64, n_head=2, d_ff=128,
        vocab_size=vocab_size, max_seq_len=SEQ_LEN, tie_embeddings=True,
    )

    runs: list[dict] = []
    for mix_name, weights in MIXES.items():
        t_mix = time.perf_counter()
        selected = mix_datasets(domains_texts, weights, n_docs=TRAIN_DOCS, seed=SEED)
        alloc_counts = allocate_counts(weights, TRAIN_DOCS, list(DOMAINS))
        tokens_by_domain = {d: 0 for d in DOMAINS}
        stream: list[int] = []
        for text in selected:
            domain = lookup[text]
            ids = tokenizer.encode(text) + [EOS_ID]
            tokens_by_domain[domain] += len(ids)
            stream.extend(ids)
        stream_tokens = len(stream)
        actual_share = {d: tokens_by_domain[d] / stream_tokens for d in DOMAINS}
        repeat_factor = {
            d: tokens_by_domain[d] / unique_tokens_by_domain[d] for d in DOMAINS
        }

        torch.manual_seed(SEED)
        model = MiniGPT(cfg)
        init_domain = {d: eval_tokens(model, valid_tokens_by_domain[d]) for d in DOMAINS}
        init_total = eval_tokens(model, valid_concat)
        trainer = Trainer(
            model,
            torch.tensor(stream, dtype=torch.long),
            valid_concat,
            seq_len=SEQ_LEN,
            batch_size=BATCH_SIZE,
            lr=3e-3,
            min_lr=3e-4,
            weight_decay=0.01,
            grad_clip=1.0,
            warmup_steps=10,
            total_steps=STEPS,
            seed=SEED,
        )
        train_stats = trainer.train_epoch(max_steps=STEPS)
        total_val = trainer.evaluate()
        domain_loss = {d: eval_tokens(model, valid_tokens_by_domain[d]) for d in DOMAINS}
        runtime_mix = time.perf_counter() - t_mix
        runs.append({
            "name": mix_name,
            "weights": weights,
            "allocated_docs": alloc_counts,
            "actual_tokens_by_domain": tokens_by_domain,
            "stream_tokens": stream_tokens,
            "actual_token_share": actual_share,
            "repeat_factor": repeat_factor,
            "init_val_loss": init_total,
            "init_per_domain_loss": init_domain,
            "train_loss_mean_last_chunk": train_stats["loss"],
            "val_loss": total_val,
            "per_domain_loss": domain_loss,
            "runtime_sec": runtime_mix,
        })

    baseline = runs[0]
    assert baseline["name"] == "uniform"
    code_shift = next(r for r in runs if r["name"] == "code_heavy")
    story_shift = next(r for r in runs if r["name"] == "story_heavy")
    dialogue_shift = next(r for r in runs if r["name"] == "dialogue_heavy")
    total_drop = {r["name"]: r["init_val_loss"] - r["val_loss"] for r in runs}

    # 图：左为实际 token 占比，右为各配比下四领域验证损失
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 3.6))
    x = np.arange(len(DOMAINS))
    width = 0.2
    colors = ["tab:blue", "tab:orange", "tab:green", "tab:red"]
    for k, run in enumerate(runs):
        pts = [run["actual_token_share"][d] for d in DOMAINS]
        axes[0].bar(x + (k - 1.5) * width, pts, width, label=run["name"], color=colors[k])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(DOMAINS, rotation=15)
    axes[0].set_ylim(0, 0.65)
    axes[0].set_title("Actual token share by sampling weights")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=7)
    for k, run in enumerate(runs):
        pts = [run["per_domain_loss"][d] for d in DOMAINS]
        axes[1].plot(x, pts, marker="o", label=run["name"], color=colors[k])
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(DOMAINS, rotation=15)
    axes[1].set_title("Per-domain validation loss after 80 steps")
    axes[1].set_ylabel("CE loss (nats/token)")
    axes[1].grid(alpha=0.3)
    axes[1].legend(fontsize=7)
    fig.suptitle("2.3 synthetic mixture sensitivity (2-layer MiniGPT, CPU)")
    fig.tight_layout()
    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)
    fig_path = plots_dir / "v02_ch03_mix.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {
            "name": "allocation_counts_sum_to_target",
            "expected": "every mix allocates 600 docs summing to target; weights sum to 1",
            "actual": {r["name"]: sum(r["allocated_docs"].values()) for r in runs},
            "passed": all(sum(r["allocated_docs"].values()) == TRAIN_DOCS for r in runs)
            and all(abs(sum(r["weights"].values()) - 1) < 1e-9 for r in runs),
        },
        {
            "name": "weight_shift_reflected_in_token_share",
            "expected": "each heavy mix raises its heavy domain token share above uniform by > 0.1",
            "actual": {
                "story": story_shift["actual_token_share"]["story"] - baseline["actual_token_share"]["story"],
                "code": code_shift["actual_token_share"]["code"] - baseline["actual_token_share"]["code"],
                "dialogue": dialogue_shift["actual_token_share"]["dialogue"] - baseline["actual_token_share"]["dialogue"],
            },
            "passed": all([
                story_shift["actual_token_share"]["story"] > baseline["actual_token_share"]["story"] + 0.10,
                code_shift["actual_token_share"]["code"] > baseline["actual_token_share"]["code"] + 0.10,
                dialogue_shift["actual_token_share"]["dialogue"] > baseline["actual_token_share"]["dialogue"] + 0.10,
            ]),
        },
        {
            "name": "all_mixes_reduce_validation_loss",
            "expected": "every mix lowers concatenated validation loss vs initialization",
            "actual": {r["name"]: r["val_loss"] - r["init_val_loss"] for r in runs},
            "passed": all(r["val_loss"] < r["init_val_loss"] for r in runs),
        },
        {
            "name": "domain_heavy_lowers_own_domain_loss",
            "expected": "code_heavy(code) < uniform(code); story_heavy(story) < uniform(story); dialogue_heavy(dialogue) < uniform(dialogue)",
            "actual": {
                "code": [code_shift["per_domain_loss"]["code"], baseline["per_domain_loss"]["code"]],
                "story": [story_shift["per_domain_loss"]["story"], baseline["per_domain_loss"]["story"]],
                "dialogue": [dialogue_shift["per_domain_loss"]["dialogue"], baseline["per_domain_loss"]["dialogue"]],
            },
            "passed": code_shift["per_domain_loss"]["code"] < baseline["per_domain_loss"]["code"]
            and story_shift["per_domain_loss"]["story"] < baseline["per_domain_loss"]["story"]
            and dialogue_shift["per_domain_loss"]["dialogue"] < baseline["per_domain_loss"]["dialogue"],
        },
        {
            "name": "losses_finite",
            "expected": "all validation and per-domain losses finite",
            "actual": len(runs),
            "passed": all(
                np.isfinite(r["val_loss"]) and all(np.isfinite(v) for v in r["per_domain_loss"].values())
                for r in runs
            ),
        },
        {
            "name": "repeat_factor_consistent_with_stream",
            "expected": "sum(repeat_factor[d]*unique_tokens[d]) == stream_tokens for each mix",
            "actual": max(
                abs(sum(r["repeat_factor"][d] * unique_tokens_by_domain[d] for d in DOMAINS) - r["stream_tokens"])
                for r in runs
            ),
            "passed": all(
                abs(sum(r["repeat_factor"][d] * unique_tokens_by_domain[d] for d in DOMAINS) - r["stream_tokens"]) < 1e-6
                for r in runs
            ),
        },
    ]

    runtime = time.perf_counter() - t0
    result = {
        "chapter": "2.3",
        "lab": "mix",
        "seed": SEED,
        "config": {
            "n_per_domain": N_PER_DOMAIN,
            "train_docs": TRAIN_DOCS,
            "valid_docs_per_domain": VALID_DOCS_PER_DOMAIN,
            "tokenizer_target_vocab": TOKENIZER_VOCAB,
            "tokenizer_actual_vocab": vocab_size,
            "gpt_config": cfg.__dict__,
            "trainer": {
                "seq_len": SEQ_LEN, "batch_size": BATCH_SIZE, "steps": STEPS,
                "lr": 3e-3, "min_lr": 3e-4, "warmup_steps": 10,
                "weight_decay": 0.01, "grad_clip": 1.0, "optimizer": "AdamW(0.9,0.95)",
                "schedule": "linear warmup + cosine decay",
            },
            "mixes": MIXES,
            "unique_tokens_by_domain": unique_tokens_by_domain,
        },
        "metrics": {
            "runs": runs,
            "validation_total_drop": total_drop,
            "boundary_note": "四领域各 400 篇模板合成语料、2 层 d=64 MiniGPT、80 步、单 seed；配比按文档权重采样，因领域长度不同实际 token 占比会偏离权重；小步数 loss 差异包含随机波动，不能外推为真实预训练最优配比。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(fig_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v02/ch03.json", result)
    print(
        f"[2.3] wrote outputs/v02/ch03.json in {runtime:.3f}s; "
        f"all_passed={all(a['passed'] for a in assertions)}; "
        f"val_loss={ {r['name']: round(r['val_loss'], 4) for r in runs} }"
    )
    return result


if __name__ == "__main__":
    main()