"""B39 开放数据 Lab：在 WikiText-2 真实文本上复核 2.4/2.5/2.8 的核心机制（CPU，seed=42）。

运行：python -m labs.v02.open_wikitext
输出：outputs/v02/open_wikitext.json，plots/v02_open_wikitext.svg

数据：`data/open/wikitext2/train_first8000_raw.txt`（WikiText-2 raw train 前 8,000 行，
CC BY-SA 3.0，来源与 SHA 见同目录 README）。本 Lab 是 B37 合成数据 Lab 的**补充复核**，
不替换冻结的 2.4/2.5/2.8 主 JSON；所有模型仍是 CPU 小模型，结论只到机制与统计口径。
"""

from __future__ import annotations

import random
import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F

from llmbook.config import GPTConfig
from llmbook.nn.gpt import MiniGPT
from llmbook.nn.longctx import interpolate_pos, needle_eval, rope_apply
from llmbook.tokenizer import BPETokenizer, EOS_ID
from llmbook.train.objectives import (
    packing_leakage_check,
    pack_sequences,
)
from llmbook.utils.jsonio import write_json
from labs.v02.ch04_objectives import (
    BATCH as OBJ_BATCH,
    LR as OBJ_LR,
    SEQ_LEN as OBJ_SEQ,
    STEPS as OBJ_STEPS,
    _fim_visibility_ok,
    _train_objective,
)
from labs.v02.ch04_objectives import _packing_check as _packing_check_toy
from labs.v02.ch05_stability import TOKENIZER_VOCAB, run_training
from llmbook.train.objectives import mask_clm, mask_fim, mask_mlm

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
DATA_PATH = ROOT / "data" / "open" / "wikitext2" / "train_first8000_raw.txt"
OUT_PATH = ROOT / "outputs" / "v02" / "open_wikitext.json"
PLOT_PATH = ROOT / "plots" / "v02_open_wikitext.svg"


def _load_text() -> str:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"缺少开放数据文件：{DATA_PATH}")
    return DATA_PATH.read_text(encoding="utf-8")


def _docs(text: str, min_len: int = 80, limit: int = 400) -> list[str]:
    out = [ln.strip() for ln in text.splitlines() if len(ln.strip()) >= min_len]
    return out[:limit]


def _bpe_stream(text: str) -> tuple[BPETokenizer, list[int]]:
    # 用真实段落前 200k 字符训练 BPE（320 词表），再编码后续真实段落。
    tok = BPETokenizer()
    tok.train(text[:200_000], vocab_size=TOKENIZER_VOCAB)
    stream: list[int] = []
    for line in _docs(text, min_len=80, limit=300):
        stream.extend(tok.encode(line) + [EOS_ID])
        if len(stream) >= 80_000:
            break
    return tok, stream


