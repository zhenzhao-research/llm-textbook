"""SmolLM2-135M 压缩交互试点 前沿锚点 Lab：3.5 `nema2026compression` 的小模型压缩因子消融 CPU 机制试点。

运行：
    LLMBOOK_SMOLLM2_DIR=~/models/smollm2-135m python -m labs.frontier.compression_pilot
输出：outputs/vApp/compression_pilot.json

模型与数据：
- HuggingFaceTB/SmolLM2-135M（base 预训练，Apache-2.0，revision 93efa2f0…，134,515,008 参数）；
  权重按需下载，不进入本仓库/交付 zip；数据卡见 data/open/smollm2_135m/DATA_CARD.md。
- WikiText-2 raw 节选（data/open/wikitext2/train_first8000_raw.txt，CC BY-SA 3.0）；
  3,777 条 len>=40 的行按 80/20 切成 3,021 训练行 / 756 测试行；用 SmolLM2 分词器
  逐行分词并以 EOS id 0 连接；取前 24 个 128-token 块训练 LoRA（3,072 token）、
  前 16 个 128-token 块算 PPL（2,048 token）。

机制（全部在 CPU 上以 PyTorch eager fake quant 完成，不使用 bitsandbytes/GPU）：
1. 基线 FP32 PPL；
2. INT8：per-output-channel weight-only fake quant（INT8-C）与 PyTorch 动态 INT8（per-tensor、
   含激活量化、排除 lm_head）两种实现粒度；
3. NF4：block=64、absmax FP32 的 QLoRA NF4 码本 fake quant；
4. L1 非结构化剪枝：全局删去 25% 最小 |w|（稠密张量保留形状/存储，不宣称实际加速）；
5. 量化/剪枝顺序：NF4→prune、prune→NF4、INT8→prune、prune→INT8；
6. LoRA 对照（r=8, alpha=16, 6 步 AdamW lr=3e-4, batch=4×128 token, seed=49）：
   只 LoRA、prune+LoRA、NF4+LoRA、NF4→prune+LoRA、prune→NF4+LoRA。

边界：这是 135M 单模型、单 seed、2,048 token 的机制切面，不是原论文 2.7B–7B、72 配置 +
48 顺序分析的全量复现；fake quant 不是真实低比特 kernel，非结构化剪枝没有真实内存/时延收益；
不是 benchmark 准确率、不是生产部署结论；数据卡见 data/open/smollm2_135m/DATA_CARD.md。
"""

from __future__ import annotations

import copy
import gc
import hashlib
import math
import os
import time
from pathlib import Path
from typing import Any

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs/vApp/compression_pilot.json"
WIKITEXT_PATH = ROOT / "data/open/wikitext2/train_first8000_raw.txt"
MODEL_ID = "HuggingFaceTB/SmolLM2-135M"
MODEL_REVISION = "93efa2f097d58c2a74874c7e644dbc9b0cee75a2"
MODEL_LICENSE = "Apache-2.0"
MODEL_PARAMS_EXPECTED = 134_515_008
SEED = 49
LORA_SEED = 49
SEQ_LEN = 128
N_TRAIN_BLOCKS = 24
N_EVAL_BLOCKS = 16
PRUNE_FRAC = 0.25
NF4_BLOCK = 64
LORA_STEPS = 6
LORA_BATCH = 4
LORA_LR = 3e-4
LORA_R = 8
LORA_ALPHA = 16
LORA_TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]

EXPECTED_DATA_SHA256 = "4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b"
EXPECTED_MODEL_SHA256 = {
    "model.safetensors": "80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1",
    "config.json": "1d556eab73b69c7f11f64c557a2f9c6f440bd4c6b89bb2584a6b498c92603843",
    "tokenizer.json": "9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c",
}

