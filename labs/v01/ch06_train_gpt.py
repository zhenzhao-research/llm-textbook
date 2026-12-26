"""1.6 从零训练 GPT Lab：BPE 数据 → MiniGPT → Trainer → checkpoint → 裸采样。

运行：python -m labs.v01.ch06_train_gpt
输出：outputs/v01/ch06.json，plots/v01_ch06_training_curve.svg，
      outputs/checkpoints/v01_ch06_minigpt.pt，outputs/checkpoints/v01_ch06_tokenizer.json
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
import torch

from llmbook.config import GPTConfig, param_count
from llmbook.inference.sampling import greedy_decode, next_token_logits, sequence_logprob, top_k_sample
from llmbook.nn.gpt import MiniGPT
from llmbook.tokenizer import BPETokenizer, EOS_ID
from llmbook.train import Trainer
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
VOCAB_TARGET = 1000


def build_story_corpus(n_sentences: int = 600, seed: int = SEED) -> list[str]:
    """内置合成童话短句语料：高频模板 + 可组合词表，无需外部下载。"""
    rng = random.Random(seed)
    subjects = ["lily", "tom", "the fox", "the bird", "the little cat", "a robot",
                "the old turtle", "the yellow bird", "a tiny mouse", "the brave rabbit"]
    verbs = ["sees", "finds", "follows", "likes", "watches", "greets", "helps", "calls"]
    objects = ["the moon", "a star", "the red ball", "the blue river", "a small flower",
               "the old tree", "a golden key", "the silver fish", "a green leaf", "the warm light"]
    places = ["in the garden", "by the river", "under the tree", "at night", "in the forest",
              "near the house", "on the hill", "beside the lake", "in the quiet town"]
    endings = ["and smiles.", "and is happy.", "and sits down.", "and looks up.", "and hums softly."]
    out = []
    for _ in range(n_sentences):
        r = rng.random()
        if r < 0.25:
            out.append(f"{rng.choice(subjects)} {rng.choice(verbs)} {rng.choice(objects)}.")
        elif r < 0.65:
            out.append(f"{rng.choice(subjects)} {rng.choice(verbs)} {rng.choice(objects)} {rng.choice(places)}.")
        else:
            out.append(f"{rng.choice(subjects)} {rng.choice(verbs)} {rng.choice(objects)} {rng.choice(places)} {rng.choice(endings)}")
    return out


def encode_sentences(tok: BPETokenizer, sentences: list[str]) -> torch.Tensor:
    ids: list[int] = []
    for sentence in sentences:
        ids.extend(tok.encode(sentence))
        ids.append(EOS_ID)
    return torch.tensor(ids, dtype=torch.long)


def _sample_decode(
    model: MiniGPT,
    prompt_ids: list[int],
    max_new: int = 28,
    k: int = 8,
    temperature: float = 0.9,
    seed: int = 0,
) -> list[int]:
    gen = torch.Generator().manual_seed(seed)
    seq = list(prompt_ids)
    for _ in range(max_new):
        logits = next_token_logits(model, seq)
        nxt = top_k_sample(logits, k=min(k, logits.numel()), T=temperature, generator=gen)
        seq.append(nxt)
        if nxt == EOS_ID:
            break
    return seq


def _plot(monitor: list[dict], vocab_size: int, path: Path) -> None:
    steps = [m["step"] for m in monitor if m["step"] > 0]
    train = [m["train_loss_chunk"] for m in monitor if m["step"] > 0]
    valid = [m["valid_loss"] for m in monitor if m["step"] > 0]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot(steps, train, marker="o", label="train loss (chunk mean)")
    ax.plot(steps, valid, marker="s", label="valid loss")
    ax.axhline(math.log(vocab_size), color="grey", linestyle=":", label=f"ln(V) = {math.log(vocab_size):.2f}")
    ax.set_xlabel("optimizer step")
    ax.set_ylabel("token cross-entropy (nats)")
    ax.set_title("MiniGPT training curve (CPU, synthetic corpus)")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    random.seed(SEED)

    sentences = build_story_corpus()
    split = int(0.9 * len(sentences))
    train_sentences = sentences[:split]
    valid_sentences = sentences[split:]
    train_text = "\n".join(train_sentences)
    tok = BPETokenizer().train(train_text, VOCAB_TARGET)
    tokenizer_path = ROOT / "outputs/checkpoints/v01_ch06_tokenizer.json"
    tok.save_rules(tokenizer_path)
    train_ids = encode_sentences(tok, train_sentences)
    valid_ids = encode_sentences(tok, valid_sentences)

    cfg = GPTConfig(
        n_layer=4, d_model=128, n_head=4, d_ff=512,
        vocab_size=tok.vocab_size, max_seq_len=64, tie_embeddings=True,
    )
    model = MiniGPT(cfg)
    seq_len, batch_size, total_steps, chunk_steps = 64, 16, 160, 20
    trainer = Trainer(
        model, train_ids, valid_ids, seq_len=seq_len, batch_size=batch_size,
        lr=3e-3, min_lr=3e-4, weight_decay=0.01, grad_clip=1.0,
        warmup_steps=20, total_steps=total_steps, seed=SEED,
    )

    init_valid_loss = trainer.evaluate()
    monitor = [{
        "step": 0, "epoch": 0, "train_loss_chunk": None,
        "valid_loss": init_valid_loss, "valid_ppl": math.exp(init_valid_loss), "lr": trainer.lr,
    }]
    completed = 0
    n_epoch = 0
    while completed < total_steps:
        n_epoch += 1
        steps_this = min(chunk_steps, total_steps - completed)
        out = trainer.train_epoch(max_steps=steps_this)
        completed += steps_this
        valid_loss = trainer.evaluate()
        monitor.append({
            "step": completed, "epoch": n_epoch, "train_loss_chunk": out["loss"],
            "valid_loss": valid_loss, "valid_ppl": math.exp(valid_loss), "lr": out["lr"],
        })

    final_valid_loss = trainer.evaluate()
    final_train_loss = monitor[-1]["train_loss_chunk"]
    ckpt_path = ROOT / "outputs/checkpoints/v01_ch06_minigpt.pt"
    trainer.save_checkpoint(ckpt_path, extra={
        "chapter": "1.6", "vocab_size": tok.vocab_size, "seed": SEED,
        "tokenizer_path": str(tokenizer_path.relative_to(ROOT)),
    })

    # checkpoint 重载后评估应逐位一致
    fresh_model = MiniGPT(cfg)
    fresh_trainer = Trainer(
        fresh_model, train_ids, valid_ids, seq_len=seq_len, batch_size=batch_size,
        lr=3e-3, min_lr=3e-4, weight_decay=0.01, grad_clip=1.0,
        warmup_steps=20, total_steps=total_steps, seed=SEED,
    )
    fresh_trainer.load_checkpoint(ckpt_path)
    reload_eval = fresh_trainer.evaluate()
    reload_diff = abs(reload_eval - final_valid_loss)

    # 固定种子从零重跑 20 步，应与主训练首个 chunk 完全一致
    torch.manual_seed(SEED)
    rerun_model = MiniGPT(cfg)
    rerun_trainer = Trainer(
        rerun_model, train_ids, valid_ids, seq_len=seq_len, batch_size=batch_size,
        lr=3e-3, min_lr=3e-4, weight_decay=0.01, grad_clip=1.0,
        warmup_steps=20, total_steps=total_steps, seed=SEED,
    )
    rerun_loss = rerun_trainer.train_epoch(max_steps=chunk_steps)["loss"]
    repro_diff = abs(rerun_loss - monitor[1]["train_loss_chunk"])

    # 裸采样：仅做流程验证，策略对比留给 1.7
    prompts = ["lily sees", "the fox finds"]
    samples = []
    model.eval()
    for idx, prompt in enumerate(prompts):
        p_ids = tok.encode(prompt)
        greedy_ids = greedy_decode(model, p_ids, max_len=28, eos_id=EOS_ID)
        sample_ids = _sample_decode(model, p_ids, max_new=28, k=8, temperature=0.9, seed=SEED + idx)
        samples.append({
            "prompt": prompt,
            "greedy": {"text": tok.decode(greedy_ids), "n_tokens": len(greedy_ids), "logprob": sequence_logprob(model, greedy_ids, len(p_ids))},
            "top_k": {"text": tok.decode(sample_ids), "n_tokens": len(sample_ids), "logprob": sequence_logprob(model, sample_ids, len(p_ids))},
        })

    plot_path = ROOT / "plots" / "v01_ch06_training_curve.svg"
    plot_path.parent.mkdir(exist_ok=True)
    _plot(monitor, tok.vocab_size, plot_path)

    runtime = time.perf_counter() - t0
    tokens_seen = completed * batch_size * seq_len
    assertions = [
        {"name": "vocab_in_byte_bpe_range", "expected": "260 <= V <= 1000", "actual": tok.vocab_size,
         "passed": 260 <= tok.vocab_size <= VOCAB_TARGET},
        {"name": "final_valid_loss_lt_initial", "expected": "<", "actual": [final_valid_loss, init_valid_loss],
         "passed": final_valid_loss < init_valid_loss},
        {"name": "final_train_loss_lt_first_chunk", "expected": "<", "actual": [final_train_loss, monitor[1]["train_loss_chunk"]],
         "passed": final_train_loss < monitor[1]["train_loss_chunk"]},
        {"name": "losses_finite", "expected": "finite", "actual": [final_train_loss, final_valid_loss],
         "passed": math.isfinite(final_train_loss) and math.isfinite(final_valid_loss)},
        {"name": "checkpoint_reload_exact", "expected": "<1e-7", "actual": reload_diff, "passed": reload_diff < 1e-7},
        {"name": "same_seed_reproducible", "expected": "<1e-6", "actual": repro_diff, "passed": repro_diff < 1e-6},
        {"name": "param_count_matches_formula_plus_norm_gains", "expected": param_count(cfg) + 2 * cfg.d_model * cfg.n_layer,
         "actual": model.num_parameters(), "passed": model.num_parameters() == param_count(cfg) + 2 * cfg.d_model * cfg.n_layer},
        {"name": "samples_nonempty", "expected": "all len > prompt", "actual": all(len(s[style]["text"]) > len(s["prompt"]) and s[style]["n_tokens"] > 0 for s in samples for style in ("greedy", "top_k")),
         "passed": all(len(s[style]["text"]) > len(s["prompt"]) and s[style]["n_tokens"] > 0 for s in samples for style in ("greedy", "top_k"))},
    ]
    result = {
        "chapter": "1.6",
        "seed": SEED,
        "config": {
            "corpus": {"n_sentences": len(sentences), "train_sentences": split, "valid_sentences": len(sentences) - split},
            "tokenizer_target_vocab": VOCAB_TARGET,
            "tokenizer_actual_vocab": tok.vocab_size,
            "gpt_config": {
                "n_layer": cfg.n_layer, "d_model": cfg.d_model, "n_head": cfg.n_head, "d_ff": cfg.d_ff,
                "vocab_size": cfg.vocab_size, "max_seq_len": cfg.max_seq_len, "tie_embeddings": cfg.tie_embeddings,
            },
            "trainer": {
                "seq_len": seq_len, "batch_size": batch_size, "total_steps": total_steps, "chunk_steps": chunk_steps,
                "lr": 3e-3, "min_lr": 3e-4, "warmup_steps": 20, "weight_decay": 0.01, "grad_clip": 1.0,
                "optimizer": "AdamW(beta1=0.9,beta2=0.95)", "schedule": "linear warmup + cosine decay",
            },
        },
        "metrics": {
            "data": {
                "train_chars": len(train_text), "train_tokens": int(train_ids.numel()),
                "valid_tokens": int(valid_ids.numel()), "vocab_size": tok.vocab_size,
                "bpe_merges": len(tok.merges), "vocab_plateau_note": "语料只保留频次>=2的合并，目标1000但实际词表小于1000。",
            },
            "model": {
                "n_params": model.num_parameters(), "param_count_formula": param_count(cfg),
                "param_breakdown": model.parameter_breakdown(),
            },
            "training": {
                "steps_completed": completed,
                "tokens_seen": tokens_seen,
                "initial_valid_loss": init_valid_loss, "initial_valid_ppl": math.exp(init_valid_loss),
                "final_train_loss": final_train_loss, "final_valid_loss": final_valid_loss,
                "final_valid_ppl": math.exp(final_valid_loss),
                "first_chunk_train_loss": monitor[1]["train_loss_chunk"],
                "train_loss_reduction": monitor[1]["train_loss_chunk"] - final_train_loss,
                "valid_loss_reduction": init_valid_loss - final_valid_loss,
                "tokens_per_sec": tokens_seen / max(runtime, 1e-9),
                "monitor": monitor,
            },
            "reproducibility": {
                "checkpoint_reload_eval_abs_diff": reload_diff,
                "same_seed_20step_rerun_abs_diff": repro_diff,
                "scope": "checkpoint 重载后评估；固定 seed 从零重跑前 20 步与主训练首 chunk 对比",
            },
            "samples": samples,
            "files": {
                "checkpoint": str(ckpt_path.relative_to(ROOT)),
                "tokenizer": str(tokenizer_path.relative_to(ROOT)),
            },
            "boundary_note": "这是模板合成语料上的 1.1M 参数级 mini-GPT 训练闭环验证；PPL 和样本质量不能外推到真实语料或通用对话能力。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(plot_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v01/ch06.json", result)
    print(f"[1.6] wrote outputs/v01/ch06.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()