# ---------- 2.4：真实文档上的目标函数与 packing ----------
def _open_objectives(text: str, tok: BPETokenizer, stream: list[int]) -> dict[str, Any]:
    V = tok.vocab_size
    MASK_ID, FIM_P, FIM_S, FIM_M = V, V + 1, V + 2, V + 3
    model_vocab = V + 4
    need = OBJ_BATCH * OBJ_SEQ * 8 + 1
    if len(stream) < need:
        raise ValueError(f"open token stream too short: {len(stream)} < {need}")
    windows = [stream[s:s + OBJ_SEQ + 1] for s in range(0, OBJ_BATCH * OBJ_SEQ, OBJ_SEQ)]
    clm = [mask_clm(w) for w in windows]
    mlm = [mask_mlm(w[:OBJ_SEQ], 0.20, seed=SEED + i, mask_token_id=MASK_ID) for i, w in enumerate(windows)]
    fim = [mask_fim(w, prefix_frac=0.5, suffix_frac=0.25,
                    fim_prefix_id=FIM_P, fim_suffix_id=FIM_S, fim_middle_id=FIM_M, mode="psm")
           for w in windows]
    cfg = GPTConfig(n_layer=2, d_model=48, n_head=2, d_ff=96, vocab_size=model_vocab,
                    max_seq_len=OBJ_SEQ + 8, tie_embeddings=True)
    runs = {
        "clm": _train_objective("clm", clm, bidirectional=False, vocab_size=model_vocab, cfg=cfg),
        "mlm": _train_objective("mlm", mlm, bidirectional=True, vocab_size=model_vocab, cfg=cfg),
        "fim": _train_objective("fim", fim, bidirectional=False, vocab_size=model_vocab, cfg=cfg),
    }
    # 真实文档 packing：取 5 个段落，每个截断到 48 token，验证跨文档可见对为 0。
    real_docs: list[list[int]] = []
    offset = 0
    for line in _docs(text, min_len=200, limit=20):
        ids = tok.encode(line)[:48]
        if len(ids) >= 8:
            real_docs.append(ids)
            offset += 1
        if len(real_docs) == 5:
            break
    packed = pack_sequences(real_docs, max_len=256, pad_token_id=0)
    leak = packing_leakage_check(packed)
    pack = {
        "n_docs": leak["n_docs"], "n_targets": leak["n_targets"], "doc_lengths": [len(d) for d in real_docs],
        "max_len": 256, "n_rows": int(packed["n_rows"]),
        "cross_visible_pairs": leak["cross_visible_pairs"],
        "cross_segment_labels": leak["cross_segment_labels"],
        "leakage_free": leak["leakage_free"],
    }
    # 数值等价用真实文档的 5 段打包 + 逐文档前向（与 2.4 主 Lab 同一检查器）。
    toy_stream = [x for d in real_docs for x in d]
    toy_cfg = GPTConfig(n_layer=2, d_model=48, n_head=2, d_ff=96, vocab_size=model_vocab,
                        max_seq_len=256, tie_embeddings=True)
    # 用真实 doc lens 构造一次块对角 mask 数值对拍（不需要训练）。
    from labs.v02.ch04_objectives import ObjectiveModel
    torch.manual_seed(SEED)
    model = ObjectiveModel(toy_cfg)
    model.eval()
    causal = torch.tril(torch.ones(256, 256, dtype=torch.bool))
    block_mask = (packed["attention_mask"] & causal).unsqueeze(0)
    with torch.no_grad():
        logits_packed = model(packed["input_ids"], mask=block_mask)
        refs = [model(torch.tensor([d], dtype=torch.long), mask="causal") for d in real_docs]
        diffs = []
        pos = 0
        for d, ref in zip(real_docs, refs):
            n = len(d)
            diffs.append(float((logits_packed[0, pos:pos + n].unsqueeze(0) - ref).abs().max().item()))
            pos += n
        leaky = model(packed["input_ids"], mask=causal.unsqueeze(0))
        leak_diffs = []
        pos = 0
        for k, (d, ref) in enumerate(zip(real_docs, refs)):
            n = len(d)
            if k > 0:
                leak_diffs.append(float((leaky[0, pos:pos + n].unsqueeze(0) - ref).abs().max().item()))
            pos += n
    pack["logits_max_abs_diff_vs_unpacked"] = max(diffs)
    pack["unmasked_max_abs_diff_vs_unpacked"] = max(leak_diffs) if leak_diffs else 0.0
    pack["detects_unmasked_leakage"] = bool(pack["unmasked_max_abs_diff_vs_unpacked"] > 1e-4)
    return {
        "vocab_size": model_vocab, "tokenizer_vocab": V, "seq_len": OBJ_SEQ,
        "batch": OBJ_BATCH, "steps": OBJ_STEPS, "lr": OBJ_LR,
        "n_real_docs_packed": len(real_docs), "pack": pack,
        "runs": runs, "n_targets": {k: v["n_targets"] for k, v in runs.items()},
        "fim_visibility_ok": _fim_visibility_ok(fim),
        "boundary_note": "真实 WikiText-2 段落只用于复核 masks/目标计数与 packing 数值等价；模型仍是 2 层 d=48、12 步，loss 值不代表真实预训练效果。",
    }


# ---------- 2.5：真实 token 上的 lr×accum 稳定性扫描 ----------
def _open_stability(text: str, tok: BPETokenizer, stream: list[int]) -> dict[str, Any]:
    train = torch.tensor(stream[:60_000], dtype=torch.long)
    valid = torch.tensor(stream[60_000:72_000], dtype=torch.long)
    cfg = GPTConfig(n_layer=2, d_model=48, n_head=2, d_ff=96, vocab_size=tok.vocab_size,
                    max_seq_len=32, tie_embeddings=True)
    scan = []
    for lr in (1e-3, 3e-3, 1e-2):
        for n_accum in (1, 4):
            r = run_training(cfg, train, valid, lr=lr, n_accum=n_accum, steps=40)
            scan.append({
                "lr": lr, "n_accum": n_accum, "effective_batch": r["effective_batch"],
                "val_end": r["val_end"], "max_grad_norm": r["max_grad_norm"],
                "clipped_count": r["clipped_count"], "n_spikes": len(r["spike_flags"]),
                "spike_steps": r["spike_flags"],
            })
    best = min(scan, key=lambda x: x["val_end"])
    clip = run_training(cfg, train, valid, lr=3e-3, n_accum=1, steps=45,
                        clip_norm=1.0, bad_step=20, bad_scale=25.0)
    noclip = run_training(cfg, train, valid, lr=3e-3, n_accum=1, steps=45,
                          clip_norm=1e6, bad_step=20, bad_scale=25.0)
    return {
        "n_train_tokens": int(train.numel()), "n_valid_tokens": int(valid.numel()),
        "vocab_size": tok.vocab_size, "scan_steps": 40, "scan": scan,
        "best": {"lr": best["lr"], "n_accum": best["n_accum"], "val_end": best["val_end"]},
        "spike_probe": {
            "clip": {"val_end": clip["val_end"], "max_grad_norm": clip["max_grad_norm"],
                     "clipped_count": clip["clipped_count"]},
            "no_clip": {"val_end": noclip["val_end"], "max_grad_norm": noclip["max_grad_norm"],
                        "clipped_count": noclip["clipped_count"]},
        },
        "boundary_note": "真实 WikiText-2 token 替换合成四领域语料，仍是 2 层 d=48、40/45 步、单 seed；结论只检查扫描/裁剪机制在真实 token 分布上是否仍可复现 qualitatively。",
    }