# QLoRA (Dettmers et al.) NF4 16-level codebook, sorted.
NF4_CODEBOOK = torch.tensor(
    [
        -1.0,
        -0.6961928009986877,
        -0.5250730514526367,
        -0.39491748809814453,
        -0.28444138169288635,
        -0.18477343022823334,
        -0.09105003625154495,
        0.0,
        0.07958029955625534,
        0.16093020141124725,
        0.24611230194568634,
        0.33791524171829224,
        0.44070982933044434,
        0.5626170039176941,
        0.7229568362236023,
        1.0,
    ],
    dtype=torch.float32,
)
NF4_MIDPOINTS = (NF4_CODEBOOK[:-1] + NF4_CODEBOOK[1:]) / 2.0

# 14 个配置：9 个压缩/顺序配置 + 5 个 LoRA 对照配置（其中 lora_only_fp32 为对照）。
CONFIGS: list[dict[str, Any]] = [
    {"name": "baseline_fp32", "ops": [], "lora": False},
    {"name": "int8_per_channel", "ops": ["int8_channel"], "lora": False},
    {"name": "int8_dynamic_cpu", "ops": ["int8_dynamic"], "lora": False},
    {"name": "prune25_l1", "ops": ["prune25_l1"], "lora": False},
    {"name": "nf4_b64", "ops": ["nf4_b64"], "lora": False},
    {"name": "nf4_then_prune25", "ops": ["nf4_b64", "prune25_l1"], "lora": False},
    {"name": "prune25_then_nf4", "ops": ["prune25_l1", "nf4_b64"], "lora": False},
    {"name": "int8_channel_then_prune25", "ops": ["int8_channel", "prune25_l1"], "lora": False},
    {"name": "prune25_then_int8_channel", "ops": ["prune25_l1", "int8_channel"], "lora": False},
    {"name": "lora_only_fp32", "ops": [], "lora": True},
    {"name": "prune25_then_lora", "ops": ["prune25_l1"], "lora": True},
    {"name": "nf4_then_lora", "ops": ["nf4_b64"], "lora": True},
    {
        "name": "nf4_then_prune25_then_lora",
        "ops": ["nf4_b64", "prune25_l1"],
        "lora": True,
    },
    {
        "name": "prune25_then_nf4_then_lora",
        "ops": ["prune25_l1", "nf4_b64"],
        "lora": True,
    },
]

# 压缩后 LoRA 配置对应的“不加 LoRA”压缩基线，用于算恢复幅度。
LORA_BASE_MAP = {
    "lora_only_fp32": "baseline_fp32",
    "prune25_then_lora": "prune25_l1",
    "nf4_then_lora": "nf4_b64",
    "nf4_then_prune25_then_lora": "nf4_then_prune25",
    "prune25_then_nf4_then_lora": "prune25_then_nf4",
}


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


