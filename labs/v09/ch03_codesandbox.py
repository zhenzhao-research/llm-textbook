"""9.3 CPU Lab：无网 CPU 代码沙箱、pass@k 无偏估计与 20 题 × 10 候选评测 harness。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.domain.codesandbox import evaluate_candidates, pass_at_k, run_sandbox
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 93
TIMEOUT_S = 0.4
MEM_MB = 128

PROBLEMS = [
    {"id": "p01", "name": "add", "reference": "def add(a, b):\n    return a + b",
     "wrong": "def add(a, b):\n    return a - b", "tests": ["assert add(2, 3) == 5", "assert add(-1, 1) == 0", "assert add(0, 0) == 0"]},
    {"id": "p02", "name": "square", "reference": "def square(x):\n    return x * x",
     "wrong": "def square(x):\n    return x * 2", "tests": ["assert square(0) == 0", "assert square(-3) == 9", "assert square(5) == 25"]},
    {"id": "p03", "name": "is_even", "reference": "def is_even(n):\n    return n % 2 == 0",
     "wrong": "def is_even(n):\n    return n % 2 == 1", "tests": ["assert is_even(2) is True", "assert is_even(3) is False", "assert is_even(0) is True"]},
    {"id": "p04", "name": "max3", "reference": "def max3(a, b, c):\n    return max(a, b, c)",
     "wrong": "def max3(a, b, c):\n    return max(a, b)", "tests": ["assert max3(3, 1, 2) == 3", "assert max3(1, 5, 4) == 5", "assert max3(1, 2, 5) == 5"]},
    {"id": "p05", "name": "factorial", "reference": "def factorial(n):\n    r = 1\n    for i in range(2, n + 1):\n        r *= i\n    return r",
     "wrong": "def factorial(n):\n    r = 0 if n == 0 else 1\n    for i in range(2, n + 1):\n        r *= i\n    return r", "tests": ["assert factorial(0) == 1", "assert factorial(1) == 1", "assert factorial(5) == 120"]},
    {"id": "p06", "name": "fib", "reference": "def fib(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a",
     "wrong": "def fib(n):\n    return n", "tests": ["assert fib(0) == 0", "assert fib(1) == 1", "assert fib(10) == 55"]},
    {"id": "p07", "name": "count_vowels", "reference": "def count_vowels(s):\n    return sum(1 for ch in s.lower() if ch in 'aeiou')",
     "wrong": "def count_vowels(s):\n    return sum(1 for ch in s.lower() if ch in 'aeio')", "tests": ["assert count_vowels('hello') == 2", "assert count_vowels('education') == 5", "assert count_vowels('xyz') == 0"]},
    {"id": "p08", "name": "reverse_string", "reference": "def reverse_string(s):\n    return s[::-1]",
     "wrong": "def reverse_string(s):\n    return s[1:][::-1]", "tests": ["assert reverse_string('abc') == 'cba'", "assert reverse_string('') == ''", "assert reverse_string('a') == 'a'"]},
    {"id": "p09", "name": "sum_list", "reference": "def sum_list(xs):\n    return sum(xs)",
     "wrong": "def sum_list(xs):\n    return sum(xs[1:])", "tests": ["assert sum_list([1, 2, 3]) == 6", "assert sum_list([]) == 0", "assert sum_list([-2, 2]) == 0"]},
    {"id": "p10", "name": "is_palindrome", "reference": "def is_palindrome(s):\n    return s == s[::-1]",
     "wrong": "def is_palindrome(s):\n    return len(s) < 3 or s[0] == s[-1]", "tests": ["assert is_palindrome('racecar') is True", "assert is_palindrome('abc') is False", "assert is_palindrome('abca') is False", "assert is_palindrome('') is True"]},
    {"id": "p11", "name": "clamp", "reference": "def clamp(x, lo, hi):\n    return max(lo, min(hi, x))",
     "wrong": "def clamp(x, lo, hi):\n    return max(lo, x)", "tests": ["assert clamp(5, 0, 3) == 3", "assert clamp(-1, 0, 3) == 0", "assert clamp(2, 0, 3) == 2"]},
    {"id": "p12", "name": "gcd", "reference": "def gcd(a, b):\n    while b:\n        a, b = b, a % b\n    return a",
     "wrong": "def gcd(a, b):\n    if b == 0:\n        return 0\n    while b:\n        a, b = b, a % b\n    return a", "tests": ["assert gcd(12, 18) == 6", "assert gcd(7, 0) == 7", "assert gcd(0, 9) == 9"]},
    {"id": "p13", "name": "unique_preserve_order", "reference": "def unique_preserve_order(xs):\n    out = []\n    for x in xs:\n        if x not in out:\n            out.append(x)\n    return out",
     "wrong": "def unique_preserve_order(xs):\n    return sorted(set(xs))", "tests": ["assert unique_preserve_order([3, 1, 3, 2]) == [3, 1, 2]", "assert unique_preserve_order([]) == []", "assert unique_preserve_order([1, 1, 1]) == [1]"]},
    {"id": "p14", "name": "flatten_one", "reference": "def flatten_one(xs):\n    out = []\n    for x in xs:\n        out.extend(x if isinstance(x, list) else [x])\n    return out",
     "wrong": "def flatten_one(xs):\n    return [x for x in xs if not isinstance(x, list)]", "tests": ["assert flatten_one([1, [2, 3], 4]) == [1, 2, 3, 4]", "assert flatten_one([[1], [2]]) == [1, 2]", "assert flatten_one([]) == []"]},
    {"id": "p15", "name": "word_count", "reference": "def word_count(s):\n    return len(s.split())",
     "wrong": "def word_count(s):\n    return len(set(s.split()))", "tests": ["assert word_count('a b a') == 3", "assert word_count('   ') == 0", "assert word_count('hi') == 1"]},
    {"id": "p16", "name": "running_sum", "reference": "def running_sum(xs):\n    out, acc = [], 0\n    for x in xs:\n        acc += x\n        out.append(acc)\n    return out",
     "wrong": "def running_sum(xs):\n    return list(xs)", "tests": ["assert running_sum([1, 2, 3]) == [1, 3, 6]", "assert running_sum([]) == []", "assert running_sum([5]) == [5]"]},
    {"id": "p17", "name": "is_prime", "reference": "def is_prime(n):\n    if n < 2:\n        return False\n    for d in range(2, int(n ** 0.5) + 1):\n        if n % d == 0:\n            return False\n    return True",
     "wrong": "def is_prime(n):\n    if n < 1:\n        return False\n    for d in range(2, int(n ** 0.5) + 1):\n        if n % d == 0:\n            return False\n    return True", "tests": ["assert is_prime(1) is False", "assert is_prime(2) is True", "assert is_prime(9) is False", "assert is_prime(13) is True"]},
    {"id": "p18", "name": "binary_search", "reference": "def binary_search(xs, target):\n    lo, hi = 0, len(xs) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if xs[mid] == target:\n            return mid\n        if xs[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1",
     "wrong": "def binary_search(xs, target):\n    lo, hi = 0, len(xs) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if xs[mid] == target:\n            return mid\n        if xs[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return 0", "tests": ["assert binary_search([1, 3, 5], 3) == 1", "assert binary_search([1, 3, 5], 4) == -1", "assert binary_search([], 1) == -1"]},
    {"id": "p19", "name": "merge_sorted", "reference": "def merge_sorted(a, b):\n    return sorted(list(a) + list(b))",
     "wrong": "def merge_sorted(a, b):\n    return list(a) + list(b)", "tests": ["assert merge_sorted([1, 3], [2, 4]) == [1, 2, 3, 4]", "assert merge_sorted([], [1]) == [1]", "assert merge_sorted([5], [1]) == [1, 5]"]},
    {"id": "p20", "name": "transpose", "reference": "def transpose(m):\n    return [list(r) for r in zip(*m)]",
     "wrong": "def transpose(m):\n    return m", "tests": ["assert transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]", "assert transpose([[1, 2, 3]]) == [[1], [2], [3]]", "assert transpose([[1]]) == [[1]]"]},
]
# 每题 10 个候选中的通过数 c（先 c 个为正确解，其余为不同故障类型），使 pass@1 与 pass@10 拉开
C_PATTERN = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 10, 9, 8, 7, 6, 5, 4, 3, 2, 0]


def make_candidate(prob: dict, j: int, c: int, slot: int) -> str:
    if j < c:
        return prob["reference"] + f"\n# candidate {j}\n"
    kind = ["wrong", "timeout", "crash", "network"][slot % 4]
    if kind == "wrong":
        return prob["wrong"]
    if kind == "timeout":
        return "while True:\n    pass\n"
    if kind == "crash":
        return "raise RuntimeError('candidate crashed during import')\n"
    return "import socket\n" + prob["reference"]


def main() -> dict:
    t0 = time.perf_counter()
    candidates, meta = {}, []
    n = 10
    for i, prob in enumerate(PROBLEMS):
        c = C_PATTERN[i]
        srcs = [make_candidate(prob, j, c, j - c) for j in range(n)]
        candidates[prob["id"]] = srcs
        meta.append({"c_planted": c})

    # 0) 参考解 / 错误解逐题核对
    ref_status, wrong_status = [], []
    for prob in PROBLEMS:
        r_ref = run_sandbox(prob["reference"], prob["tests"], timeout_s=TIMEOUT_S, mem_mb=MEM_MB)
        r_wrong = run_sandbox(prob["wrong"], prob["tests"], timeout_s=TIMEOUT_S, mem_mb=MEM_MB)
        ref_status.append(r_ref.status); wrong_status.append(r_wrong.status)

    # 1) 异常类型探针：超时 / 崩溃 / 内存 / 禁网 / 错误
    probe_tests = ["assert add(1, 2) == 3"]
    probes = {
        "timeout": run_sandbox("while True:\n    pass\n", probe_tests, timeout_s=TIMEOUT_S, mem_mb=MEM_MB),
        "crash": run_sandbox("raise RuntimeError('boom')\n", probe_tests, timeout_s=TIMEOUT_S, mem_mb=MEM_MB),
        "memory": run_sandbox("x = bytearray(400 * 1024 * 1024)\n" + PROBLEMS[0]["reference"], probe_tests,
                              timeout_s=1.0, mem_mb=64),
        "network_blocked": run_sandbox("import socket\n" + PROBLEMS[0]["reference"], probe_tests, timeout_s=TIMEOUT_S, mem_mb=MEM_MB),
        "forbidden": run_sandbox("import subprocess\n" + PROBLEMS[0]["reference"], probe_tests, timeout_s=TIMEOUT_S, mem_mb=MEM_MB),
        "wrong": run_sandbox(PROBLEMS[0]["wrong"], probe_tests, timeout_s=TIMEOUT_S, mem_mb=MEM_MB),
        "passed": run_sandbox(PROBLEMS[0]["reference"], probe_tests, timeout_s=TIMEOUT_S, mem_mb=MEM_MB),
    }

    # 2) 评测全部候选
    result = evaluate_candidates(PROBLEMS, candidates, timeout_s=TIMEOUT_S, mem_mb=MEM_MB)

    # 3) pass@k 公式与单调性数值检查
    pk_checks = {"n10_c1_k1": pass_at_k(10, 1, 1), "n10_c1_k10": pass_at_k(10, 1, 10),
                 "n10_c3_k1": pass_at_k(10, 3, 1), "n10_c3_k2": pass_at_k(10, 3, 2),
                 "n10_c3_k5": pass_at_k(10, 3, 5), "n10_c5_k2": pass_at_k(10, 5, 2),
                 "n10_c0_k10": pass_at_k(10, 0, 10),
                 "naive_wrong_k2_pow": (3 / 10) ** 2}
    mono = [pass_at_k(10, 3, k) for k in range(1, 11)]

    # 4) 汇总表 Markdown
    lines = ["# 9.3 代码沙箱与 pass@k 汇总表", "",
             "| 题目 | 名称 | n | k | c(通过) | pass@1 | pass@10 | timeout | crash | network | failed |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in result["per_problem"]:
        st = row["statuses"]
        lines.append(f"| {row['id']} | {row['name']} | {row['n']} | {row['k']} | {row['c_passed']} | "
                     f"{row['pass_at_1']:.2f} | {row['pass_at_k']:.2f} | {st.count('timeout')} | {st.count('crash')} | "
                     f"{st.count('network_blocked')} | {st.count('failed')} |")
    lines += ["", f"- 全卷 pass@1 = {result['pass_at_1']:.3f}，pass@10 = {result['pass_at_10']:.3f}",
              f"- 异常分布：{result['failure_breakdown']}"]
    (ROOT / "outputs/v09/ch03_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 5) SVG：每题通过数与异常分布
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    ids = [r["id"] for r in result["per_problem"]]
    axes[0].bar(ids, [r["c_passed"] for r in result["per_problem"]], color="#4c78a8")
    axes[0].set_ylim(0, 10); axes[0].set_title("correct candidates per problem (out of 10)")
    axes[0].tick_params(axis="x", rotation=60, labelsize=7); axes[0].grid(axis="y", alpha=0.25)
    fb = result["failure_breakdown"]
    keys = ["passed", "failed", "timeout", "crash", "network_blocked"]
    axes[1].bar(keys, [fb.get(k, 0) for k in keys], color=["#54a24b", "#f58518", "#b279a2", "#e45756", "#72b7b2"])
    for i, k in enumerate(keys):
        axes[1].text(i, fb.get(k, 0) + 1, str(fb.get(k, 0)), ha="center", fontsize=9)
    axes[1].set_title("failure breakdown across 200 candidate runs")
    fig.tight_layout(); fig.savefig(ROOT / "plots/v09_ch03_codesandbox.svg"); plt.close(fig)

    assertions = [
        {"name": "reference_pass_and_wrong_are_caught",
         "expected": "20 题参考解全部 passed；20 题典型错误解全部 failed（被断言拦下，不是崩溃/超时）",
         "actual": f"reference passed={ref_status.count('passed')}/20; wrong failed={wrong_status.count('failed')}/20, other={[s for s in wrong_status if s != 'failed']}",
         "passed": bool(ref_status.count("passed") == 20 and wrong_status.count("failed") == 20)},
        {"name": "sandbox_classifies_all_failure_modes",
         "expected": "探针：timeout→timeout，crash→crash，memory→crash(memory)，禁网→network_blocked，subprocess→forbidden，错误解→failed，参考解→passed；评测中三类异常计数均 >0",
         "actual": f"probes={ {k: v.status for k, v in probes.items()} }; memory kind={probes['memory'].failure_kind}; breakdown={fb}",
         "passed": bool(probes["timeout"].status == "timeout" and probes["crash"].status == "crash"
                        and probes["memory"].status == "crash" and probes["memory"].failure_kind == "memory"
                        and probes["network_blocked"].status == "network_blocked" and probes["forbidden"].status == "forbidden"
                        and probes["wrong"].status == "failed" and probes["passed"].status == "passed"
                        and fb.get("timeout", 0) > 0 and fb.get("crash", 0) > 0 and fb.get("network_blocked", 0) > 0)},
        {"name": "pass_at_k_unbiased_formula_and_monotone",
         "expected": "pass@k 精确等于 1−C(n−c,k)/C(n,k)：c=3,n=10 时 k=2 为 8/15；对 c=3 随 k 单调不减；p20 的 c=0 时 pass@10=0；全卷 pass@10 > pass@1",
         "actual": f"c3 n10: k1={mono[0]:.3f}, k2={mono[1]:.3f}, k5={mono[4]:.3f}, k10={mono[9]:.3f}; c5 n10 k2={pk_checks['n10_c5_k2']:.4f}; naive (c/n)^2={pk_checks['naive_wrong_k2_pow']:.4f}; overall pass@1={result['pass_at_1']:.3f}, pass@10={result['pass_at_10']:.3f}; p20 c={result['per_problem'][-1]['c_passed']} pass@10={result['per_problem'][-1]['pass_at_k']:.2f}",
         "passed": bool(abs(mono[1] - 8 / 15) < 1e-12 and abs(pk_checks["n10_c5_k2"] - (1 - 10 / 45)) < 1e-12
                        and all(mono[i] <= mono[i + 1] + 1e-12 for i in range(9))
                        and abs(mono[1] - pk_checks["naive_wrong_k2_pow"]) > 0.25
                        and result["per_problem"][-1]["pass_at_k"] == 0.0
                        and result["pass_at_10"] > result["pass_at_1"] + 0.3)},
        {"name": "evaluate_candidates_counts_match_planted",
         "expected": "逐题 c_passed 与预先设定的通过数一致，n_candidates_total=200，耗时在 CPU 预算内（<60s）",
         "actual": f"match={sum(r['c_passed'] == m['c_planted'] for r, m in zip(result['per_problem'], meta))}/20; total={result['n_candidates_total']}; runtime={round(time.perf_counter() - t0, 2)}s",
         "passed": bool(all(r["c_passed"] == m["c_planted"] for r, m in zip(result["per_problem"], meta))
                        and result["n_candidates_total"] == 200 and time.perf_counter() - t0 < 60)},
    ]

    data = {
        "chapter": "9.3", "lab": "offline_code_sandbox_pass_at_k", "seed": SEED,
        "config": {"n_problems": len(PROBLEMS), "n_candidates_per_problem": n, "timeout_s": TIMEOUT_S, "mem_mb": MEM_MB,
                   "c_pattern": C_PATTERN, "pass_at_k_formula": "1 - C(n-c, k) / C(n, k)",
                   "sandbox": "subprocess + start_new_session + RLIMIT_AS/RLIMIT_CPU/RLIMIT_NOFILE + wall timeout killpg + static scan + socket guard"},
        "per_problem": result["per_problem"],
        "pass_at_1": result["pass_at_1"], "pass_at_10": result["pass_at_10"],
        "failure_breakdown": fb, "failure_rate": result["failure_rate"],
        "n_candidates_total": result["n_candidates_total"],
        "reference_verification": {"reference_statuses": ref_status, "wrong_statuses": wrong_status},
        "probes": {k: v.as_dict() for k, v in probes.items()},
        "pass_at_k_checks": pk_checks,
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "artifacts": ["outputs/v09/ch03.json", "outputs/v09/ch03_summary.md", "plots/v09_ch03_codesandbox.svg"],
    }
    write_json(ROOT / "outputs/v09/ch03.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    print("pass@1", round(result["pass_at_1"], 3), "pass@10", round(result["pass_at_10"], 3), fb)
    return data


if __name__ == "__main__":
    main()