# ---------- 2.8：真实文本 filler 的 needle 复核 ----------
def _open_needle(text: str) -> dict[str, Any]:
    lines = [ln.strip() for ln in text.splitlines() if len(ln.strip()) >= 40][:1500]
    base = " ".join(lines)
    needle_t = " passkey: {d}. "
    query = " passkey: "
    chars = sorted(set(base) | set(" passkey:0123456789."))
    stoi = {c: i for i, c in enumerate(chars)}
    itos = {i: c for c, i in stoi.items()}
    train_len = 64
    eval_lens = [64, 128, 256, 384, 512]
    positions = [0.05, 0.25, 0.5, 0.75, 0.95]
    steps, batch = 1200, 24

    def enc(s: str) -> torch.Tensor:
        return torch.tensor([stoi[c] for c in s], dtype=torch.long)

    def filler(n: int, rng: random.Random) -> str:
        if n > len(base):
            raise ValueError(n)
        s = rng.randrange(0, len(base) - n + 1)
        return base[s:s + n]

    def make_train(length: int, pos: float, digit: int, rng: random.Random) -> str:
        needle = needle_t.format(d=digit)
        n_hay = length - len(needle) - len(query) - 1
        hay = filler(n_hay, rng)
        cut = int(round(pos * n_hay))
        return hay[:cut] + needle + hay[cut:] + query + str(digit)

    torch.manual_seed(SEED)
    cfg = GPTConfig(vocab_size=len(chars), n_layer=2, d_model=64, n_head=4,
                    d_ff=128, max_seq_len=max(eval_lens), tie_embeddings=True)
    model = MiniGPT(cfg)
    rng = random.Random(SEED + 1)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=0.01)
    losses: list[float] = []
    model.train()
    for step in range(1, steps + 1):
        xs, ys = [], []
        for _ in range(batch):
            txt = make_train(train_len, rng.random(), rng.randrange(10), rng)
            ids = enc(txt)
            xs.append(ids[:-1]); ys.append(ids[-1])
        loss = F.cross_entropy(model(torch.stack(xs))[:, -1, :], torch.stack(ys))
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
        if step % 200 == 0 or step == 1:
            losses.append(float(loss.detach()))
    model.eval()

    grid: dict[str, dict[str, list[float]]] = {"original": {}, "interpolated": {}}
    for length in eval_lens:
        for mode in ("original", "interpolated"):
            accs = []
            for frac in positions:
                correct = 0
                for digit in range(10):
                    needle = needle_t.format(d=digit)
                    n_hay = max(12, length - 4 - len(query) - len(needle))
                    hay = filler(n_hay, random.Random(SEED + 17 + digit))
                    def predict(prompt: str, _mode: str = mode, _length: int = length) -> str:
                        ids = enc(prompt).unsqueeze(0)
                        T = int(ids.shape[1])
                        pos = None
                        if _mode == "interpolated":
                            pos = interpolate_pos(torch.arange(T), train_len, max(_length, T + 1))
                        with torch.no_grad():
                            logits = model(ids)[:, -1, :] if pos is None else model(ids, positions=pos)[:, -1, :]
                        return itos[int(logits[0].argmax())]
                    res = needle_eval(hay, needle, [frac], query=query, predict=predict, target=str(digit))
                    correct += int(res["instances"][0]["correct"])
                accs.append(correct / 10.0)
            grid[mode][str(length)] = [round(a, 4) for a in accs]
    mean_by_length = {mode: {str(L): float(np.mean(grid[mode][str(L)])) for L in eval_lens}
                      for mode in ("original", "interpolated")}
    return {
        "source_chars": len(text), "filler_chars": len(base), "vocab_size": len(chars),
        "train_length": train_len, "eval_lengths": eval_lens, "positions": positions,
        "shots_per_cell": 10, "train_steps": steps, "batch_size": batch,
        "final_loss": losses[-1], "n_params": int(sum(p.numel() for p in model.parameters())),
        "original": grid["original"], "interpolated": grid["interpolated"],
        "mean_by_length": mean_by_length,
        "boundary_note": "filler 改为 WikiText-2 真实英文段落，模型仍是 2 层 d=64、1200 步、char-level；这是真实文本 filler 下的机制复核，不是模型长上下文能力评测。",
    }