def _r(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_model_dir() -> Path:
    """优先用 LLMBOOK_SMOLLM2_DIR，再试本机固定缓存；否则按固定 revision 下载。"""
    candidates = []
    env = os.environ.get("LLMBOOK_SMOLLM2_DIR")
    if env:
        candidates.append(Path(env))
    candidates.append(Path(os.environ.get("LLMBOOK_MODELS_DIR", str(Path.home() / "models"))) / "smollm2-135m")
    for p in candidates:
        if (p / "model.safetensors").exists():
            return p
    from huggingface_hub import snapshot_download

    p = snapshot_download(repo_id=MODEL_ID, revision=MODEL_REVISION)
    return Path(p)


def load_wikitext_lines() -> tuple[list[str], list[str]]:
    lines = [
        ln.strip()
        for ln in WIKITEXT_PATH.read_text(encoding="utf-8").splitlines()
        if len(ln.strip()) >= 40
    ]
    cut = int(len(lines) * 0.80)
    return lines[:cut], lines[cut:]


def encode_lines(tokenizer: Any, lines: list[str]) -> torch.Tensor:
    """逐行分词并加一个 EOS（id=0）作为行间分隔，避免一次性编码超长告警。"""
    ids: list[int] = []
    eos = int(tokenizer.eos_token_id)
    for i in range(0, len(lines), 256):
        enc = tokenizer(lines[i : i + 256], add_special_tokens=False)["input_ids"]
        for row in enc:
            ids.extend(int(x) for x in row)
            ids.append(eos)
    return torch.tensor(ids, dtype=torch.long)


def iter_linears_except_lm_head(model: Any):
    for name, mod in model.named_modules():
        if isinstance(mod, torch.nn.Linear) and name != "lm_head":
            yield name, mod


def linear_weight_stats(model: Any) -> dict[str, float | int]:
    numel = out_ch = blocks = zero = 0
    for _, mod in iter_linears_except_lm_head(model):
        w = mod.weight
        numel += w.numel()
        out_ch += int(w.shape[0])
        blocks += int(math.ceil(w.numel() / float(NF4_BLOCK)))
        zero += int((w == 0).sum().item())
    return {
        "linear_weight_numel": int(numel),
        "linear_out_channels": int(out_ch),
        "nf4_block_count": int(blocks),
        "linear_zero_numel": int(zero),
        "linear_zero_fraction": _r(zero / max(1, numel), 6),
    }


def nominal_weight_mb(ops: list[str], stats: dict[str, float | int]) -> dict[str, float]:
    numel = int(stats["linear_weight_numel"])
    out_ch = int(stats["linear_out_channels"])
    blocks = int(stats["nf4_block_count"])
    bf16 = numel * 2 / 1e6
    int8 = (numel * 1 + out_ch * 4) / 1e6
    nf4 = (numel * 0.5 + blocks * 4) / 1e6
    if "nf4_b64" in ops:
        quant = nf4
    elif "int8_channel" in ops or "int8_dynamic" in ops:
        quant = int8
    else:
        quant = bf16
    return {
        "bf16_linear_weights_mb": _r(bf16, 3),
        "int8_per_channel_linear_weights_mb": _r(int8, 3),
        "nf4_b64_linear_weights_mb": _r(nf4, 3),
        "dense_fp32_torch_tensor_mb": _r(numel * 4 / 1e6, 3),
        "nominal_linear_weights_mb": _r(quant, 3),
    }


def apply_int8_per_channel(model: Any) -> None:
    """Per-output-channel symmetric INT8 weight-only fake quant (exclude lm_head)."""
    with torch.no_grad():
        for _, mod in iter_linears_except_lm_head(model):
            w = mod.weight.data
            scale = w.abs().amax(dim=1, keepdim=True).clamp_min(1e-8) / 127.0
            mod.weight.data.copy_(torch.round(w / scale).clamp(-127, 127) * scale)


def apply_int8_dynamic(model: Any) -> None:
    """PyTorch CPU dynamic INT8 (per-tensor, includes activation quant; exclude lm_head)."""
    qc = torch.ao.quantization.default_dynamic_qconfig
    for name, mod in list(model.named_modules()):
        if isinstance(mod, torch.nn.Linear) and name != "lm_head":
            mod.qconfig = qc
            parent_name, _, child = name.rpartition(".")
            parent = model.get_submodule(parent_name) if parent_name else model
            setattr(parent, child, torch.ao.nn.quantized.dynamic.Linear.from_float(mod))


def apply_nf4(model: Any, block: int = NF4_BLOCK) -> None:
    """Blockwise NF4 fake quant with QLoRA 16-level codebook (exclude lm_head)."""
    with torch.no_grad():
        for _, mod in iter_linears_except_lm_head(model):
            w = mod.weight.data
            shp = w.shape
            flat = w.reshape(-1)
            n = flat.numel()
            nb = int(math.ceil(n / float(block)))
            pad = nb * block - n
            if pad:
                flat = torch.cat([flat, flat.new_zeros(pad)])
            b = flat.view(nb, block)
            absmax = b.abs().amax(dim=1, keepdim=True).clamp_min(1e-8)
            norm = b / absmax
            idx = torch.bucketize(norm, NF4_MIDPOINTS)
            q = NF4_CODEBOOK[idx] * absmax
            mod.weight.data.copy_(q.reshape(-1)[:n].view(shp))


def apply_prune25(model: Any, frac: float = PRUNE_FRAC) -> float:
    """Global L1 unstructured prune: zero smallest |w| across all non-lm_head linears."""
    with torch.no_grad():
        all_abs = torch.cat([mod.weight.data.abs().reshape(-1) for _, mod in iter_linears_except_lm_head(model)])
        k = max(1, int(all_abs.numel() * frac))
        th = float(torch.kthvalue(all_abs, k).values.item())
        for _, mod in iter_linears_except_lm_head(model):
            w = mod.weight.data
            mod.weight.data.mul_(w.abs() > th)
    return th


def apply_op(model: Any, op: str) -> dict[str, Any]:
    if op == "int8_channel":
        apply_int8_per_channel(model)
        return {"op": op, "detail": "per-output-channel symmetric weight-only fake quant"}
    if op == "int8_dynamic":
        apply_int8_dynamic(model)
        return {"op": op, "detail": "PyTorch CPU dynamic INT8 per-tensor incl. activation quant"}
    if op == "nf4_b64":
        apply_nf4(model, NF4_BLOCK)
        return {"op": op, "detail": "blockwise NF4 codebook fake quant, block=64, absmax fp32"}
    if op == "prune25_l1":
        th = apply_prune25(model)
        return {"op": op, "detail": f"global L1 unstructured 25% prune; |w| threshold={th:.6g}"}
    raise ValueError(f"unknown op: {op}")


@torch.no_grad()
def eval_ppl(model: Any, blocks: torch.Tensor) -> tuple[float, float, list[float], float]:
    model.eval()
    t0 = time.perf_counter()
    losses: list[float] = []
    for b in blocks:
        x = b.unsqueeze(0)
        losses.append(float(model(input_ids=x, labels=x).loss.detach()))
    dt = round(time.perf_counter() - t0, 3)
    mean_loss = sum(losses) / len(losses)
    return math.exp(mean_loss), mean_loss, losses, dt


def train_lora(model: Any, train_blocks: torch.Tensor) -> tuple[Any, list[float], int]:
    torch.manual_seed(LORA_SEED)
    cfg = LoraConfig(
        r=LORA_R,
        lora_alpha=LORA_ALPHA,
        lora_dropout=0.0,
        target_modules=LORA_TARGETS,
        task_type="CAUSAL_LM",
        bias="none",
    )
    pm = get_peft_model(model, cfg)
    pm.train()
    params = [p for p in pm.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=LORA_LR)
    losses: list[float] = []
    for step in range(LORA_STEPS):
        b = train_blocks[step * LORA_BATCH : (step + 1) * LORA_BATCH]
        out = pm(input_ids=b, labels=b)
        out.loss.backward()
        opt.step()
        opt.zero_grad(set_to_none=True)
        losses.append(_r(float(out.loss.detach()), 6))
    pm.eval()
    return pm, losses, int(sum(p.numel() for p in params))


def main() -> dict[str, Any]:
    t_all = time.perf_counter()
    torch.set_num_threads(min(4, os.cpu_count() or 1))

    # ---------- 1. 数据与模型来源 ----------
    if _sha256_file(WIKITEXT_PATH) != EXPECTED_DATA_SHA256:
        raise RuntimeError("WikiText-2 excerpt SHA-256 mismatch")
    train_lines, test_lines = load_wikitext_lines()
    tokenizer = AutoTokenizer.from_pretrained(str(resolve_model_dir()))
    train_ids = encode_lines(tokenizer, train_lines)
    test_ids = encode_lines(tokenizer, test_lines)
    train_blocks = train_ids[: N_TRAIN_BLOCKS * SEQ_LEN].view(N_TRAIN_BLOCKS, SEQ_LEN)
    eval_blocks = test_ids[: N_EVAL_BLOCKS * SEQ_LEN].view(N_EVAL_BLOCKS, SEQ_LEN)

    model_dir = resolve_model_dir()
    observed_model_sha = {name: _sha256_file(model_dir / name) for name in EXPECTED_MODEL_SHA256}
    model_ok = all(observed_model_sha[k] == EXPECTED_MODEL_SHA256[k] for k in EXPECTED_MODEL_SHA256)
    if not model_ok:
        raise RuntimeError(f"SmolLM2-135M file SHA-256 mismatch: {observed_model_sha}")

    base = AutoModelForCausalLM.from_pretrained(str(model_dir), dtype=torch.float32)
    base.eval()
    n_params = int(sum(p.numel() for p in base.parameters()))
    stats = linear_weight_stats(base)
    provenance = {
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "model_license": MODEL_LICENSE,
        "model_dir": str(model_dir),
        "model_files_sha256": observed_model_sha,
        "model_params": n_params,
        "model_config": {
            "num_hidden_layers": int(base.config.num_hidden_layers),
            "hidden_size": int(base.config.hidden_size),
            "num_attention_heads": int(base.config.num_attention_heads),
            "num_key_value_heads": int(base.config.num_key_value_heads),
            "vocab_size": int(base.config.vocab_size),
            "tie_word_embeddings": bool(base.config.tie_word_embeddings),
        },
        "linear_stats": stats,
        "nominal_weight_mb": nominal_weight_mb([], stats),
        "data": {
            "path": "data/open/wikitext2/train_first8000_raw.txt",
            "license": "CC BY-SA 3.0",
            "sha256": EXPECTED_DATA_SHA256,
            "lines_kept": len(train_lines) + len(test_lines),
            "train_lines": len(train_lines),
            "test_lines": len(test_lines),
            "filter": "len(line.strip()) >= 40",
            "split": "first 80% train / last 20% test",
            "train_tokens": int(train_ids.numel()),
            "test_tokens": int(test_ids.numel()),
            "train_blocks": N_TRAIN_BLOCKS,
            "eval_blocks": N_EVAL_BLOCKS,
            "seq_len": SEQ_LEN,
            "train_tokens_used": int(train_blocks.numel()),
            "eval_tokens_used": int(eval_blocks.numel()),
            "tokenization": "per-line tokenization + EOS id 0 between lines; no extra bos",
        },
    }

    # ---------- 2. 逐个配置运行 ----------
    results: dict[str, Any] = {}
    for spec in CONFIGS:
        name = spec["name"]
        ops = list(spec["ops"])
        is_lora = bool(spec["lora"])
        t0 = time.perf_counter()
        if name == "baseline_fp32":
            m = base
            apply_details: list[dict[str, Any]] = []
            prune_threshold = None
        else:
            m = copy.deepcopy(base)
            apply_details = []
            prune_threshold = None
            for op in ops:
                d = apply_op(m, op)
                if op == "prune25_l1":
                    prune_threshold = d.get("detail")
                apply_details.append(d)
        if "int8_dynamic" in ops:
            stats_cfg = {"linear_zero_fraction": None, "linear_zero_numel": None}
        else:
            stats_cfg = linear_weight_stats(m)
        lora_info: dict[str, Any] | None = None
        if is_lora:
            m, train_losses, trainable = train_lora(m, train_blocks)
            lora_info = {
                "r": LORA_R,
                "alpha": LORA_ALPHA,
                "target_modules": LORA_TARGETS,
                "steps": LORA_STEPS,
                "batch": LORA_BATCH,
                "seq_len": SEQ_LEN,
                "lr": LORA_LR,
                "seed": LORA_SEED,
                "trainable_params": trainable,
                "adapter_fp32_mb": _r(trainable * 4 / 1e6, 3),
                "train_losses": train_losses,
                "final_train_loss": train_losses[-1] if train_losses else None,
            }
        ppl, mean_loss, per_block_loss, eval_sec = eval_ppl(m, eval_blocks)
        entry: dict[str, Any] = {
            "name": name,
            "ops": ops,
            "lora": is_lora,
            "apply_details": apply_details,
            "prune_threshold_detail": prune_threshold,
            "ppl": _r(ppl, 6),
            "mean_nll": _r(mean_loss, 6),
            "per_block_loss": [_r(x, 6) for x in per_block_loss],
            "zero_fraction": stats_cfg["linear_zero_fraction"],
            "linear_zero_numel": stats_cfg["linear_zero_numel"],
            "nominal_weight_mb": nominal_weight_mb(ops, stats),
            "eval_seconds": eval_sec,
            "runtime_sec": _r(time.perf_counter() - t0, 3),
        }
        if lora_info is not None:
            entry["lora"] = lora_info
            # 用 dict 的 lora 字段保持 Bool 语义会丢失细节；另设 lora_applied。
            entry["lora_applied"] = True
        else:
            entry["lora_applied"] = False
        results[name] = entry
        if m is not base:
            del m
            gc.collect()
        zf = entry["zero_fraction"]
        zf_s = "n/a" if zf is None else f"{zf:.4f}"
        print(
            f"  {name}: ppl={entry['ppl']:.4f} zero={zf_s} "
            f"eval={eval_sec:.1f}s total={entry['runtime_sec']:.1f}s",
            flush=True,
        )

    # `lora` 在 CONFIGS 里是 bool，但输出里为了保留细节改成了 dict + lora_applied；
    # 这里把所有非 LoRA 配置显式写成 lora=None 统一 schema。
    for e in results.values():
        if not e.get("lora_applied"):
            e["lora"] = None

    base_ppl = results["baseline_fp32"]["ppl"]
    for e in results.values():
        e["delta_ppl_vs_base"] = _r(e["ppl"] - base_ppl, 6)
        e["delta_pct_vs_base"] = _r(100.0 * (e["ppl"] / base_ppl - 1.0), 3)

    # 顺序差、组合放大、LoRA 对照。
    name_to_ppl = {k: v["ppl"] for k, v in results.items()}
    order_nf4 = {
        "nf4_then_prune25": name_to_ppl["nf4_then_prune25"],
        "prune25_then_nf4": name_to_ppl["prune25_then_nf4"],
        "abs_diff": _r(abs(name_to_ppl["nf4_then_prune25"] - name_to_ppl["prune25_then_nf4"]), 6),
        "rel_diff_pct": _r(
            100.0 * abs(name_to_ppl["nf4_then_prune25"] - name_to_ppl["prune25_then_nf4"])
            / max(name_to_ppl["nf4_then_prune25"], name_to_ppl["prune25_then_nf4"]),
            3,
        ),
    }
    order_int8 = {
        "int8_channel_then_prune25": name_to_ppl["int8_channel_then_prune25"],
        "prune25_then_int8_channel": name_to_ppl["prune25_then_int8_channel"],
        "abs_diff": _r(
            abs(name_to_ppl["int8_channel_then_prune25"] - name_to_ppl["prune25_then_int8_channel"]), 6
        ),
    }
    lora_only = name_to_ppl["lora_only_fp32"]
    lora_controls: dict[str, Any] = {}
    for lora_name, base_name in LORA_BASE_MAP.items():
        if lora_name == "lora_only_fp32":
            continue
        p_base = name_to_ppl[base_name]
        p_lora = name_to_ppl[lora_name]
        lora_controls[lora_name] = {
            "compressed_base": base_name,
            "ppl_compressed_base": p_base,
            "ppl_compressed_plus_lora": p_lora,
            "ppl_reduction_vs_base": _r(p_base - p_lora, 6),
            "ppl_reduction_pct_vs_base": _r(100.0 * (p_base - p_lora) / p_base, 3),
            "gap_vs_lora_only_ppl": _r(p_lora - lora_only, 6),
            "gap_vs_lora_only_pct": _r(100.0 * (p_lora / lora_only - 1.0), 3),
            "still_above_fp32_baseline": bool(p_lora > base_ppl),
        }

    # ---------- 3. 断言 ----------
    assertions: list[dict[str, Any]] = []
    assertions.append(
        _ok(
            "model_and_data_provenance",
            model_ok
            and n_params == MODEL_PARAMS_EXPECTED
            and len(train_lines) == 3021
            and len(test_lines) == 756
            and int(train_ids.numel()) > 100000
            and int(test_ids.numel()) > 20000
            and int(train_blocks.numel()) == 3072
            and int(eval_blocks.numel()) == 2048
            and stats["linear_zero_fraction"] == 0.0,
            {
                "model_params": n_params,
                "lines": [len(train_lines), len(test_lines)],
                "tokens": [int(train_ids.numel()), int(test_ids.numel())],
                "linear_weight_numel": stats["linear_weight_numel"],
                "linear_zero_fraction": stats["linear_zero_fraction"],
            },
        )
    )
    assertions.append(
        _ok(
            "baseline_ppl_sanity",
            15.0 < base_ppl < 30.0,
            {"baseline_ppl": base_ppl, "expected_band": [15.0, 30.0]},
        )
    )
    assertions.append(
        _ok(
            "int8_per_channel_near_lossless_relative_to_nf4_and_prune",
            results["int8_per_channel"]["delta_pct_vs_base"] < 5.0
            and results["int8_per_channel"]["ppl"] < results["nf4_b64"]["ppl"]
            and results["int8_per_channel"]["ppl"] < results["prune25_l1"]["ppl"],
            {
                "int8_per_channel_delta_pct": results["int8_per_channel"]["delta_pct_vs_base"],
                "int8_dynamic_delta_pct": results["int8_dynamic_cpu"]["delta_pct_vs_base"],
                "nf4_delta_pct": results["nf4_b64"]["delta_pct_vs_base"],
                "prune25_delta_pct": results["prune25_l1"]["delta_pct_vs_base"],
            },
        )
    )
    assertions.append(
        _ok(
            "nf4_plus_prune_materially_worse_and_order_sensitive",
            results["nf4_then_prune25"]["ppl"] > 45.0
            and results["prune25_then_nf4"]["ppl"] > 45.0
            and results["nf4_then_prune25"]["ppl"] > results["nf4_b64"]["ppl"] + 10.0
            and results["nf4_then_prune25"]["ppl"] > results["prune25_l1"]["ppl"] + 10.0
            and order_nf4["abs_diff"] > 0.5,
            {
                "nf4_then_prune25": results["nf4_then_prune25"]["ppl"],
                "prune25_then_nf4": results["prune25_then_nf4"]["ppl"],
                "nf4": results["nf4_b64"]["ppl"],
                "prune25": results["prune25_l1"]["ppl"],
                "order_abs_diff": order_nf4["abs_diff"],
                "order_rel_diff_pct": order_nf4["rel_diff_pct"],
            },
        )
    )
    assertions.append(
        _ok(
            "int8_plus_prune_stays_close_to_prune_alone",
            abs(results["int8_channel_then_prune25"]["ppl"] / results["prune25_l1"]["ppl"] - 1.0) < 0.01
            and abs(results["prune25_then_int8_channel"]["ppl"] / results["prune25_l1"]["ppl"] - 1.0) < 0.01
            and order_int8["abs_diff"] < 1.0,
            {
                "prune25": results["prune25_l1"]["ppl"],
                "int8_then_prune25": results["int8_channel_then_prune25"]["ppl"],
                "prune25_then_int8": results["prune25_then_int8_channel"]["ppl"],
                "order_abs_diff": order_int8["abs_diff"],
            },
        )
    )
    lora_only_gain_pct = 100.0 * (base_ppl - lora_only) / base_ppl
    assertions.append(
        _ok(
            "lora_only_is_a_modest_control",
            lora_only < base_ppl
            and 0.5 < lora_only_gain_pct < 10.0
            and results["lora_only_fp32"]["lora"]["trainable_params"] == 2_442_240,
            {
                "lora_only_ppl": lora_only,
                "lora_only_gain_pct": _r(lora_only_gain_pct, 3),
                "lora_only_trainable_params": results["lora_only_fp32"]["lora"]["trainable_params"],
            },
        )
    )
    lora_ok = all(
        v["ppl_compressed_plus_lora"] < v["ppl_compressed_base"] for v in lora_controls.values()
    )
    lora_gap_ok = all(v["gap_vs_lora_only_ppl"] > 0 for v in lora_controls.values())
    assertions.append(
        _ok(
            "lora_recovery_improves_compressed_but_residual_gap_persists",
            lora_ok and lora_gap_ok,
            {
                "lora_controls": lora_controls,
                "lora_only_gain_pct": _r(lora_only_gain_pct, 3),
            },
        )
    )

    all_passed = all(a["passed"] for a in assertions)
    probe_result = {
        "anchor_id": "nema2026compression",
        "chapter": "3.5",
        "short": "Compression Technique Interactions in Small Language Models: A Factorial Ablation Study",
        "title": "Small-model compression factorial slice on SmolLM2-135M (CPU)",
        "provenance": provenance,
        "configs": results,
        "derived": {
            "baseline_ppl": base_ppl,
            "order_nf4_prune": order_nf4,
            "order_int8_prune": order_int8,
            "lora_only_gain_pct": _r(lora_only_gain_pct, 3),
            "lora_controls": lora_controls,
        },
        "assertions": assertions,
        "boundary": (
            "SmolLM2-135M 压缩交互试点 用真实开源权重 SmolLM2-135M（Apache-2.0，134.5M）做 14 配置 CPU 压缩交互切面："
            "INT8 按通道 fake quant、PyTorch 动态 INT8、NF4 block=64 fake quant、25% 全局 L1 非结构化剪枝、"
            "量化/剪枝顺序与 6 步 LoRA 对照；评测只有 WikiText-2 节选 2,048 token 的 PPL。"
            "不是原论文 2.7B–7B、72+48 配置的全量复现；不是 benchmark 准确率或真实显存/时延测量；"
            "非结构化剪枝在稠密张量中不节省存储/计算；数据卡见 data/open/smollm2_135m/DATA_CARD.md。"
        ),
        "runtime_sec": _r(time.perf_counter() - t_all, 3),
    }
    if not all_passed:
        print("WARNING: not all assertions passed; see JSON", flush=True)

    result = {
        "lab": "compression_pilot",
        "seed": SEED,
        "n_anchors": 1,
        "chapters": ["3.5"],
        "probes": {"nema2026compression": probe_result},
        "assertions_total": len(assertions),
        "assertions_passed": sum(int(a["passed"]) for a in assertions),
        "part_runtime_sec": {"nema2026compression": probe_result["runtime_sec"]},
        "runtime_sec": _r(time.perf_counter() - t_all, 3),
        "boundary_note": (
            "SmolLM2-135M 压缩交互试点 加载 SmolLM2-135M 开源权重 + WikiText-2 节选，在 CPU 上做 3.5 nema2026compression 的"
            "压缩技术因子消融小切面；权重不进入仓库，数据卡见 data/open/smollm2_135m/DATA_CARD.md；"
            "不是论文全量复现或真实部署收益。"
        ),
    }
    write_json(OUT_PATH, result)
    return result


if __name__ == "__main__":
    r = main()
    print(
        f"anchors={r['n_anchors']} assertions={r['assertions_passed']}/{r['assertions_total']} "
        f"runtime={r['runtime_sec']:.2f}s"
    )
    for a in r["probes"]["nema2026compression"]["assertions"]:
        print(f"  [{'PASS' if a['passed'] else 'FAIL'}] {a['name']}: {a.get('detail')}")