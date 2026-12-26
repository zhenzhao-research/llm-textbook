"""9.3 代码智能：无网 CPU 代码沙箱（subprocess + rlimit + 超时杀 + 静态危险调用拒绝）、pass@k 与候选评测 harness。"""
from __future__ import annotations

import json
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

NETWORK_PATTERNS = [r"\bimport\s+socket\b", r"\bfrom\s+socket\b", r"\bimport\s+urllib\b", r"\bfrom\s+urllib\b",
                    r"\bimport\s+requests\b", r"\bfrom\s+requests\b", r"\bimport\s+http\b", r"\bfrom\s+http\b",
                    r"\bimport\s+ftplib\b", r"\bimport\s+smtplib\b", r"\bimport\s+telnetlib\b", r"\bsocket\."]
FORBIDDEN_PATTERNS = [r"\bos\.system\b", r"\bos\.popen\b", r"\bsubprocess\b", r"\bshutil\.rmtree\b", r"\bctypes\b",
                      r"\bmultiprocessing\b", r"\bopen\s*\(", r"\b__import__\s*\(", r"\beval\s*\(", r"\bexec\s*\(",
                      r"\bos\.exec", r"\bos\.spawn", r"\bos\.fork\b"]

_CHILD = r'''
import json, sys

payload = json.load(open(sys.argv[1], "r", encoding="utf-8"))
out_path = sys.argv[2]

# 运行时禁网兜底：即便绕过静态扫描，socket 也被替换为拒绝函数
try:
    import socket
    def _blocked(*a, **k):
        raise PermissionError("network disabled by sandbox")
    socket.socket = _blocked
    socket.create_connection = _blocked
except Exception:
    pass

out = {"phase": "done", "results": [], "errors": [], "error_type": None, "error": None}
ns = {"__name__": "__candidate__"}
try:
    exec(compile(payload["source"], "<candidate>", "exec"), ns)
except MemoryError as e:
    out = {"phase": "setup", "results": [], "errors": [], "error_type": "MemoryError", "error": str(e)}
except BaseException as e:
    out = {"phase": "setup", "results": [], "errors": [], "error_type": type(e).__name__, "error": str(e)}
else:
    for t in payload["tests"]:
        try:
            exec(compile(t, "<test>", "exec"), ns)
            out["results"].append(True)
        except BaseException as e:
            out["results"].append(False)
            out["errors"].append(type(e).__name__ + ": " + str(e))
json.dump(out, open(out_path, "w", encoding="utf-8"))
'''


@dataclass
class SandboxResult:
    status: str                    # passed / failed / timeout / crash / network_blocked / forbidden
    passed: bool
    exit_code: int | None = None
    signal: int | None = None
    timed_out: bool = False
    n_tests_passed: int = 0
    n_tests_total: int = 0
    elapsed_s: float = 0.0
    failure_kind: str = ""         # assertion / setup_error / no_output / memory / signal / static_network / static_forbidden
    stdout: str = ""
    stderr: str = ""
    errors: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)


def scan_source(source: str) -> tuple[str, str] | None:
    """静态危险调用扫描：返回 (status, matched_pattern) 或 None。仅作第一道门，不能替代进程级隔离。"""
    for pat in NETWORK_PATTERNS:
        if re.search(pat, source):
            return "network_blocked", pat
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, source):
            return "forbidden", pat
    return None


def _limit_resources(mem_mb: int, timeout_s: float):
    import resource

    def _apply():
        mem_bytes = int(mem_mb) * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
        cpu = int(math.ceil(timeout_s)) + 1
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    return _apply


