"""4.1 CPU Lab：响应段掩码 SFT、全序列 mask 对照与格式遵循。

运行：python -m labs.v04.ch01_sft
输出：outputs/v04/ch01.json，plots/v04_ch01_sft_curves.svg
"""

from __future__ import annotations

import copy
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from llmbook.posttrain.sft import (
    SFTConfig,
    build_conversation,
    evaluate_format_compliance,
    train_sft,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
PAD_ID = 0
EOS = "<eos>"


class CharTok:
    """极简字符分词器：固定词表 + eos，仅服务本章合成任务。"""

    def __init__(self, texts: list[str]):
        chars = sorted(set("".join(texts) + "<user><assistant>" + EOS))
        self.vocab = {ch: i + 2 for i, ch in enumerate(chars)}
        self.vocab[EOS] = 1
        self.inv = {v: k for k, v in self.vocab.items()}
        self.eos_id = 1
        self.vocab_size = len(self.vocab) + 2

    def encode(self, text: str) -> list[int]:
        if text == EOS:
            return [self.eos_id]
        out: list[int] = []
        i = 0
        while i < len(text):
            if text.startswith(EOS, i):
                out.append(self.eos_id)
                i += len(EOS)
            else:
                out.append(self.vocab.get(text[i], 0))
                i += 1
        return out


def make_pairs(n: int, seed: int = SEED) -> list[tuple[str, str]]:
    rng = random.Random(seed)
    templates = [
        "add {a} and {b} -> ",
        "sum {a} {b} = ",
        "calc {a}+{b}: ",
        "what is {a} plus {b}? ",
    ]
    pairs = []
    for i in range(n):
        a, b = rng.randint(1, 9), rng.randint(1, 9)
        prompt = templates[i % len(templates)].format(a=a, b=b)
        pairs.append((prompt, str(a + b)))
    return pairs


def make_examples(pairs: list[tuple[str, str]], tok: CharTok) -> list[dict]:
    out = []
    for prompt, answer in pairs:
        ex = build_conversation(
            [{"role": "user", "content": prompt},
             {"role": "assistant", "content": answer}],
            tok,
        )
        out.append(ex)
    return out


def exact_match(model, examples: list[dict]) -> float:
    model.eval()
    hit = 0
    with torch.no_grad():
        for ex in examples:
            ids = ex["input_ids"]
            mask = ex["response_mask"]
            first = int(torch.nonzero(mask, as_tuple=False)[0].item())
            prompt = ids[:first].unsqueeze(0)
            gold = ids[first:]
            pred_ids = list(ids[:first].tolist())
            for _ in range(len(gold)):
                logits = model(torch.tensor([pred_ids], dtype=torch.long))[0, -1]
                pred_ids.append(int(logits.argmax().item()))
            hit += int(pred_ids[first:] == gold.tolist())
    return hit / max(1, len(examples))


def main() -> dict:
    t0 = time.perf_counter()
    torch.set_num_threads(1)  # 固定单线程：固定单线程，保证 SFT 损失与 exact_match 可复跑
    torch.manual_seed(SEED)
    random.seed(SEED)
    pairs = make_pairs(240, SEED)
    train_pairs, valid_pairs = pairs[:200], pairs[200:]
    texts = [p for pair in pairs for p in pair]
    tok = CharTok(texts)
    train_ex = make_examples(train_pairs, tok)
    valid_ex = make_examples(valid_pairs, tok)

    cfg_resp = SFTConfig(steps=320, batch_size=16, lr=8e-3, response_only=True, seed=SEED)
    cfg_full = SFTConfig(steps=320, batch_size=16, lr=8e-3, response_only=False, seed=SEED)
    model_resp, hist_resp = train_sft(train_ex, valid_ex, tok.vocab_size, cfg_resp, pad_id=PAD_ID)
    model_full, hist_full = train_sft(train_ex, valid_ex, tok.vocab_size, cfg_full, pad_id=PAD_ID)

    ev_resp = evaluate_format_compliance(model_resp, valid_ex, pad_id=PAD_ID)
    ev_full = evaluate_format_compliance(model_full, valid_ex, pad_id=PAD_ID)
    em_resp = exact_match(model_resp, valid_ex)
    em_full = exact_match(model_full, valid_ex)

    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot([h["step"] for h in hist_resp["history"]],
            [h["loss"] for h in hist_resp["history"]], marker="o", label="response-only mask")
    ax.plot([h["step"] for h in hist_full["history"]],
            [h["loss"] for h in hist_full["history"]], marker="s", label="full-sequence mask")
    ax.set_xlabel("step")
    ax.set_ylabel("training loss (nats)")
    ax.set_title("SFT loss: response-only vs full-sequence mask")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v04_ch01_sft_curves.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    loss_start = hist_resp["history"][0]["loss"]
    loss_end = hist_resp["history"][-1]["loss"]
    assertions = [
        {"name": "response_loss_decreases", "expected": "end < start",
         "actual": f"{loss_end:.4f} < {loss_start:.4f}", "passed": bool(loss_end < loss_start)},
        {"name": "response_only_exact_improves_over_chance", "expected": "> 0.05",
         "actual": f"{em_resp:.4f}", "passed": bool(em_resp > 0.05)},
        {"name": "response_only_beats_full_mask", "expected": ">= full mask",
         "actual": f"{em_resp:.4f} vs {em_full:.4f}", "passed": bool(em_resp >= em_full)},
        {"name": "first_token_accuracy_valid", "expected": "> 0.5",
         "actual": f"{ev_resp['first_token_accuracy']:.4f}",
         "passed": bool(ev_resp["first_token_accuracy"] > 0.5)},
    ]
    data = {
        "chapter": "4.1",
        "lab": "lab_sft_pipeline",
        "seed": SEED,
        "config": {
            "n_train": len(train_ex), "n_valid": len(valid_ex), "vocab_size": tok.vocab_size,
            "steps": cfg_resp.steps, "batch_size": cfg_resp.batch_size, "lr": cfg_resp.lr,
            "templates": 4,
        },
        "metrics": {
            "response_loss_start": loss_start,
            "response_loss_end": loss_end,
            "response_only_valid": {**ev_resp, "exact_match": em_resp},
            "full_mask_valid": {**ev_full, "exact_match": em_full},
            "history_response_only": hist_resp["history"],
            "history_full_mask": hist_full["history"],
            "samples": [{"prompt": p, "answer": a} for p, a in valid_pairs[:5]],
        },
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v04_ch01_sft_curves.svg"],
    }
    write_json(ROOT / "outputs/v04/ch01.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions),
          "runtime", data["runtime_sec"], "em", em_resp, em_full)
    return data


if __name__ == "__main__":
    main()