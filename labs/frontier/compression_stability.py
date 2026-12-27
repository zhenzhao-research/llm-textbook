"""压缩稳定性实验 补强：3.5 nema2026compression 的多块稳定性、LoRA 多 seed 与 CPU 系统观测。

运行：
    LLMBOOK_SMOLLM2_DIR=~/models/smollm2-135m python -u -m labs.frontier.compression_stability
输出：
    outputs/vApp/compression_stability.json

做什么：
1. 直接重分析 SmolLM2-135M 压缩交互试点 JSON 的 16 个评测块逐块损失（2,048 token），给出每配置块间 SD/95%CI、
   4 折 PPL、对基线逐块配对差与 4 折排序相关性；
2. 对 SmolLM2-135M 压缩交互试点 的 5 个 LoRA 配置补跑 seed=50、51（seed=49 取 SmolLM2-135M 压缩交互试点 冻结 JSON），给 3 seed 汇总；
3. 为 6 个配置各起独立子进程，测实际模型张量字节（`get_memory_footprint`）、进程峰值 RSS、
   128-token prefill 延迟与 16-token 贪心生成耗时；这是同机 CPU 观测，不是生产时延。

边界：不是新锚点，不改变 SmolLM2-135M 压缩交互试点 的 `resolved_in: SmolLM2-135M 压缩交互试点`；不是论文全量复现或 GPU/集群/通信实测；
fake quant 的稠密模型张量内存不会因名义 MB 缩小；LoRA 只补 2 个 seed（共 3 个），仍非大规模统计。
"""

from __future__ import annotations

import argparse
import copy
import gc
import json
import math
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import torch
from scipy import stats as scipy_stats
from transformers import AutoModelForCausalLM, AutoTokenizer

from llmbook.utils.jsonio import write_json
from labs.frontier import compression_pilot as compression_pilot

ROOT = Path(__file__).resolve().parents[2]
COMPRESSION_PILOT_PATH = ROOT / "outputs/vApp/compression_pilot.json"
OUT_PATH = ROOT / "outputs/vApp/compression_stability.json"
LAB = "compression_stability"
SEED = 50
NEW_LORA_SEEDS = [50, 51]
ALL_LORA_SEEDS = [49, 50, 51]
MEASURE_CONFIGS = [
    "baseline_fp32",
    "int8_per_channel",
    "int8_dynamic_cpu",
    "nf4_b64",
    "prune25_l1",
    "nf4_then_prune25",
]
MARKER = "COMPRESSION_STABILITY_MEASURE_JSON "
TT = float(scipy_stats.t.ppf(0.975, df=15))