def run_sandbox(source: str, tests: list[str], timeout_s: float = 1.0, mem_mb: int = 256,
                scan_static: bool = True) -> SandboxResult:
    """在独立子进程中执行候选源码并逐条运行 assert 测试。
    隔离手段：新会话子进程、墙钟超时后 kill 进程组、RLIMIT_AS/RLIMIT_CPU/RLIMIT_NOFILE、静态危险调用拒绝、socket 运行时兜底禁网。"""
    t0 = time.perf_counter()
    violation = scan_source(source) if scan_static else None
    if violation is not None:
        status, pat = violation
        kind = "static_network" if status == "network_blocked" else "static_forbidden"
        return SandboxResult(status=status, passed=False, n_tests_total=len(tests), elapsed_s=0.0,
                             failure_kind=kind, errors=[f"matched pattern: {pat}"])
    with tempfile.TemporaryDirectory(prefix="llmbook_sbx_") as td:
        td_path = Path(td)
        child = td_path / "child.py"; payload = td_path / "payload.json"; out = td_path / "out.json"
        child.write_text(_CHILD, encoding="utf-8")
        payload.write_text(json.dumps({"source": source, "tests": tests}, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.Popen([sys.executable, str(child), str(payload), str(out)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                start_new_session=True, preexec_fn=_limit_resources(mem_mb, timeout_s),
                                env={"PATH": "/usr/bin:/bin", "PYTHONIOENCODING": "utf-8", "HOME": td})
        timed_out = False
        try:
            stdout, stderr = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = proc.communicate()
        elapsed = round(time.perf_counter() - t0, 4)
        rc = proc.returncode
        if timed_out:
            return SandboxResult(status="timeout", passed=False, exit_code=rc, signal=-rc if rc and rc < 0 else None,
                                 timed_out=True, n_tests_total=len(tests), elapsed_s=elapsed,
                                 failure_kind="wall_timeout", stdout=(stdout or "")[-500:], stderr=(stderr or "")[-500:])
        if not out.exists():
            sig = -rc if rc is not None and rc < 0 else None
            kind = "signal" if sig is not None else "no_output"
            return SandboxResult(status="crash", passed=False, exit_code=rc, signal=sig, n_tests_total=len(tests),
                                 elapsed_s=elapsed, failure_kind=kind, errors=[f"returncode={rc}"],
                                 stdout=(stdout or "")[-500:], stderr=(stderr or "")[-500:])
        res = json.loads(out.read_text(encoding="utf-8"))
        if res.get("phase") == "setup":
            kind = "memory" if res.get("error_type") == "MemoryError" else "setup_error"
            return SandboxResult(status="crash", passed=False, exit_code=rc, signal=-rc if rc and rc < 0 else None,
                                 n_tests_total=len(tests), elapsed_s=elapsed, failure_kind=kind,
                                 errors=[f"{res.get('error_type')}: {res.get('error')}"],
                                 stdout=(stdout or "")[-500:], stderr=(stderr or "")[-500:])
        results = res.get("results", [])
        n_pass = int(sum(bool(x) for x in results))
        passed = bool(results) and n_pass == len(tests) and len(results) == len(tests)
        return SandboxResult(status="passed" if passed else "failed", passed=passed, exit_code=rc,
                             n_tests_passed=n_pass, n_tests_total=len(tests), elapsed_s=elapsed,
                             failure_kind="" if passed else "assertion", errors=res.get("errors", []),
                             stdout=(stdout or "")[-500:], stderr=(stderr or "")[-500:])


def pass_at_k(n: int, c: int, k: int) -> float:
    """pass@k 无偏估计：1 − C(n−c, k) / C(n, k)（无放回抽 k 个候选，k ≤ n）。"""
    if k > n:
        raise ValueError("k must be <= n")
    if k <= 0:
        raise ValueError("k must be >= 1")
    if n - c < k:
        return 1.0
    return float(1.0 - math.comb(n - c, k) / math.comb(n, k))


def evaluate_candidates(problems: list[dict], candidates: dict, timeout_s: float = 0.5,
                        mem_mb: int = 128, scan_static: bool = True) -> dict:
    """对每题 n 个候选逐一跑沙箱，汇总逐题 pass@1/pass@k 与异常分布。
    problems: [{id, tests, reference, ...}]；candidates: {problem_id: [source, ...]}。"""
    per_problem = []
    breakdown = {"passed": 0, "failed": 0, "timeout": 0, "crash": 0, "network_blocked": 0, "forbidden": 0}
    p1_list, pk_list = [], []
    for prob in problems:
        pid = prob["id"]; cands = candidates.get(pid, [])
        n = len(cands); k = min(10, n)
        statuses, runs = [], []
        for src in cands:
            r = run_sandbox(src, prob["tests"], timeout_s=timeout_s, mem_mb=mem_mb, scan_static=scan_static)
            statuses.append(r.status); breakdown[r.status] = breakdown.get(r.status, 0) + 1
            runs.append({"status": r.status, "passed": r.passed, "elapsed_s": r.elapsed_s,
                         "failure_kind": r.failure_kind, "n_tests_passed": r.n_tests_passed,
                         "n_tests_total": r.n_tests_total})
        c = sum(1 for s in statuses if s == "passed")
        p1 = c / n if n else 0.0
        pk = pass_at_k(n, c, k) if n and k >= 1 else 0.0
        p1_list.append(p1); pk_list.append(pk)
        per_problem.append({"id": pid, "name": prob.get("name", ""), "n": n, "k": k, "c_passed": c,
                            "pass_at_1": p1, f"pass_at_{k}": pk, "pass_at_k": pk, "statuses": statuses,
                            "n_timeout": statuses.count("timeout"), "n_crash": statuses.count("crash"),
                            "n_network_blocked": statuses.count("network_blocked"),
                            "runs": runs})
    total = sum(breakdown.values())
    return {"per_problem": per_problem, "n_problems": len(problems), "n_candidates_total": total,
            "pass_at_1": float(sum(p1_list) / max(1, len(p1_list))),
            "pass_at_10": float(sum(pk_list) / max(1, len(pk_list))),
            "failure_breakdown": breakdown,
            "failure_rate": float((total - breakdown["passed"]) / max(1, total))}