def _draw(path: Path, obj: dict[str, Any], stab: dict[str, Any], needle: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
    ax = axes[0]
    labels = ["CLM", "MLM", "FIM"]
    vals = [obj["runs"][k]["loss_end"] for k in ("clm", "mlm", "fim")]
    ax.bar(labels, vals, color=["#2563eb", "#16a34a", "#dc2626"])
    ax.set_ylabel("end loss (own valid targets)")
    ax.set_title("WikiText-2 open corpus objectives")
    ax.grid(alpha=0.25, axis="y")
    ax = axes[1]
    for L in needle["eval_lengths"]:
        ax.plot(needle["positions"], needle["original"][str(L)], marker="o", label=f"L={L}")
    ax.set_xlabel("needle relative position")
    ax.set_ylabel("next-char accuracy")
    ax.set_title("Needle on WikiText-2 filler (raw RoPE)")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    text = _load_text()
    tok, stream = _bpe_stream(text)
    t1 = time.perf_counter()
    obj = _open_objectives(text, tok, stream)
    t2 = time.perf_counter()
    stab = _open_stability(text, tok, stream)
    t3 = time.perf_counter()
    needle = _open_needle(text)
    t4 = time.perf_counter()
    _draw(PLOT_PATH, obj, stab, needle)

    assertions = [
        {"name": "wikitext2_file_loaded", "passed": len(text) == 2354946, "detail": f"chars={len(text)}"},
        {"name": "objectives_three_finite_decreasing",
         "passed": all(all(torch.isfinite(torch.tensor(x)) for x in r["loss_curve"]) and r["loss_end"] < r["loss_start"]
                       for r in obj["runs"].values()),
         "detail": {k: [round(v["loss_start"], 4), round(v["loss_end"], 4)] for k, v in obj["runs"].items()}},
        {"name": "real_doc_packing_leakage_free",
         "passed": bool(obj["pack"]["leakage_free"] and obj["pack"]["cross_visible_pairs"] == 0
                        and obj["pack"]["cross_segment_labels"] == 0),
         "detail": obj["pack"]["cross_visible_pairs"]},
        {"name": "real_packed_logits_match_unpacked",
         "passed": obj["pack"]["logits_max_abs_diff_vs_unpacked"] < 1e-5,
         "detail": obj["pack"]["logits_max_abs_diff_vs_unpacked"]},
        {"name": "stability_scan_and_clip_finite",
         "passed": all(np.isfinite(r["val_end"]) for r in stab["scan"])
                   and np.isfinite(stab["spike_probe"]["clip"]["val_end"])
                   and np.isfinite(stab["spike_probe"]["no_clip"]["val_end"]),
         "detail": stab["best"]},
        {"name": "needle_grid_well_formed",
         "passed": all(len(needle["original"][str(L)]) == 5 and len(needle["interpolated"][str(L)]) == 5
                       for L in needle["eval_lengths"]),
         "detail": needle["mean_by_length"]["original"]},
    ]
    result = {
        "chapter": "2.4/2.5/2.8", "lab": "open_wikitext", "seed": SEED,
        "dataset": {
            "name": "WikiText-2 raw train excerpt", "path": str(DATA_PATH.relative_to(ROOT)),
            "source": "Salesforce/wikitext wikitext-2-raw-v1 (HuggingFace)", "license": "CC BY-SA 3.0",
            "chars": len(text), "nonempty_docs_ge80": len(_docs(text)), "source_note": "first 8,000 rows, 2,354,946 chars",
        },
        "config": {"bpe_vocab": tok.vocab_size, "stream_tokens": len(stream), "seed": SEED},
        "metrics": {"objectives": obj, "stability": stab, "needle": needle},
        "assertions": assertions,
        "figures": [str(PLOT_PATH.relative_to(ROOT))],
        "runtime_sec": time.perf_counter() - t0,
        "part_runtime_sec": {"objectives": round(t2 - t1, 3), "stability": round(t3 - t2, 3),
                             "needle": round(t4 - t3, 3)},
        "boundary_note": "所有模型仍是 CPU 小模型；开放数据用于减少合成数据依赖、增加外部效度，不代表真实大模型规模或长上下文能力。",
    }
    write_json(OUT_PATH, result)
    return result


if __name__ == "__main__":
    main()
