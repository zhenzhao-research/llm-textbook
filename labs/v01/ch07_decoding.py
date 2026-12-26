"""1.7 解码与生成 Lab：复用 1.6 checkpoint，对照贪心/beam/温度/top-k/top-p/重复惩罚。

运行：python -m labs.v01.ch07_decoding
输出：outputs/v01/ch07.json，plots/v01_ch07_strategy_table.svg
CPU 预算：≤ 10 分钟（实测见 JSON runtime_sec）。
缺 checkpoint 时会退回内置字符级小模型，并在 JSON 标注 used_checkpoint=false。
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

from llmbook.config import GPTConfig
from llmbook.inference.sampling import (
    beam_search,
    greedy_decode,
    next_token_logits,
    repetition_penalty,
    sequence_logprob,
    top_k_sample,
    top_p_sample,
)
from llmbook.nn.gpt import MiniGPT
from llmbook.tokenizer import BPETokenizer, EOS_ID
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
PROMPTS = ["lily sees", "the fox finds"]
MAX_NEW = 24
N_STOCHASTIC = 5


class _CharWrapper:
    """fallback 用的最小字符 ↔ id 映射（id 0..3 保留为特殊 token）。"""

    def __init__(self, text: str):
        self.chars = sorted(set(text))
        self.stoi = {c: i + 4 for i, c in enumerate(self.chars)}
        self.itos = {i + 4: c for i, c in enumerate(self.chars)}

    @property
    def vocab_size(self) -> int:
        return len(self.chars) + 4

    def encode(self, text: str) -> list[int]:
        return [self.stoi.get(c, 3) for c in text]

    def decode(self, ids) -> str:
        return "".join(self.itos.get(int(i), "") for i in ids)


def load_or_fallback():
    ckpt = ROOT / "outputs/checkpoints/v01_ch06_minigpt.pt"
    tok_path = ROOT / "outputs/checkpoints/v01_ch06_tokenizer.json"
    if ckpt.exists() and tok_path.exists():
        payload = torch.load(ckpt, map_location="cpu", weights_only=False)
        cfg = payload["config"]
        model = MiniGPT(cfg)
        model.load_state_dict(payload["model_state"])
        model.eval()
        tok = BPETokenizer.load_rules(tok_path)
        return model, tok, True, {"checkpoint": str(ckpt.relative_to(ROOT)), "tokenizer": str(tok_path.relative_to(ROOT))}
    # fallback：随机初始化一个 1 层小模型，只验证解码流程
    text = "lily sees the moon in the garden. the fox finds a red ball under the tree. " * 4
    tok = _CharWrapper(text)
    cfg = GPTConfig(n_layer=1, d_model=32, n_head=2, d_ff=64, vocab_size=tok.vocab_size, max_seq_len=64)
    torch.manual_seed(SEED)
    model = MiniGPT(cfg)
    model.eval()
    return model, tok, False, {"checkpoint": "", "tokenizer": ""}


def _cont_metrics(seq: list[int], prompt_len: int) -> dict:
    cont = [int(x) for x in seq[prompt_len:] if int(x) != EOS_ID]
    n = len(cont)
    if n == 0:
        return {"n_new_no_eos": 0, "distinct_1": 0.0, "distinct_2": 0.0, "repeat_3gram_rate": 0.0}
    d1 = len(set(cont)) / n
    bigrams = list(zip(cont, cont[1:]))
    d2 = len(set(bigrams)) / max(1, len(bigrams)) if bigrams else 1.0
    trigrams = list(zip(cont, cont[1:], cont[2:]))
    rep3 = 1.0 - len(set(trigrams)) / len(trigrams) if trigrams else 0.0
    return {"n_new_no_eos": n, "distinct_1": d1, "distinct_2": d2, "repeat_3gram_rate": rep3}


def _decode(
    model, tok, prompt_ids: list[int], strategy: str, seed: int
) -> tuple[list[int], int]:
    """返回 (完整序列, forward 次数近似)。"""
    calls = 0
    if strategy in ("greedy", "greedy_no_eos", "greedy_rep_1.2_no_eos"):
        seq = list(prompt_ids)
        force_no_eos = strategy.endswith("no_eos")
        use_penalty = strategy.startswith("greedy_rep")
        for _ in range(MAX_NEW):
            logits = next_token_logits(model, seq); calls += 1
            if use_penalty:
                logits = repetition_penalty(logits, seq, 1.2)
            nxt = int(torch.argmax(logits).item())
            seq.append(nxt)
            if not force_no_eos and nxt == EOS_ID:
                break
        return seq, calls
    if strategy == "beam":
        seq = beam_search(model, prompt_ids, max_len=MAX_NEW, beam_size=3, eos_id=EOS_ID)
        # beam 每步扩展 beam_size 条，等价 forward 次数约 beam_size * 生成长度（仅作规模提示）
        calls = 3 * (len(seq) - len(prompt_ids))
        return seq, calls
    gen = torch.Generator().manual_seed(seed)
    seq = list(prompt_ids)
    for _ in range(MAX_NEW):
        logits = next_token_logits(model, seq); calls += 1
        if strategy == "temperature_1.3":
            nxt = top_k_sample(logits, k=logits.numel(), T=1.3, generator=gen)
        elif strategy == "top_k_8":
            nxt = top_k_sample(logits, k=8, T=0.9, generator=gen)
        elif strategy == "top_p_0.9":
            nxt = top_p_sample(logits, p=0.9, T=1.0, generator=gen)
        else:
            raise ValueError(strategy)
        seq.append(nxt)
        if nxt == EOS_ID:
            break
    return seq, calls


def _plot_table(aggregated: list[dict], path: Path) -> None:
    columns = ["strategy", "avg new tok", "EOS rate", "repeat 3-gram ↓", "distinct-2 ↑", "mean logP"]
    rows = []
    for a in aggregated:
        rows.append([
            a["strategy"],
            f"{a['avg_new_tokens']:.2f}",
            f"{a['eos_rate'] * 100:.0f}%",
            f"{a['repeat_3gram_rate_mean']:.2f}",
            f"{a['distinct_2_mean']:.2f}",
            f"{a['mean_logprob_mean']:.2f}",
        ])
    fig, ax = plt.subplots(figsize=(8.2, 0.48 * len(rows) + 1.1))
    ax.axis("off")
    table = ax.table(cellText=rows, colLabels=columns, loc="center", cellLoc="center", colLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1.0, 1.35)
    for (r, c), cell in table.get_celld().items():
        if r == 0:
            cell.set_facecolor("#dbeafe")
            cell.set_text_props(weight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#f8fafc")
        if r in (6, 7):
            cell.set_facecolor("#fef3c7" if r == 6 else "#dcfce7")
            if r == 0:
                pass
    ax.set_title("Decoding strategies (2 prompts; stochastic=5 seeds; rows 6-7 force 24 tokens to test penalty)", pad=12, fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    random.seed(SEED)
    model, tok, used_checkpoint, files = load_or_fallback()
    model.eval()

    strategies = ["greedy", "beam", "temperature_1.3", "top_k_8", "top_p_0.9", "greedy_no_eos", "greedy_rep_1.2_no_eos"]
    samples: list[dict] = []
    aggregated: list[dict] = []

    for strategy in strategies:
        t_strat = time.perf_counter()
        strat_samples = []
        for pi, prompt in enumerate(PROMPTS):
            p_ids = tok.encode(prompt)
            n_runs = N_STOCHASTIC if strategy in ("temperature_1.3", "top_k_8", "top_p_0.9") else 1
            for s in range(n_runs):
                seq, calls = _decode(model, tok, p_ids, strategy, seed=SEED + 17 * pi + s)
                cont_tokens = seq[len(p_ids):]
                n_new = len(cont_tokens)
                metrics = _cont_metrics(seq, len(p_ids))
                lp = sequence_logprob(model, seq, len(p_ids)) if n_new > 0 else 0.0
                item = {
                    "prompt": prompt,
                    "seed": None if n_runs == 1 else SEED + 17 * pi + s,
                    "text": tok.decode(seq),
                    "n_new_tokens": n_new,
                    "ended_with_eos": bool(cont_tokens and cont_tokens[-1] == EOS_ID),
                    "mean_logprob": lp / max(1, n_new),
                    "forward_calls": calls,
                    **metrics,
                }
                strat_samples.append(item)
        elapsed = time.perf_counter() - t_strat
        samples.extend({"strategy": strategy, **x} for x in strat_samples)
        continuations = [[int(t) for t in tok.encode(x["text"])] for x in strat_samples]  # 近似 token 集对照
        # 跨样本 distinct-2 用原始字符串近似（不同策略之间只作方向性参考）
        all_tokens = []
        for x in strat_samples:
            seq = tok.encode(x["text"])
            all_tokens.extend(seq)
        bigrams_all = list(zip(all_tokens, all_tokens[1:]))
        cross_d2 = len(set(bigrams_all)) / max(1, len(bigrams_all)) if bigrams_all else 0.0
        aggregated.append({
            "strategy": strategy,
            "n_samples": len(strat_samples),
            "avg_new_tokens": sum(x["n_new_tokens"] for x in strat_samples) / len(strat_samples),
            "eos_rate": sum(1 for x in strat_samples if x["ended_with_eos"]) / len(strat_samples),
            "repeat_3gram_rate_mean": sum(x["repeat_3gram_rate"] for x in strat_samples) / len(strat_samples),
            "distinct_1_mean": sum(x["distinct_1"] for x in strat_samples) / len(strat_samples),
            "distinct_2_mean": sum(x["distinct_2"] for x in strat_samples) / len(strat_samples),
            "mean_logprob_mean": sum(x["mean_logprob"] for x in strat_samples) / len(strat_samples),
            "avg_forward_calls": sum(x["forward_calls"] for x in strat_samples) / len(strat_samples),
            "elapsed_ms_total": elapsed * 1000.0,
            "cross_sample_distinct_2": cross_d2,
            "unique_continuations": len({x["text"] for x in strat_samples}),
            "examples": [x["text"] for x in strat_samples[:3]],
        })

    # 贪心确定性：同 prompt 连续生成两次应完全相同
    p0 = tok.encode(PROMPTS[0])
    g1 = greedy_decode(model, p0, max_len=MAX_NEW, eos_id=EOS_ID)
    g2 = greedy_decode(model, p0, max_len=MAX_NEW, eos_id=EOS_ID)
    greedy_deterministic = g1 == g2

    plot_path = ROOT / "plots" / "v01_ch07_strategy_table.svg"
    plot_path.parent.mkdir(exist_ok=True)
    _plot_table(aggregated, plot_path)

    by_st = {a["strategy"]: a for a in aggregated}
    rep_on = by_st["greedy_rep_1.2_no_eos"]["repeat_3gram_rate_mean"]
    rep_off = by_st["greedy_no_eos"]["repeat_3gram_rate_mean"]
    runtime = time.perf_counter() - t0
    assertions = [
        {"name": "used_checkpoint", "expected": True, "actual": used_checkpoint, "passed": bool(used_checkpoint)},
        {"name": "all_strategies_present", "expected": len(strategies), "actual": len(aggregated),
         "passed": len(aggregated) == len(strategies)},
        {"name": "greedy_deterministic", "expected": True, "actual": greedy_deterministic, "passed": greedy_deterministic},
        {"name": "all_samples_nonempty", "expected": True,
         "actual": all(x["n_new_tokens"] > 0 for x in samples), "passed": all(x["n_new_tokens"] > 0 for x in samples)},
        {"name": "all_mean_logprob_finite", "expected": True,
         "actual": all(math.isfinite(x["mean_logprob"]) for x in samples),
         "passed": all(math.isfinite(x["mean_logprob"]) for x in samples)},
        {"name": "stochastic_strategies_have_multiple_runs", "expected": N_STOCHASTIC,
         "actual": by_st["top_k_8"]["n_samples"] // len(PROMPTS),
         "passed": by_st["top_k_8"]["n_samples"] == len(PROMPTS) * N_STOCHASTIC},
        {"name": "repetition_penalty_reduces_repeat_3gram", "expected": "rep_on < rep_off",
         "actual": [rep_on, rep_off], "passed": rep_on < rep_off},
        {"name": "metrics_in_unit_interval", "expected": True,
         "actual": all(0.0 <= x["repeat_3gram_rate"] <= 1.0 and 0.0 <= x["distinct_1"] <= 1.0 for x in samples),
         "passed": all(0.0 <= x["repeat_3gram_rate"] <= 1.0 and 0.0 <= x["distinct_1"] <= 1.0 for x in samples)},
    ]
    result = {
        "chapter": "1.7",
        "seed": SEED,
        "config": {
            "prompts": PROMPTS, "max_new_tokens": MAX_NEW, "n_stochastic_seeds": N_STOCHASTIC,
            "strategies": strategies, "beam_size": 3, "top_k": 8, "top_p": 0.9,
            "temperature_high": 1.3, "repetition_penalty": 1.2,
            "used_checkpoint": used_checkpoint,
            "repeat_3gram_definition": "1 - unique_trigrams / total_trigrams of continuation (EOS excluded); 0 when <3 tokens",
        },
        "metrics": {
            "assets": files,
            "aggregated": aggregated,
            "samples": samples,
            "repetition_penalty_probe": {
                "note": "强制不因 EOS 停止并生成 24 个新 token，以暴露重复惩罚对重复 3-gram 的影响；其余策略遵循 EOS。",
                "repeat_3gram_no_penalty": rep_off,
                "repeat_3gram_penalty_1.2": rep_on,
                "change": rep_on - rep_off,
            },
            "greedy_determinism": greedy_deterministic,
            "boundary_note": "只在一个合成语料 checkpoint 和两条短 prompt 上比较解码策略；repeat/distinct 对短序列非常敏感，不能据此给策略做普遍排名。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(plot_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v01/ch07.json", result)
    print(f"[1.7] wrote outputs/v01/ch07.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()