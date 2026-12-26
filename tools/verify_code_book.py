#!/usr/bin/env python3
"""逐条重跑 code_book_map 中的 Lab 命令并记录验证结果。

用法：python tools/verify_code_book.py [--map review/round_03/code_book_map.csv] [--out outputs/vApp/code_book_runs.json] [--timeout 180]
说明：默认在仓库根目录执行每个 run_cmd；为避免改动正文引用的冻结 JSON，可在临时副本中运行并把结果 JSON 拷回。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default="review/round_02/code_book_map.csv")
    ap.add_argument("--out", default="outputs/vApp/code_book_runs.json")
    ap.add_argument("--timeout", type=int, default=180)
    args = ap.parse_args()
    mp = ROOT / args.map
    rows = list(csv.DictReader(mp.open(encoding="utf-8-sig")))
    results = []
    ok = 0
    for i, r in enumerate(rows, 1):
        cmd = r["run_cmd"].strip()
        if not cmd:
            continue
        t0 = time.time()
        try:
            p = subprocess.run(shlex.split(cmd), cwd=ROOT, capture_output=True, text=True, timeout=args.timeout)
            rc = p.returncode
            err = (p.stderr or "")[-500:]
        except subprocess.TimeoutExpired:
            rc, err = 124, f"timeout>{args.timeout}s"
        elapsed = round(time.time() - t0, 3)
        outs = [x.strip() for x in (r.get("expected_output") or "").split(";") if x.strip()]
        out_ok = all((ROOT / o).exists() for o in outs)
        passed = (rc == 0 and out_ok)
        ok += int(passed)
        results.append({
            "code_path": r.get("code_path", ""),
            "run_cmd": cmd,
            "returncode": rc,
            "runtime_sec": elapsed,
            "expected_output": outs,
            "outputs_exist": out_ok,
            "passed": passed,
            "stderr_tail": err if not passed else "",
        })
        print(f"[{i}/{len(rows)}] {'OK' if passed else 'FAIL'} rc={rc} {elapsed:.2f}s {cmd}", flush=True)
    payload = {
        "verified_at": dt.date.today().isoformat(),
        "python": sys.version.split()[0],
        "total": len(results),
        "passed": ok,
        "failed": len(results) - ok,
        "results": results,
    }
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUMMARY: {ok}/{len(results)} passed; wrote {out}")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