def _r(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


def _mib_from_status() -> dict[str, float]:
    out: dict[str, float] = {}
    for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
        if line.startswith("VmRSS:"):
            out["rss_mb"] = _r(int(line.split()[1]) / 1024.0, 3)
        if line.startswith("VmHWM:"):
            out["hwm_mb"] = _r(int(line.split()[1]) / 1024.0, 3)
    return out


def _model_mem_mb(model: Any) -> float | None:
    try:
        b = int(model.get_memory_footprint())
        return _r(b / 1e6, 3)
    except Exception:
        return None


def _rank_values(values: list[float]) -> list[int]:
    """1 = lowest PPL (best). No ties expected, tie handled by average rank then rounded."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0] * len(values)
    i = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        avg = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[order[k]] = avg
        i = j
    return ranks


def _spearman(a: list[float], b: list[float]) -> float:
    return float(scipy_stats.spearmanr(a, b).statistic)


def block_stability(compression_pilot: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    configs = compression_pilot["probes"]["nema2026compression"]["configs"]
    base_losses = configs["baseline_fp32"]["per_block_loss"]
    n_blocks = len(base_losses)
    per_config: dict[str, Any] = {}
    paired: dict[str, Any] = {}
    names = list(configs.keys())
    full_ppls: list[float] = []
    for name in names:
        losses = [float(x) for x in configs[name]["per_block_loss"]]
        assert len(losses) == n_blocks
        mean_loss = statistics.fmean(losses)
        sd_loss = statistics.stdev(losses)
        se = sd_loss / math.sqrt(n_blocks)
        lo, hi = mean_loss - TT * se, mean_loss + TT * se
        ppls = [math.exp(x) for x in losses]
        folds = [math.exp(statistics.fmean(losses[i : i + 4])) for i in range(0, n_blocks, 4)]
        full_ppl = math.exp(mean_loss)
        full_ppls.append(full_ppl)
        per_config[name] = {
            "mean_nll": _r(mean_loss, 6),
            "ppl_from_mean_loss": _r(full_ppl, 6),
            "loss_sd_across_blocks": _r(sd_loss, 6),
            "loss_se": _r(se, 6),
            "ci95_nll_low": _r(lo, 6),
            "ci95_nll_high": _r(hi, 6),
            "ci95_ppl_low": _r(math.exp(lo), 6),
            "ci95_ppl_high": _r(math.exp(hi), 6),
            "per_block_ppl_min": _r(min(ppls), 6),
            "per_block_ppl_median": _r(statistics.median(ppls), 6),
            "per_block_ppl_max": _r(max(ppls), 6),
            "fold_ppl": [_r(x, 6) for x in folds],
            "fold_spread_pct": _r(100.0 * (max(folds) - min(folds)) / min(folds), 3),
        }
        if name != "baseline_fp32":
            diffs = [l - b for l, b in zip(losses, base_losses)]
            md = statistics.fmean(diffs)
            sd = statistics.stdev(diffs)
            se_d = sd / math.sqrt(n_blocks)
            dlo, dhi = md - TT * se_d, md + TT * se_d
            paired[name] = {
                "mean_delta_nll_vs_base": _r(md, 6),
                "delta_nll_sd_across_blocks": _r(sd, 6),
                "delta_nll_ci95_low": _r(dlo, 6),
                "delta_nll_ci95_high": _r(dhi, 6),
                "delta_ppl_pct_geomean": _r(100.0 * (math.exp(md) - 1.0), 3),
                "blocks_cfg_worse_than_base": int(sum(1 for d in diffs if d > 0)),
                "blocks_cfg_better_than_base": int(sum(1 for d in diffs if d < 0)),
                "ci95_excludes_zero": bool(dlo > 0 or dhi < 0),
            }
    full_ranks = _rank_values(full_ppls)
    fold_ppls = {name: per_config[name]["fold_ppl"] for name in names}
    fold_spearman = []
    for fi in range(4):
        fvals = [fold_ppls[name][fi] for name in names]
        fold_spearman.append(_r(_spearman(full_ppls, fvals), 6))
    relations = {
        "int8_per_channel_near_baseline": 0,
        "nf4_below_prune25": 0,
        "nf4_plus_prune_worse_than_both": 0,
        "int8_plus_prune_within_1pct_of_prune": 0,
        "lora_only_below_baseline": 0,
    }
    for fi in range(4):
        f = {name: fold_ppls[name][fi] for name in names}
        relations["int8_per_channel_near_baseline"] += int(
            0.98 <= f["int8_per_channel"] / f["baseline_fp32"] <= 1.03
        )
        relations["nf4_below_prune25"] += int(f["nf4_b64"] < f["prune25_l1"])
        relations["nf4_plus_prune_worse_than_both"] += int(
            f["nf4_then_prune25"] > f["nf4_b64"] and f["nf4_then_prune25"] > f["prune25_l1"]
        )
        relations["int8_plus_prune_within_1pct_of_prune"] += int(
            abs(f["int8_channel_then_prune25"] / f["prune25_l1"] - 1.0) < 0.01
        )
        relations["lora_only_below_baseline"] += int(f["lora_only_fp32"] < f["baseline_fp32"])
    out = {
        "source": "outputs/vApp/compression_pilot.json#probes.nema2026compression.configs.*.per_block_loss",
        "n_blocks": n_blocks,
        "seq_len": compression_pilot["probes"]["nema2026compression"]["provenance"]["data"]["seq_len"],
        "eval_tokens": n_blocks * compression_pilot["probes"]["nema2026compression"]["provenance"]["data"]["seq_len"],
        "fold_definition": "4 个连续块（512 token）为一折，共 4 折",
        "t_critical_95": _r(TT, 6),
        "per_config": per_config,
        "full_ranking": [
            {"rank": full_ranks[i], "name": names[i], "ppl": _r(full_ppls[i], 6)}
            for i in sorted(range(len(names)), key=lambda i: full_ppls[i])
        ],
        "fold_spearman_vs_full": fold_spearman,
        "fold_spearman_min": _r(min(fold_spearman), 6),
        "fold_spearman_mean": _r(statistics.fmean(fold_spearman), 6),
        "key_relation_folds_true": relations,
        "key_relation_folds_total": 4,
    }
    return out, paired


def _load_blocks() -> tuple[Any, torch.Tensor, torch.Tensor]:
    model_dir = compression_pilot.resolve_model_dir()
    tokenizer = AutoTokenizer.from_pretrained(str(model_dir))
    train_lines, test_lines = compression_pilot.load_wikitext_lines()
    train_ids = compression_pilot.encode_lines(tokenizer, train_lines)
    test_ids = compression_pilot.encode_lines(tokenizer, test_lines)
    train_blocks = train_ids[: compression_pilot.N_TRAIN_BLOCKS * compression_pilot.SEQ_LEN].view(compression_pilot.N_TRAIN_BLOCKS, compression_pilot.SEQ_LEN)
    eval_blocks = test_ids[: compression_pilot.N_EVAL_BLOCKS * compression_pilot.SEQ_LEN].view(compression_pilot.N_EVAL_BLOCKS, compression_pilot.SEQ_LEN)
    return tokenizer, train_blocks, eval_blocks


def lora_seed_sweep(compression_pilot_doc: dict[str, Any]) -> dict[str, Any]:
    tokenizer, train_blocks, eval_blocks = _load_blocks()
    del tokenizer
    base = AutoModelForCausalLM.from_pretrained(str(compression_pilot.resolve_model_dir()), dtype=torch.float32)
    base.eval()
    configs = compression_pilot_doc["probes"]["nema2026compression"]["configs"]
    lora_names = [n for n, c in configs.items() if c.get("lora_applied")]
    seed_results: dict[str, dict[str, Any]] = {"49": {}}
    for name in lora_names:
        c = configs[name]
        seed_results["49"][name] = {
            "ppl": c["ppl"],
            "final_train_loss": c["lora"]["final_train_loss"],
            "trainable_params": c["lora"]["trainable_params"],
            "source": "SmolLM2-135M 压缩交互试点 frozen JSON",
        }
    specs = {s["name"]: s for s in compression_pilot.CONFIGS}
    for seed in NEW_LORA_SEEDS:
        seed_results[str(seed)] = {}
        for name in lora_names:
            spec = specs[name]
            m = copy.deepcopy(base)
            for op in spec["ops"]:
                compression_pilot.apply_op(m, op)
            t0 = time.perf_counter()
            compression_pilot.LORA_SEED = seed
            m, train_losses, trainable = compression_pilot.train_lora(m, train_blocks)
            ppl, mean_loss, per_block, eval_sec = compression_pilot.eval_ppl(m, eval_blocks)
            seed_results[str(seed)][name] = {
                "ppl": _r(ppl, 6),
                "mean_nll": _r(mean_loss, 6),
                "per_block_loss": [_r(x, 6) for x in per_block],
                "final_train_loss": train_losses[-1],
                "trainable_params": trainable,
                "runtime_sec": _r(time.perf_counter() - t0, 3),
                "source": "压缩稳定性实验 rerun",
            }
            print(f"  lora seed={seed} {name}: ppl={ppl:.4f}", flush=True)
            del m
            gc.collect()
    compression_pilot.LORA_SEED = 49
    del base
    gc.collect()
    base_ppl = float(configs["baseline_fp32"]["ppl"])
    base_ppl_map = {n: float(configs[n]["ppl"]) for n in configs}
    lora_base_map = {n: (None if n == "lora_only_fp32" else compression_pilot.LORA_BASE_MAP[n]) for n in lora_names}
    summary: dict[str, Any] = {}
    for name in lora_names:
        vals = [float(seed_results[str(s)][name]["ppl"]) for s in ALL_LORA_SEEDS]
        sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
        item: dict[str, Any] = {
            "ppl_by_seed": {str(s): _r(seed_results[str(s)][name]["ppl"], 6) for s in ALL_LORA_SEEDS},
            "mean_ppl": _r(statistics.fmean(vals), 6),
            "sd_ppl": _r(sd, 6),
            "min_ppl": _r(min(vals), 6),
            "max_ppl": _r(max(vals), 6),
            "all_above_fp32_baseline": bool(all(v > base_ppl for v in vals)),
            "all_below_fp32_baseline": bool(all(v < base_ppl for v in vals)),
        }
        if name == "lora_only_fp32":
            item["gain_pct_by_seed"] = {
                str(s): _r(100.0 * (base_ppl - float(seed_results[str(s)][name]["ppl"])) / base_ppl, 3)
                for s in ALL_LORA_SEEDS
            }
            item["gain_sign_stable"] = bool(all(seed_results[str(s)][name]["ppl"] < base_ppl for s in ALL_LORA_SEEDS))
        else:
            bname = lora_base_map[name]
            bp = base_ppl_map[bname]
            item["compressed_base"] = bname
            item["compressed_base_ppl"] = _r(bp, 6)
            item["reduction_pct_by_seed_vs_compressed"] = {
                str(s): _r(100.0 * (bp - float(seed_results[str(s)][name]["ppl"])) / bp, 3)
                for s in ALL_LORA_SEEDS
            }
            item["all_below_compressed_base"] = bool(
                all(seed_results[str(s)][name]["ppl"] < bp for s in ALL_LORA_SEEDS)
            )
            lora_only_vals = [float(seed_results[str(s)]["lora_only_fp32"]["ppl"]) for s in ALL_LORA_SEEDS]
            gaps = [float(seed_results[str(s)][name]["ppl"]) - lv for s, lv in zip(ALL_LORA_SEEDS, lora_only_vals)]
            item["gap_vs_lora_only_ppl_mean"] = _r(statistics.fmean(gaps), 6)
            item["gap_vs_lora_only_ppl_min"] = _r(min(gaps), 6)
            item["gap_vs_lora_only_ppl_max"] = _r(max(gaps), 6)
            item["all_above_lora_only"] = bool(all(g > 0 for g in gaps))
        summary[name] = item
    return {
        "baseline_fp32_ppl": _r(base_ppl, 6),
        "seeds": ALL_LORA_SEEDS,
        "new_seeds_rerun": NEW_LORA_SEEDS,
        "seed49_source": "SmolLM2-135M 压缩交互试点 frozen JSON; seeds 50/51 rerun with same code path",
        "n_configs": len(lora_names),
        "raw": seed_results,
        "summary": summary,
    }


def measure_worker(name: str) -> dict[str, Any]:
    t_all = time.perf_counter()
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    torch.manual_seed(SEED)
    spec = {s["name"]: s for s in compression_pilot.CONFIGS}[name]
    if spec.get("lora"):
        raise ValueError("system measurement only for non-LoRA configs")
    start = _mib_from_status()
    model_dir = compression_pilot.resolve_model_dir()
    tokenizer, train_blocks, eval_blocks = _load_blocks()
    del train_blocks, tokenizer
    model = AutoModelForCausalLM.from_pretrained(str(model_dir), dtype=torch.float32)
    model.eval()
    after_load = _mib_from_status()
    mem_load = _model_mem_mb(model)
    for op in spec["ops"]:
        compression_pilot.apply_op(model, op)
    after_apply = _mib_from_status()
    mem_after_apply = _model_mem_mb(model)

    x = eval_blocks[0:1]
    with torch.no_grad():
        _ = model(input_ids=x, labels=x)
    prefill_runs: list[float] = []
    with torch.no_grad():
        for _ in range(5):
            t0 = time.perf_counter()
            _ = model(input_ids=x, labels=x)
            prefill_runs.append(_r(1000.0 * (time.perf_counter() - t0), 3))

    prompt = eval_blocks[0:1, :32]
    gen_runs: list[float] = []
    new_tokens_seen: list[int] = []
    gen_kwargs = dict(
        max_new_tokens=16,
        min_new_tokens=16,
        do_sample=False,
        use_cache=True,
        pad_token_id=0,
        eos_token_id=0,
    )
    with torch.no_grad():
        _ = model.generate(input_ids=prompt, attention_mask=torch.ones_like(prompt), **gen_kwargs)
        for _ in range(3):
            t0 = time.perf_counter()
            out = model.generate(input_ids=prompt, attention_mask=torch.ones_like(prompt), **gen_kwargs)
            gen_runs.append(_r(1000.0 * (time.perf_counter() - t0), 3))
            new_tokens_seen.append(int(out.shape[1] - prompt.shape[1]))
    after_gen = _mib_from_status()
    return {
        "config": name,
        "ops": spec["ops"],
        "rss_start_mb": start["rss_mb"],
        "rss_after_load_mb": after_load["rss_mb"],
        "rss_after_apply_mb": after_apply["rss_mb"],
        "rss_after_generate_mb": after_gen["rss_mb"],
        "peak_rss_mb": after_gen["hwm_mb"],
        "model_mem_after_load_mb": mem_load,
        "model_mem_mb": mem_after_apply,
        "prefill_128_ms_runs": prefill_runs,
        "prefill_128_ms_median": _r(statistics.median(prefill_runs), 3),
        "generate_16_tokens_ms_runs": gen_runs,
        "generate_16_tokens_ms_median": _r(statistics.median(gen_runs), 3),
        "new_tokens_seen": new_tokens_seen,
        "runtime_sec": _r(time.perf_counter() - t_all, 3),
        "threads": int(torch.get_num_threads()),
        "measurement_note": "single process, same VM, sequential; RSS includes Python/PyTorch; not production latency",
    }


def system_measurements() -> dict[str, Any]:
    results: dict[str, Any] = {}
    for name in MEASURE_CONFIGS:
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, "-m", "labs.frontier.compression_stability", "--measure", name],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"measure {name} failed rc={proc.returncode}: {proc.stderr[-1000:]}")
        payload = None
        for line in proc.stdout.splitlines():
            if line.startswith(MARKER):
                payload = json.loads(line[len(MARKER) :])
        if payload is None:
            raise RuntimeError(f"measure {name} produced no marker: {proc.stdout[-500:]}")
        payload["wall_sec_with_process"] = _r(time.perf_counter() - t0, 3)
        results[name] = payload
        print(
            f"  measure {name}: peak_rss={payload['peak_rss_mb']:.0f}MB "
            f"model_mem={payload['model_mem_mb']}MB prefill={payload['prefill_128_ms_median']}ms "
            f"gen16={payload['generate_16_tokens_ms_median']}ms",
            flush=True,
        )
    return {
        "method": "每个配置独立子进程：加载 FP32 -> 应用 ops -> 128-token prefill ×5 -> 16-token 贪心生成 ×3；记录 VmHWM 与 get_memory_footprint",
        "same_vm_sequential": True,
        "threads": int(min(4, os.cpu_count() or 1)),
        "configs": results,
    }


def main(measure: str | None = None) -> dict[str, Any] | None:
    if measure:
        res = measure_worker(measure)
        print(MARKER + json.dumps(res, ensure_ascii=False))
        return None

    t_all = time.perf_counter()
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    compression_pilot_data = json.loads(COMPRESSION_PILOT_PATH.read_text(encoding="utf-8"))
    compression_pilot_sha = compression_pilot._sha256_file(COMPRESSION_PILOT_PATH)
    block, paired = block_stability(compression_pilot_data)
    print("block stability done", flush=True)
    lora = lora_seed_sweep(compression_pilot_data)
    print("lora seed sweep done", flush=True)
    system = system_measurements()
    print("system measurements done", flush=True)

    configs = compression_pilot_data["probes"]["nema2026compression"]["configs"]
    base_ppl = float(configs["baseline_fp32"]["ppl"])

    # ---------- assertions ----------
    assertions: list[dict[str, Any]] = []
    assertions.append(
        _ok(
            "compression_pilot_source_and_16_blocks",
            len(configs) == 14
            and block["n_blocks"] == 16
            and block["eval_tokens"] == 2048
            and abs(block["per_config"]["baseline_fp32"]["ppl_from_mean_loss"] - base_ppl) < 1e-5,
            {
                "compression_pilot_sha256": compression_pilot_sha,
                "n_blocks": block["n_blocks"],
                "eval_tokens": block["eval_tokens"],
                "baseline_ppl_compression_pilot": base_ppl,
                "baseline_ppl_recomputed": block["per_config"]["baseline_fp32"]["ppl_from_mean_loss"],
            },
        )
    )
    fold_ok = all(
        len(v["fold_ppl"]) == 4 and len(v["fold_ppl"]) == 4 for v in block["per_config"].values()
    )
    assert_ci_ok = all(
        v["ci95_ppl_low"] <= v["ppl_from_mean_loss"] <= v["ci95_ppl_high"]
        for v in block["per_config"].values()
    )
    assertions.append(
        _ok(
            "block_dispersion_and_fixed_relations",
            fold_ok
            and assert_ci_ok
            and block["fold_spearman_min"] > 0.95
            and all(v == 4 for v in block["key_relation_folds_true"].values()),
            {
                "fold_spearman_vs_full": block["fold_spearman_vs_full"],
                "fold_spearman_min": block["fold_spearman_min"],
                "key_relation_folds_true": block["key_relation_folds_true"],
            },
        )
    )
    lora_sum = lora["summary"]
    assertions.append(
        _ok(
            "lora_seed_sweep_covers_3_seeds_and_5_configs",
            len(lora["seeds"]) == 3
            and len(lora["summary"]) == 5
            and all(len(v["ppl_by_seed"]) == 3 for v in lora_sum.values()),
            {"seeds": lora["seeds"], "n_configs": lora["n_configs"]},
        )
    )
    lora_only = lora_sum["lora_only_fp32"]
    compressed = {k: v for k, v in lora_sum.items() if k != "lora_only_fp32"}
    assertions.append(
        _ok(
            "lora_gain_and_residual_sign_stable_across_seeds",
            lora_only["gain_sign_stable"]
            and all(v["all_below_compressed_base"] for v in compressed.values())
            and all(v["all_above_fp32_baseline"] for v in compressed.values())
            and all(v["all_above_lora_only"] for v in compressed.values()),
            {
                "lora_only_gain_pct_by_seed": lora_only["gain_pct_by_seed"],
                "compressed_plus_lora_all_below_base": {
                    k: v["all_below_compressed_base"] for k, v in compressed.items()
                },
                "compressed_plus_lora_all_above_fp32": {
                    k: v["all_above_fp32_baseline"] for k, v in compressed.items()
                },
                "compressed_plus_lora_all_above_lora_only": {
                    k: v["all_above_lora_only"] for k, v in compressed.items()
                },
            },
        )
    )
    sys_conf = system["configs"]
    assertions.append(
        _ok(
            "cpu_system_measurements_complete",
            set(sys_conf) == set(MEASURE_CONFIGS)
            and all(
                v["peak_rss_mb"] > 0
                and v["prefill_128_ms_median"] > 0
                and v["generate_16_tokens_ms_median"] > 0
                and v["new_tokens_seen"] == [16, 16, 16]
                for v in sys_conf.values()
            ),
            {
                "configs": {
                    k: {
                        "peak_rss_mb": v["peak_rss_mb"],
                        "model_mem_mb": v["model_mem_mb"],
                        "prefill_128_ms_median": v["prefill_128_ms_median"],
                        "generate_16_tokens_ms_median": v["generate_16_tokens_ms_median"],
                    }
                    for k, v in sys_conf.items()
                }
            },
        )
    )
    dense_names = ["int8_per_channel", "nf4_b64", "prune25_l1", "nf4_then_prune25"]
    base_mem = sys_conf["baseline_fp32"]["model_mem_mb"]
    dense_same_tensor_mem = all(
        sys_conf[n]["model_mem_mb"] is not None
        and abs(sys_conf[n]["model_mem_mb"] - base_mem) / base_mem < 0.01
        for n in dense_names
    )
    dynamic_mem = sys_conf["int8_dynamic_cpu"]["model_mem_mb"]
    dynamic_smaller = dynamic_mem is not None and dynamic_mem < 0.8 * base_mem
    nf4_nominal = configs["nf4_b64"]["nominal_weight_mb"]["nf4_b64_linear_weights_mb"]
    bf16_nominal = configs["baseline_fp32"]["nominal_weight_mb"]["bf16_linear_weights_mb"]
    assertions.append(
        _ok(
            "dense_fake_quant_shrinks_nominal_not_real_tensor_memory",
            dense_same_tensor_mem and dynamic_smaller and nf4_nominal < 0.5 * bf16_nominal,
            {
                "baseline_model_mem_mb": base_mem,
                "dense_configs_model_mem_mb": {n: sys_conf[n]["model_mem_mb"] for n in dense_names},
                "dynamic_model_mem_mb": dynamic_mem,
                "nominal_bf16_linear_mb": bf16_nominal,
                "nominal_nf4_linear_mb": nf4_nominal,
            },
        )
    )
    peak_by = {k: v["peak_rss_mb"] for k, v in sys_conf.items()}
    assertions.append(
        _ok(
            "peak_rss_observed_for_all_configs_without_speedup_claims",
            all(v > 300.0 for v in peak_by.values())
            and all(len(sys_conf[k]["prefill_128_ms_runs"]) == 5 for k in sys_conf)
            and all(len(sys_conf[k]["generate_16_tokens_ms_runs"]) == 3 for k in sys_conf),
            {"peak_rss_mb": peak_by},
        )
    )

    all_passed = all(a["passed"] for a in assertions)
    probe = {
        "anchor_id": "nema2026compression",
        "chapter": "3.5",
        "kind": "supplementary-stability-and-system-audit",
        "source_compression_pilot_json": "outputs/vApp/compression_pilot.json",
        "source_compression_pilot_sha256": compression_pilot_sha,
        "block_stability": block,
        "paired_vs_baseline": paired,
        "lora_seed_sweep": lora,
        "system": system,
        "assertions": assertions,
        "boundary": (
            "压缩稳定性实验 是 SmolLM2-135M 压缩交互试点 3.5 nema2026compression 的补强审计，不是新锚点：复用 SmolLM2-135M 压缩交互试点 冻结 16 块逐块损失做块间统计，"
            "LoRA 补 seed=50/51（共 3 seed），系统测量是同机 CPU 单进程顺序观测（6 配置、4 线程、独立子进程）；"
            "不是论文全量复现、GPU/集群/通信实测或生产时延；fake quant 不减少稠密张量内存，"
            "RSS 含 Python/PyTorch 开销，延迟受同机负载影响；不改变 SmolLM2-135M 压缩交互试点 的 resolved_in: SmolLM2-135M 压缩交互试点。"
        ),
        "runtime_sec": _r(time.perf_counter() - t_all, 3),
    }
    result = {
        "lab": LAB,
        "seed": SEED,
        "n_anchors": 0,
        "chapters": ["3.5"],
        "probes": {"nema2026compression_stability": probe},
        "assertions_total": len(assertions),
        "assertions_passed": sum(int(a["passed"]) for a in assertions),
        "part_runtime_sec": {"nema2026compression_stability": probe["runtime_sec"]},
        "runtime_sec": _r(time.perf_counter() - t_all, 3),
        "boundary_note": (
            "压缩稳定性实验 不新增锚点，补 SmolLM2-135M 压缩交互试点 的 3.5 压缩交互证据：16 块稳定性、3 seed LoRA、6 配置 CPU RSS/延迟观测；"
            "所有结论限同机 CPU 机制切面，不声称生产部署或论文全量复现。"
        ),
    }
    write_json(OUT_PATH, result)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--measure", default=None)
    args = ap.parse_args()
    r = main(args.measure)
    if r is not None:
        print(
            f"anchors={r['n_anchors']} assertions={r['assertions_passed']}/{r['assertions_total']} "
            f"runtime={r['runtime_sec']:.2f}s"
        )
        for a in r["probes"]["nema2026compression_stability"]["assertions"]:
            print(f"  [{'PASS' if a['passed'] else 'FAIL'}] {a['name']}: {a.get('detail')}")