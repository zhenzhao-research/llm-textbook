"""最小复现脚本：独立重跑 9.3 沙箱评测并输出 repro_metrics.json。"""
from __future__ import annotations
import json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from llmbook.domain.codesandbox import evaluate_candidates
from labs.v09.ch03_codesandbox import C_PATTERN, MEM_MB, PROBLEMS, TIMEOUT_S, make_candidate

def main():
    t0 = time.perf_counter()
    candidates = {p["id"]: [make_candidate(p, j, C_PATTERN[i], j - C_PATTERN[i]) for j in range(10)]
                  for i, p in enumerate(PROBLEMS)}
    res = evaluate_candidates(PROBLEMS, candidates, timeout_s=TIMEOUT_S, mem_mb=MEM_MB)
    out = {"pass_at_1": res["pass_at_1"], "pass_at_10": res["pass_at_10"],
           "per_problem": [{"id": r["id"], "c_passed": r["c_passed"], "statuses": r["statuses"]} for r in res["per_problem"]],
           "failure_breakdown": res["failure_breakdown"], "runtime_sec": round(time.perf_counter() - t0, 3)}
    dst = Path(__file__).resolve().parent / "repro_metrics.json"
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("repro pass@1", out["pass_at_1"], "pass@10", out["pass_at_10"], "runtime", out["runtime_sec"])

if __name__ == "__main__":
    main()
