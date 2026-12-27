#!/usr/bin/env python3
"""独立进程复跑审计：重跑指定章 Lab，对拍冻结 JSON，并在结束后恢复原产物。

默认跑 广度证据复核 九个目标并写 outputs/vApp/repro_default_audit.json；复现审计 起可用 --all-chapter/--only/--max-runtime
扩展到全部章 Lab 的分批审计，并用 --out 指定独立报告路径。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "outputs/vApp/repro_default_audit.json"

DEFAULT_REPRO_TARGETS = [
    {"chapter": "2.7", "module": "labs.v02.ch07_scaling", "json": "outputs/v02/ch07.json", "plots": ["plots/v02_ch07_scaling.svg"]},
    {"chapter": "2.8", "module": "labs.v02.ch08_longctx", "json": "outputs/v02/ch08.json", "plots": ["plots/v02_ch08_longctx.svg"]},
    {"chapter": "2.4", "module": "labs.v02.ch04_objectives", "json": "outputs/v02/ch04.json", "plots": ["plots/v02_ch04_objectives.svg"]},
    {"chapter": "2.5", "module": "labs.v02.ch05_stability", "json": "outputs/v02/ch05.json", "plots": ["plots/v02_ch05_stability.svg"]},
    {"chapter": "3.2", "module": "labs.v03.ch02_attention_variants", "json": "outputs/v03/ch02.json", "plots": ["plots/v03_ch02_attention_variants.svg"]},
    {"chapter": "3.3", "module": "labs.v03.ch03_flash_attention", "json": "outputs/v03/ch03.json", "plots": ["plots/v03_ch03_flash_attention.svg"]},
    {"chapter": "3.6", "module": "labs.v03.ch06_roofline", "json": "outputs/v03/ch06.json", "plots": ["plots/v03_ch06_roofline.svg"]},
    {"chapter": "2.4-open", "module": "labs.v02.open_wikitext", "json": "outputs/v02/open_wikitext.json", "plots": ["plots/v02_open_wikitext.svg"]},
    {"chapter": "frontier", "module": "labs.frontier.anchor_probes_1", "json": "outputs/vApp/anchor_probes_1.json", "plots": []},
]


IGNORED_TIMING_TOKENS = (
    "runtime", "elapsed", "timing", "wall_clock", "wallclock", "duration",
    "latency", "p50_ms", "p95_ms", "forward_ms", "tpot_ms", "rss_delta", "peak_mem_mb",
    "tokens_per_sec",
)


def _is_timing_key(key: str) -> bool:
    low = key.lower()
    return any(tok in low for tok in IGNORED_TIMING_TOKENS)


_RUNTIME_TEXT_RE = re.compile(r"runtime(?:_sec)?=\d+(?:\.\d+)?s?")


def _skip_runtime(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _skip_runtime(v) for k, v in obj.items() if not _is_timing_key(k)}
    if isinstance(obj, list):
        return [_skip_runtime(x) for x in obj]
    if isinstance(obj, str):
        return _RUNTIME_TEXT_RE.sub("runtime=<ignored>", obj)
    return obj


def _project_3_6(obj: dict[str, Any]) -> dict[str, Any]:
    m = obj["metrics"]
    top = {k: m[k] for k in ("mem_weights", "mem_activations", "mem_weights_MB", "mem_activations_MB", "boundary_note", "formula_notes")}
    train_keys = ("batch", "seq_len", "ai", "train_flops", "bytes_moved", "mem_weights_bytes", "mem_activations_bytes", "flops_per_token")
    dec_keys = ("batch", "context_len", "ai", "decode_flops", "mem_weights_bytes", "mem_kv_bytes", "bytes_moved")
    return {
        "chapter": obj["chapter"], "lab": obj["lab"], "seed": obj["seed"], "config": obj["config"],
        "metrics": {
            "top": top,
            "training_configs": [{k: r[k] for k in train_keys} for r in m["training_configs"]],
            "decode_sweep": [{k: r[k] for k in dec_keys} for r in m["decode_sweep"]],
        },
        "assertions": [{"name": a.get("name"), "passed": a.get("passed")} for a in obj["assertions"]],
    }


def _project_5_1(obj: dict[str, Any]) -> dict[str, Any]:
    """5.1 只比较硬件无关结构字段；CPU 带宽/FLOPs 标定及其派生时间每次运行会变。"""
    m = obj["metrics"]
    keep = (
        "params", "params_M", "weights_bytes", "kv_cache_bytes", "prefill_flops",
        "decode_flops_per_step", "mem_read_per_step", "prefill_bytes", "ai_prefill",
        "ai_decode", "bound_prefill", "bound_decode", "batch", "seq_len_in",
        "seq_len_out", "dtype_bytes", "seed", "kv_example_fp16_bytes", "kv_example_int8_bytes",
    )
    sweep_keys = ("n_in", "B", "kv_cache_bytes", "ai_prefill", "ai_decode", "bound_prefill", "bound_decode")
    return {
        "chapter": obj["chapter"], "seed": obj.get("seed"), "config": obj.get("config"),
        "metrics": {
            **{k: m[k] for k in keep if k in m},
            "sweep": [{k: r[k] for k in sweep_keys if k in r} for r in m.get("sweep", [])],
        },
        "assertions": [{"name": a.get("name"), "passed": a.get("passed")} for a in obj.get("assertions", [])],
    }


def _compare(old: Any, new: Any, path: str = "", rtol: float = 1e-6, atol: float = 1e-9) -> tuple[list[dict[str, Any]], float, float]:
    mismatches: list[dict[str, Any]] = []
    max_abs = 0.0
    max_rel = 0.0

    def rec(a: Any, b: Any, p: str) -> None:
        nonlocal max_abs, max_rel
        if isinstance(a, bool) or isinstance(b, bool):
            if a != b:
                mismatches.append({"path": p, "old": a, "new": b})
            return
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            d = abs(float(a) - float(b))
            rel = d / max(abs(float(a)), 1e-300)
            max_abs = max(max_abs, d)
            max_rel = max(max_rel, rel)
            if d > atol + rtol * abs(float(a)):
                mismatches.append({"path": p, "old": a, "new": b, "abs_diff": d, "rel_diff": rel})
            return
        if type(a) is not type(b):
            mismatches.append({"path": p, "old_type": type(a).__name__, "new_type": type(b).__name__})
            return
        if isinstance(a, dict):
            if set(a) != set(b):
                mismatches.append({"path": p, "old_keys": sorted(a), "new_keys": sorted(b)})
                return
            for k in a:
                rec(a[k], b[k], f"{p}.{k}" if p else k)
            return
        if isinstance(a, list):
            if len(a) != len(b):
                mismatches.append({"path": p, "old_len": len(a), "new_len": len(b)})
                return
            for i, (x, y) in enumerate(zip(a, b)):
                rec(x, y, f"{p}[{i}]")
            return
        if a != b:
            mismatches.append({"path": p, "old": a, "new": b})

    rec(old, new, path)
    return mismatches, max_abs, max_rel


def discover_chapter_targets() -> list[dict[str, Any]]:
    """从 labs/vXX/ch*.py 的 write_json 路径自动发现章 Lab 目标。"""
    rows: list[dict[str, Any]] = []
    for script in sorted((ROOT / "labs").glob("v[0-9][0-9]/ch*.py")):
        text = script.read_text(encoding="utf-8")
        call_outs = re.findall(r"write_json\([^;\n]*?[\"'](outputs/v\d\d/ch[0-9a-z_]*\.json)[\"']", text)
        all_outs = sorted(set(re.findall(r"outputs/v\d\d/ch[0-9a-z_]*\.json", text)))
        if call_outs:
            rel_json = call_outs[-1]
        elif len(all_outs) == 1:
            rel_json = all_outs[0]
        else:
            vol = script.parent.name
            rel_json = f"outputs/{vol}/{script.stem.split('_')[0]}.json"
        if not (ROOT / rel_json).exists():
            continue
        module = ".".join(script.relative_to(ROOT).with_suffix("").parts)
        target_id = module.replace("labs.", "").replace(".", "/")
        try:
            d = json.loads((ROOT / rel_json).read_text(encoding="utf-8"))
            runtime = float(d.get("runtime_sec") or 0.0)
            plots = [p for p in d.get("figures", []) if isinstance(p, str) and p.endswith(".svg")]
        except Exception:
            runtime, plots = 0.0, []
        rows.append({
            "chapter": target_id, "module": module, "json": rel_json,
            "plots": plots, "runtime_baseline": runtime,
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1, help="每个目标独立复跑次数")
    ap.add_argument("--timeout", type=int, default=300, help="单次 Lab 超时秒数")
    ap.add_argument("--only", default="", help="逗号分隔的目标 id（广度证据复核 默认 id 或自动发现的 vXX/chYY）")
    ap.add_argument("--all-chapter", action="store_true", help="自动发现全部章 Lab（labs/vXX/ch*.py）")
    ap.add_argument("--max-runtime", type=float, default=None, help="仅自动发现目标中 baseline runtime_sec <= 该值者")
    ap.add_argument("--out", default=str(DEFAULT_OUT.relative_to(ROOT)), help="输出报告路径（相对仓库根）")
    ap.add_argument("--scope", default="", help="报告 scope 文本（可省略）")
    args = ap.parse_args()
    if args.runs < 1:
        raise SystemExit("--runs 必须 >= 1")

    if args.only:
        pool = DEFAULT_REPRO_TARGETS + discover_chapter_targets()
        by_id = {x["chapter"]: x for x in pool}
        ids = [x.strip() for x in args.only.split(",") if x.strip()]
        missing = [x for x in ids if x not in by_id]
        if missing:
            raise SystemExit(f"--only 含未知目标: {missing}")
        targets = [by_id[x] for x in ids]
        scope = args.scope or f"selected {len(targets)} targets"
    elif args.all_chapter:
        targets = discover_chapter_targets()
        if args.max_runtime is not None:
            targets = [x for x in targets if x["runtime_baseline"] <= args.max_runtime]
        scope = args.scope or f"all chapter labs ({len(targets)} targets" + (f", baseline<= {args.max_runtime}s)" if args.max_runtime is not None else ")")
    else:
        targets = DEFAULT_REPRO_TARGETS
        scope = args.scope or "广度证据复核 nine targets: 首轮锚点探针 seven chapters + open_wikitext + frontier anchor probes"

    results: list[dict[str, Any]] = []
    for ch in targets:
        jpath = ROOT / ch["json"]
        plot_paths = [ROOT / p for p in ch.get("plots", [])]
        base_bytes = jpath.read_bytes()
        plot_bytes = [(p, p.read_bytes() if p.exists() else None) for p in plot_paths]
        baseline = json.loads(base_bytes.decode("utf-8"))
        if ch["json"] == "outputs/v03/ch06.json":
            base_compare = _project_3_6(baseline)
        elif ch["json"] == "outputs/v05/ch01.json":
            base_compare = _project_5_1(baseline)
        else:
            base_compare = _skip_runtime(baseline)
        runs: list[dict[str, Any]] = []
        try:
            for i in range(1, args.runs + 1):
                t0 = time.perf_counter()
                try:
                    cp = subprocess.run(
                        [sys.executable, "-m", ch["module"]], cwd=str(ROOT),
                        capture_output=True, text=True, timeout=args.timeout,
                    )
                except subprocess.TimeoutExpired as exc:
                    wall = time.perf_counter() - t0
                    runs.append({
                        "run": i, "ok": False, "returncode": None, "timeout": True,
                        "wall_s": wall, "stderr": (exc.stderr or "")[-2000:] if isinstance(exc.stderr, str) else "",
                    })
                    break
                wall = time.perf_counter() - t0
                if cp.returncode != 0:
                    runs.append({"run": i, "ok": False, "returncode": cp.returncode, "wall_s": wall, "stderr": cp.stderr[-2000:]})
                    continue
                fresh = json.loads(jpath.read_text(encoding="utf-8"))
                if ch["json"] == "outputs/v03/ch06.json":
                    fresh_compare = _project_3_6(fresh)
                elif ch["json"] == "outputs/v05/ch01.json":
                    fresh_compare = _project_5_1(fresh)
                else:
                    fresh_compare = _skip_runtime(fresh)
                mism, max_abs, max_rel = _compare(base_compare, fresh_compare)
                n_assertions = len(fresh.get("assertions", [])) or int(fresh.get("assertions_total", 0))
                passed_assertions = all(a.get("passed") for a in fresh.get("assertions", []))
                if "assertions_total" in fresh:
                    passed_assertions = passed_assertions and fresh.get("assertions_passed") == fresh.get("assertions_total")
                runs.append({
                    "run": i, "ok": not mism, "returncode": 0, "wall_s": wall,
                    "runtime_sec": fresh.get("runtime_sec"),
                    "assertions_all_passed": bool(passed_assertions),
                    "n_assertions": n_assertions,
                    "mismatch_count": len(mism), "mismatches": mism[:20],
                    "max_abs_diff": max_abs, "max_rel_diff": max_rel,
                })
        finally:
            jpath.write_bytes(base_bytes)
            for ppath, pbytes in plot_bytes:
                if pbytes is not None:
                    ppath.write_bytes(pbytes)
        ok = all(r["ok"] for r in runs) and len(runs) == args.runs
        results.append({
            "chapter": ch["chapter"], "module": ch["module"], "output": ch["json"],
            "ok": ok, "runs": runs,
            "restored_byte_identical": jpath.read_bytes() == base_bytes,
        })
        print(f"[{'OK' if ok else 'FAIL'}] {ch['chapter']} runs={len(runs)} wall={sum(r['wall_s'] for r in runs):.2f}s")

    report = {
        "schema": "llmbook.repro_audit.v2",
        "scope": scope,
        "runs_per_chapter": args.runs,
        "comparison_policy": {
            "runtime_sec": "ignored",
            "ignored_timing_key_tokens": list(IGNORED_TIMING_TOKENS),
            "floats": "rtol=1e-6, atol=1e-9",
            "3.6": "compare hardware-invariant fields only; calibration is stochastic",
            "5.1": "compare hardware-invariant structural fields only; CPU bandwidth/FLOPs calibration is stochastic",
            "note": "复现审计 auto-discovery targets compare full JSON except wall-clock/latency/RSS keys and 3.6/5.1 calibration-derived fields; semantic metrics are still compared",
        },
        "all_ok": all(r["ok"] and r["restored_byte_identical"] for r in results),
        "results": results,
    }
    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(1 for r in results if r["ok"])
    print(f"repro_audit: {passed}/{len(results)} targets passed, runs={args.runs}, output={args.out}")
    return 0 if report["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())