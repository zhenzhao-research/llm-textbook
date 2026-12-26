"""2.4 Lab：CLM / MLM / FIM 掩码与损失对比（CPU，seed=42）。

运行：python -m labs.v02.ch04_objectives
输出：outputs/v02/ch04.json，plots/v02_ch04_objectives.svg
CPU 预算：≤ 8 分钟。

三种目标在同一小 Transformer 形状上各训练 12 步（全批 8 条长度 32 的窗口），
只比较训练行为与口径，不直接比较三种损失的绝对值排名；另做 packing 块对角 mask
与逐文档前向的数值对齐检查。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn

from llmbook.config import GPTConfig
from llmbook.data.synthetic import generate_corpus
from llmbook.nn.block import TransformerBlock, build_norm
from llmbook.tokenizer import BPETokenizer, EOS_ID
from llmbook.train.objectives import (
    collate_masked_examples,
    loss_on_targets,
    mask_clm,
    mask_fim,
    mask_mlm,
    pack_sequences,
    packing_leakage_check,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
SEQ_LEN = 32
BATCH = 8
STEPS = 12
LR = 3e-3
TOKENIZER_VOCAB = 300


class ObjectiveModel(nn.Module):
    """可接受自定义注意力 mask 的极小 Transformer（与 MiniGPT 同 block 结构）。"""

    def __init__(self, cfg: GPTConfig) -> None:
        super().__init__()
        self.cfg = cfg
        self.tok_emb = nn.Embedding(cfg.vocab_size, cfg.d_model)
        self.blocks = nn.ModuleList([
            TransformerBlock(
                d_model=cfg.d_model, n_head=cfg.n_head, d_ff=cfg.d_ff,
                dropout=0.0, norm="rmsnorm", ffn="swiglu", pre_norm=True, use_rope=False,
            )
            for _ in range(cfg.n_layer)
        ])
        self.norm_f = build_norm("rmsnorm", cfg.d_model)
        self.lm_head = nn.Linear(cfg.d_model, cfg.vocab_size, bias=False)
        self.apply(self._init_weights)

    @staticmethod
    def _init_weights(module: nn.Module) -> None:
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if isinstance(module, nn.Linear) and module.bias is not None:
                nn.init.zeros_(module.bias)

    def forward(
        self,
        input_ids: torch.Tensor,
        *,
        mask: Any = "causal",
        segment_ids: torch.Tensor | None = None,
    ) -> torch.Tensor:
        x = self.tok_emb(input_ids)
        # 本 Lab 用无位置编码的 block，隔离 mask/packing 效应；这样 packed 与逐文档前向
        # 在没有跨段注意力时数值严格一致，便于把“泄漏”检测转为可检验的数值断言。
        for block in self.blocks:
            x = block(x, mask=mask)
        return self.lm_head(self.norm_f(x))


def _windows(stream: list[int], n: int = BATCH, length: int = SEQ_LEN) -> list[list[int]]:
    need = n * length + 1
    if len(stream) < need:
        raise ValueError(f"token 流太短：需要 {need}，只有 {len(stream)}")
    starts = [i * length for i in range(n)]
    # 为避免相邻窗口完全重合，按 length 切；最后一条多取 1 个 token。
    return [stream[s:s + length + 1] for s in starts]


def _train_objective(
    name: str,
    examples: list[dict[str, Any]],
    *,
    bidirectional: bool,
    vocab_size: int,
    cfg: GPTConfig,
) -> dict[str, Any]:
    torch.manual_seed(SEED)
    model = ObjectiveModel(cfg)
    batch = collate_masked_examples(examples, pad_token_id=0)
    x, y, mask_t = batch["input_ids"], batch["targets"], batch["loss_mask"]
    t = x.shape[1]
    if bidirectional:
        attn_mask = torch.ones(t, t, dtype=torch.bool)
    else:
        attn_mask = "causal"
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, betas=(0.9, 0.95), weight_decay=0.01)
    curve: list[float] = []
    for _ in range(STEPS):
        model.train()
        logits = model(x, mask=attn_mask)
        loss = loss_on_targets(logits, y, mask_t)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        curve.append(float(loss.detach().item()))
    return {
        "name": name,
        "loss_start": curve[0],
        "loss_end": curve[-1],
        "loss_curve": curve,
        "n_targets": int(batch["n_targets"]),
        "n_positions": int(x.numel()),
        "valid_target_fraction": float(batch["n_targets"]) / float(x.numel()),
        "batch_size": BATCH,
        "seq_len": t,
        "steps": STEPS,
        "attention": "bidirectional" if bidirectional else "causal",
        "vocab_size": vocab_size,
    }


def _positions_for_segments(segment_ids: torch.Tensor) -> torch.Tensor:
    b, t = segment_ids.shape
    pos = torch.zeros_like(segment_ids)
    for bi in range(b):
        start = 0
        for j in range(t):
            if j == 0 or int(segment_ids[bi, j]) != int(segment_ids[bi, j - 1]):
                start = j
            pos[bi, j] = j - start
    return pos


def _packing_check(stream: list[int], cfg: GPTConfig) -> dict[str, Any]:
    lens = [12, 16, 10]
    docs: list[list[int]] = []
    offset = 0
    for n in lens:
        docs.append(stream[offset:offset + n])
        offset += n
    max_len = 40
    packed = pack_sequences(docs, max_len=max_len, pad_token_id=0)
    leak = packing_leakage_check(packed)
    torch.manual_seed(SEED)
    model = ObjectiveModel(cfg)
    model.eval()
    t = max_len
    causal = torch.tril(torch.ones(t, t, dtype=torch.bool))
    block_mask = (packed["attention_mask"] & causal).unsqueeze(0)  # [1,T,T]
    with torch.no_grad():
        logits_packed = model(packed["input_ids"], mask=block_mask)
        unpacked_logits: list[torch.Tensor] = []
        for doc in docs:
            ids = torch.tensor([doc], dtype=torch.long)
            unpacked_logits.append(model(ids, mask="causal"))
        max_diffs: list[float] = []
        diff_unmasked: list[float] = []
        pos = 0
        for doc, ref in zip(docs, unpacked_logits):
            n = len(doc)
            seg_logits = logits_packed[0, pos:pos + n].unsqueeze(0)
            max_diffs.append(float((seg_logits - ref).abs().max().item()))
            # 反例：只用 causal mask、不阻断跨文档注意力，观察第一段之外的文档输出是否变化。
            pos += n
        unmasked_mask = causal.unsqueeze(0)
        # 用同一 packed 输入但只施加 causal mask；跨段可见会改变第 2/3 段输出。
        logits_leaky = model(packed["input_ids"], mask=unmasked_mask)
        pos = 0
        for k, (doc, ref) in enumerate(zip(docs, unpacked_logits)):
            n = len(doc)
            if k > 0:
                leak_logits = logits_leaky[0, pos:pos + n].unsqueeze(0)
                diff_unmasked.append(float((leak_logits - ref).abs().max().item()))
            pos += n
    return {
        "doc_lengths": lens,
        "max_len": max_len,
        "n_rows": int(packed["n_rows"]),
        "n_docs": leak["n_docs"],
        "n_targets": leak["n_targets"],
        "cross_visible_pairs": leak["cross_visible_pairs"],
        "cross_segment_labels": leak["cross_segment_labels"],
        "leakage_free": leak["leakage_free"],
        "logits_max_abs_diff_vs_unpacked": max(max_diffs),
        "unmasked_max_abs_diff_vs_unpacked": max(diff_unmasked) if diff_unmasked else 0.0,
        "detects_unmasked_leakage": bool(max(diff_unmasked) > 1e-4 if diff_unmasked else False),
    }


def draw_figure(path: Path, runs: dict[str, dict[str, Any]]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.6), gridspec_kw={"width_ratios": [1.1, 1.0]})
    ax = axes[0]
    n = 24
    # 三张小示意图：CLM 下三角、MLM 双向、FIM PSM（P|S|MID|C，因果）
    clm = torch.tril(torch.ones(n, n))
    mlm = torch.ones(n, n)
    p, s, mid, c = 8, 4, 1, 11
    fim = torch.zeros(n, n)
    for i in range(n):
        fim[i, :i + 1] = 1.0
    for row, (mat, title) in enumerate([(clm, "CLM: causal"), (mlm, "MLM: bidirectional"), (fim, "FIM-PSM: P|S|<MID>|C")]):
        ax.imshow(mat, cmap="Blues", vmin=0, vmax=1, extent=(row * (n + 4), row * (n + 4) + n, 0, n), alpha=0.9)
        ax.text(row * (n + 4) + n / 2, n + 1.2, title, ha="center", va="bottom", fontsize=8.5)
    # FIM 边界标注
    base = 2 * (n + 4)
    for x, label in [(base + p, "P/S"), (base + p + s, "S/M"), (base + p + s + mid, "M/C")]:
        ax.plot([x, x], [0, n], color="#b91c1c", linestyle="--", linewidth=0.9)
    ax.set_xlim(-1, 3 * (n + 4) - 2)
    ax.set_ylim(-1, n + 4)
    ax.set_ylabel("query position")
    ax.set_xlabel("key position (schematic)")
    ax.set_title("Visibility masks", fontsize=10.5)

    ax = axes[1]
    colors = {"clm": "#2563eb", "mlm": "#16a34a", "fim": "#dc2626"}
    for name, r in runs.items():
        ax.plot(range(1, len(r["loss_curve"]) + 1), r["loss_curve"], marker="o", markersize=3,
                label=f"{name.upper()} (n={r['n_targets']}, end={r['loss_end']:.2f})", color=colors[name])
    ax.set_xlabel("training step")
    ax.set_ylabel("masked-position cross-entropy (nats/token)")
    ax.set_title("Loss on each objective's own valid targets", fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    docs = generate_corpus(240, seed=SEED, domain_counts={"story": 120, "code": 120})
    texts = [d["text"] for d in docs]
    tokenizer = BPETokenizer()
    tokenizer.train("\n".join(texts[::4]), vocab_size=TOKENIZER_VOCAB)
    V = tokenizer.vocab_size
    MASK_ID = V
    FIM_P, FIM_S, FIM_M = V + 1, V + 2, V + 3
    model_vocab = V + 4

    stream: list[int] = []
    for d in docs:
        stream.extend(tokenizer.encode(d["text"]) + [EOS_ID])
    windows = _windows(stream, BATCH, SEQ_LEN)

    clm_examples = [mask_clm(w) for w in windows]
    mlm_examples = [
        mask_mlm(w[:SEQ_LEN], 0.20, seed=SEED + i, mask_token_id=MASK_ID)
        for i, w in enumerate(windows)
    ]
    fim_examples = [
        mask_fim(w, prefix_frac=0.5, suffix_frac=0.25,
                 fim_prefix_id=FIM_P, fim_suffix_id=FIM_S, fim_middle_id=FIM_M, mode="psm")
        for w in windows
    ]

    cfg = GPTConfig(
        n_layer=2, d_model=48, n_head=2, d_ff=96,
        vocab_size=model_vocab, max_seq_len=SEQ_LEN + 8, tie_embeddings=True,
    )

    runs = {
        "clm": _train_objective("clm", clm_examples, bidirectional=False,
                                vocab_size=model_vocab, cfg=cfg),
        "mlm": _train_objective("mlm", mlm_examples, bidirectional=True,
                                vocab_size=model_vocab, cfg=cfg),
        "fim": _train_objective("fim", fim_examples, bidirectional=False,
                                vocab_size=model_vocab, cfg=cfg),
    }
    pack_check = _packing_check(stream, cfg)

    n_targets = {k: v["n_targets"] for k, v in runs.items()}
    expected_mlm = sum(len(ex["masked_positions"]) for ex in mlm_examples)
    expected_fim = sum(len(ex["middle"]) for ex in fim_examples)
    assertions = [
        {"name": "clm_n_targets_equals_batch_times_len",
         "passed": n_targets["clm"] == BATCH * SEQ_LEN,
         "detail": f"clm={n_targets['clm']} expected {BATCH * SEQ_LEN}"},
        {"name": "mlm_and_fim_target_counts_match_masks",
         "passed": n_targets["mlm"] == expected_mlm and n_targets["fim"] == expected_fim and 0 < n_targets["mlm"] < n_targets["clm"] and 0 < n_targets["fim"] < n_targets["clm"],
         "detail": f"mlm={n_targets['mlm']} (expected {expected_mlm}), fim={n_targets['fim']} (expected {expected_fim}), clm={n_targets['clm']}"},
        {"name": "all_losses_finite_and_decreased",
         "passed": all(all(torch.isfinite(torch.tensor(x)) for x in r["loss_curve"]) and r["loss_end"] < r["loss_start"] for r in runs.values()),
         "detail": {k: [round(v["loss_start"], 4), round(v["loss_end"], 4)] for k, v in runs.items()}},
        {"name": "packing_mask_leakage_free",
         "passed": bool(pack_check["leakage_free"] and pack_check["cross_visible_pairs"] == 0 and pack_check["cross_segment_labels"] == 0),
         "detail": f"cross_visible={pack_check['cross_visible_pairs']}, cross_labels={pack_check['cross_segment_labels']}"},
        {"name": "packed_logits_match_unpacked_and_sensitive_to_leakage",
         "passed": pack_check["logits_max_abs_diff_vs_unpacked"] < 1e-5 and bool(pack_check["detects_unmasked_leakage"]),
         "detail": f"blocked_diff={pack_check['logits_max_abs_diff_vs_unpacked']:.3e}, unmasked_diff={pack_check['unmasked_max_abs_diff_vs_unpacked']:.3e}"},
        {"name": "fim_suffix_visible_but_middle_targets_masked",
         "passed": _fim_visibility_ok(fim_examples),
         "detail": "PSM 重排下 suffix 位于 <MID> 前可见；input 中不包含完整待生成 middle 的末尾 token，且计损位置均在 middle。"},
    ]

    fig_path = ROOT / "plots" / "v02_ch04_objectives.svg"
    draw_figure(fig_path, runs)
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "2.4",
        "lab": "objectives",
        "seed": SEED,
        "config": {
            "tokenizer_vocab": V,
            "model_vocab": model_vocab,
            "special_ids": {"mask": MASK_ID, "fim_prefix": FIM_P, "fim_suffix": FIM_S, "fim_middle": FIM_M},
            "seq_len": SEQ_LEN,
            "batch_size": BATCH,
            "steps": STEPS,
            "lr": LR,
            "model": {"n_layer": cfg.n_layer, "d_model": cfg.d_model, "n_head": cfg.n_head,
                      "d_ff": cfg.d_ff, "max_seq_len": cfg.max_seq_len, "tie_embeddings": cfg.tie_embeddings},
            "mlm_mask_prob": 0.20,
            "fim_mode": "psm",
            "fim_prefix_frac": 0.5,
            "fim_suffix_frac": 0.25,
        },
        "metrics": {
            "runs": runs,
            "clm_loss": runs["clm"]["loss_end"],
            "mlm_loss": runs["mlm"]["loss_end"],
            "fim_loss": runs["fim"]["loss_end"],
            "n_targets": n_targets,
            "pack_mask_check": pack_check,
            "boundary_note": "三种目标的有效位置集合不同，损失绝对值不可直接比较；本实验只验证掩码计数、训练可下降与 packing 阻断跨文档注意力。MLM 采用双向可见的 mask-only 替换；FIM 采用标准 PSM 重排，后缀作为条件可见、待生成中间段不可见。",
        },
        "assertions": assertions,
        "figures": [str(fig_path.relative_to(ROOT))],
        "runtime_sec": runtime,
    }
    write_json(ROOT / "outputs" / "v02" / "ch04.json", result)
    return result


def _fim_visibility_ok(examples: list[dict[str, Any]]) -> bool:
    for ex in examples:
        ctx = (ex["prefix"] + ex["suffix"] if ex["mode"] == "psm" else ex["suffix"] + ex["prefix"])
        ctx = ctx + [ex["special_ids"]["fim_middle"]]
        mid = ex["middle"]
        expected_input = ctx + mid[:-1]
        expected_targets = ctx[1:] + mid
        expected_mask = [False] * (len(ctx) - 1) + [True] * len(mid)
        if ex["input_ids"] != expected_input or ex["targets"] != expected_targets:
            return False
        if ex["loss_mask"] != expected_mask:
            return False
    return True


if __name__ == "__main__":
    out = main()
    print(f"2.4 objectives: runtime={out['runtime_sec']:.3f}s, assertions={sum(a['passed'] for a in out['assertions'])}/{len(out['assertions'])}")
    for k, v in out["metrics"]["runs"].items():
        print(f"  {k}: n_targets={v['n_targets']} loss {v['loss_start']:.4f} -> {v['loss_end']:.4f}")
    print("  pack:", out["metrics"]["pack_mask_check"])