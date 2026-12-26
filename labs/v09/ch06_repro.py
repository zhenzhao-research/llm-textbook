"""9.6 CPU Lab：以 9.3 沙箱为对象的最小论文复现包、单变量消融、效应量置信区间与审稿式自评表。"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import sympy

from llmbook.domain.codesandbox import evaluate_candidates, run_sandbox
from llmbook.domain.repro import (effect_size_ci, format_self_assessment_markdown, repro_checklist,
                                  review_self_assessment)
from llmbook.utils.jsonio import write_json
from labs.v09.ch03_codesandbox import C_PATTERN, MEM_MB, PROBLEMS, TIMEOUT_S, make_candidate

ROOT = Path(__file__).resolve().parents[2]
SEED = 96
TARGET_LAB = "9.3"
REPRO_DIR = ROOT / "outputs/v09/repro"

RUN_REPRO = '''"""最小复现脚本：独立重跑 9.3 沙箱评测并输出 repro_metrics.json。"""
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
'''


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> dict:
    t0 = time.perf_counter()
    REPRO_DIR.mkdir(parents=True, exist_ok=True)
    ch03 = json.loads((ROOT / "outputs/v09/ch03.json").read_text(encoding="utf-8"))
    orig_p1 = float(ch03["pass_at_1"]); orig_p10 = float(ch03["pass_at_10"])
    orig_per = {r["id"]: r for r in ch03["per_problem"]}

    # ① 独立重跑：同样题集/种子/命令，重新执行全部 200 个候选
    candidates = {p["id"]: [make_candidate(p, j, C_PATTERN[i], j - C_PATTERN[i]) for j in range(10)]
                  for i, p in enumerate(PROBLEMS)}
    rerun = evaluate_candidates(PROBLEMS, candidates, timeout_s=TIMEOUT_S, mem_mb=MEM_MB)
    rerun_per = {r["id"]: r for r in rerun["per_problem"]}
    rerun_scores = np.array([rerun_per[p["id"]]["pass_at_1"] for p in PROBLEMS])
    orig_scores = np.array([orig_per[p["id"]]["pass_at_1"] for p in PROBLEMS])
    abs_diff_p1 = abs(rerun["pass_at_1"] - orig_p1); abs_diff_p10 = abs(rerun["pass_at_10"] - orig_p10)
    per_problem_match = sum(rerun_per[k]["c_passed"] == orig_per[k]["c_passed"] for k in orig_per)
    statuses_match = sum(rerun_per[k]["statuses"] == orig_per[k]["statuses"] for k in orig_per)
    mean_ci = effect_size_ci(rerun_scores, np.zeros_like(rerun_scores), n_boot=2000, seed=SEED)
    within_interval = bool(mean_ci["ci_low"] <= orig_p1 <= mean_ci["ci_high"])

    # ② 单变量消融：只关闭静态网络扫描（保留子进程/超时/内存/运行时 socket 兜底），重跑原 network_blocked 候选
    ablation_results = []
    for i, p in enumerate(PROBLEMS):
        for j, src in enumerate(candidates[p["id"]]):
            if orig_per[p["id"]]["statuses"][j] == "network_blocked":
                r = run_sandbox(src, p["tests"], timeout_s=TIMEOUT_S, mem_mb=MEM_MB, scan_static=False)
                ablation_results.append({"id": p["id"], "candidate_index": j, "orig_status": "network_blocked",
                                         "ablation_status": r.status, "ablation_passed": r.passed,
                                         "elapsed_s": r.elapsed_s})
    flipped = sum(1 for a in ablation_results if a["ablation_passed"])
    ablated_scores = np.zeros_like(orig_scores)
    for i, p in enumerate(PROBLEMS):
        add = sum(1 for a in ablation_results if a["id"] == p["id"] and a["ablation_passed"])
        ablated_scores[i] = orig_per[p["id"]]["pass_at_1"] + add / orig_per[p["id"]]["n"]
    effect = effect_size_ci(orig_scores, ablated_scores, n_boot=2000, seed=SEED)
    n_changed_problems = int((ablated_scores != orig_scores).sum())

    # ③ 复现包文件（脚本、种子、环境、命令、指标、README）
    env_text = "\n".join([
        f"python={sys.version.split()[0]}", f"platform={platform.platform()}", f"machine={platform.machine()}",
        f"numpy={np.__version__}", f"sympy={sympy.__version__}", "matplotlib=aggregate(Agg)",
        "network=offline (no downloads, no model calls)", "hardware=CPU only",
        f"target_json_sha256={_sha256(ROOT / 'outputs/v09/ch03.json')}", f"generated_at=2026-12-25 (Asia/Shanghai) root_seed={SEED}",
    ]) + "\n"
    (REPRO_DIR / "environment.txt").write_text(env_text, encoding="utf-8")
    (REPRO_DIR / "seeds.json").write_text(json.dumps({
        "target_lab": TARGET_LAB, "target_lab_seed": 93, "repro_lab_seed": SEED,
        "candidate_pattern": C_PATTERN, "timeout_s": TIMEOUT_S, "mem_mb": MEM_MB,
        "deterministic": "候选源码由题集与固定模式生成，无随机采样；超时/崩溃分类由子进程退出状态决定",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (REPRO_DIR / "repro.sh").write_text(
        "#!/usr/bin/env bash\nset -euo pipefail\ncd \"$(dirname \"$0\")/../../..\"\n"
        "python -m labs.v09.ch03_codesandbox      # 原 Lab：生成 outputs/v09/ch03.json\n"
        "python -m labs.v09.ch06_repro            # 复现与自评：生成 outputs/v09/ch06.json\n"
        "python outputs/v09/repro/run_repro.py    # 独立复现脚本：生成 repro_metrics.json\n", encoding="utf-8")
    (REPRO_DIR / "run_repro.py").write_text(RUN_REPRO, encoding="utf-8")
    metrics_payload = {"target_lab": TARGET_LAB, "pass_at_1": rerun["pass_at_1"], "pass_at_10": rerun["pass_at_10"],
                       "abs_diff_pass_at_1": abs_diff_p1, "abs_diff_pass_at_10": abs_diff_p10,
                       "per_problem_c": {r["id"]: r["c_passed"] for r in rerun["per_problem"]},
                       "failure_breakdown": rerun["failure_breakdown"], "mean_ci": mean_ci}
    (REPRO_DIR / "metrics.json").write_text(json.dumps(metrics_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    readme = "\n".join([
        "# 最小复现包：9.3 代码沙箱与 pass@k（卷 9.6 自评对象）", "",
        "## data", "",
        "- 数据为 `labs/v09/ch03_codesandbox.py` 内置的 20 道 Python 小题与参考解/错误解；无外部下载。",
        "- 每题 10 个候选由 `C_PATTERN` 确定性生成：前 c 个为参考解，其余依次为错误解、死循环、导入期崩溃、`import socket`。", "",
        "## 文件", "",
        "- `run_repro.py`：独立重跑全部 200 个候选，写出 `repro_metrics.json`。",
        "- `repro.sh`：从仓库根目录依次执行原 Lab、复现 Lab 与独立脚本。",
        "- `environment.txt` / `seeds.json`：环境、版本、种子与目标 JSON 哈希。",
        "- `metrics.json`：本次重跑指标、逐题通过数与平均 pass@1 的 bootstrap 区间。", "",
        "## expected", "",
        f"- 原 Lab：pass@1={orig_p1:.3f}，pass@10={orig_p10:.3f}；独立重跑：pass@1={rerun['pass_at_1']:.3f}，pass@10={rerun['pass_at_10']:.3f}。",
        f"- pass@1 的逐题 bootstrap 95% 区间：[{mean_ci['ci_low']:.3f}, {mean_ci['ci_high']:.3f}]；原值落在区间内：{within_interval}。",
        "- 重跑时间约 30–40 秒（CPU）；若机器负载高，超时候选仍应稳定判为 timeout。", "",
        "## limitations", "",
        "- 题集仅 20 道小题、候选为规则生成，不代表真实模型的代码能力，外推需谨慎。",
        "- 沙箱静态扫描名单可被绕过，不是生产级安全边界；本实验只用于教学性复现与异常分类演练。",
        "- 关闭静态网络扫描的消融只改一个开关，保留进程隔离/超时/内存/运行时 socket 兜底，结论仅限本设定。", ""])
    (REPRO_DIR / "README.md").write_text(readme, encoding="utf-8")

    # ④ 审稿式自评（五维，每条带证据指针）
    artifact = {
        "title": "离线 CPU 代码沙箱与 pass@k 评测 harness（9.3 最小复现包）",
        "dimensions": {
            "novelty": {"assessment": "方法组合以工程可复现为主：pass@k 无偏估计、进程隔离与异常五分类合并成一个可审计 harness；不声称提出新算法。",
                        "score": 3, "evidence": "outputs/v09/ch03_summary.md"},
            "reliability": {"assessment": "20 题参考解 20/20 通过、错误解 20/20 被断言拦下；独立重跑与原 Lab 的逐题通过数和状态完全一致。",
                            "score": 4, "evidence": "outputs/v09/repro/metrics.json#abs_diff_pass_at_1"},
            "clarity": {"assessment": "汇总表逐题列出 n、c、pass@1、pass@10 与 timeout/crash/network 计数，图中同时给出每题通过数与异常分布。",
                        "score": 4, "evidence": "outputs/v09/ch03_summary.md"},
            "reproducibility": {"assessment": "固定种子 93、超时 0.4s、内存 128MB，命令、环境与预期区间写入复现包，可直接重跑。",
                                "score": 4, "evidence": "outputs/v09/repro/repro.sh"},
            "limitations": {"assessment": "仅 20 道小题与规则候选，不代表真实模型代码能力；静态危险名单可绕过，不是生产级安全边界；消融仅限关闭静态扫描这一设定。",
                            "score": 4, "evidence": "outputs/v09/repro/README.md#limitations"},
        },
    }
    review = review_self_assessment(artifact)
    (REPRO_DIR / "review_self_assessment.md").write_text(format_self_assessment_markdown(review) + "\n", encoding="utf-8")
    (ROOT / "outputs/v09/review_self_assessment.md").write_text(format_self_assessment_markdown(review) + "\n", encoding="utf-8")

    # 指针目标存在性检查（去掉 #字段 后文件须存在）
    pointer_targets = {}
    for row in review["dimensions"]:
        rel = row["evidence"].split("#")[0]
        pointer_targets[row["evidence"]] = (ROOT / rel).exists()
    # 非法自评探针：缺少证据指针必须被拒绝
    bad_probe = {"title": "x", "dimensions": {k: {"assessment": "效果良好，值得发表。", "score": 4, "evidence": "效果良好"} for k in
                                               ["novelty", "reliability", "clarity", "reproducibility", "limitations"]}}
    try:
        review_self_assessment(bad_probe); bad_rejected = False; bad_error = ""
    except ValueError as e:
        bad_rejected = True; bad_error = str(e)

    checklist = repro_checklist()
    checklist_filled = []
    for item in checklist:
        rel = item["evidence"].split("#")[0]
        checklist_filled.append({**item, "target_exists": (ROOT / rel).exists()})

    # 图：左图逐题 pass@1 主/消融，右图配对差 bootstrap 分布
    rng = np.random.default_rng(SEED)
    d = orig_scores - ablated_scores
    boot = d[rng.integers(0, len(d), size=(2000, len(d)))].mean(axis=1)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    x = np.arange(len(PROBLEMS))
    axes[0].bar(x - 0.2, orig_scores, width=0.4, label="main (static scan on)", color="#4c78a8")
    axes[0].bar(x + 0.2, ablated_scores, width=0.4, label="ablation (scan off)", color="#f58518")
    axes[0].set_xticks(x); axes[0].set_xticklabels([p["id"] for p in PROBLEMS], rotation=60, fontsize=7)
    axes[0].set_ylabel("pass@1 per problem"); axes[0].set_title("single-variable ablation: disable static network scan")
    axes[0].legend(fontsize=8); axes[0].grid(axis="y", alpha=0.25)
    axes[1].hist(boot, bins=24, color="#54a24b", alpha=0.8)
    axes[1].axvline(effect["mean_diff"], color="black", label=f"mean diff={effect['mean_diff']:.3f}")
    axes[1].axvline(effect["ci_low"], color="tab:red", ls="--"); axes[1].axvline(effect["ci_high"], color="tab:red", ls="--")
    axes[1].set_title("paired bootstrap CI of pass@1 difference"); axes[1].set_xlabel("mean(main - ablation)")
    axes[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v09_ch06_repro.svg"); plt.close(fig)

    notes = ("局限：20 道内置小题与规则候选，不代表真实模型代码能力；静态危险名单可绕过，不是生产级安全边界；"
             "消融仅关闭静态网络扫描，结论不外推到其他组件。")
    assertions = [
        {"name": "independent_rerun_reproduces_original_metrics",
         "expected": "独立重跑 pass@1/pass@10 与原 9.3 Lab 差值 <1e-9；20/20 题逐题通过数与状态序列一致；原 pass@1 落在重跑逐题均值的 95% bootstrap 区间内",
         "actual": f"orig pass@1={orig_p1:.4f}, pass@10={orig_p10:.4f}; rerun pass@1={rerun['pass_at_1']:.4f}, pass@10={rerun['pass_at_10']:.4f}; abs_diff=({abs_diff_p1:.2e},{abs_diff_p10:.2e}); per_problem_match={per_problem_match}/20, status_match={statuses_match}/20; mean CI=[{mean_ci['ci_low']:.3f},{mean_ci['ci_high']:.3f}], within={within_interval}",
         "passed": bool(abs_diff_p1 < 1e-9 and abs_diff_p10 < 1e-9 and per_problem_match == 20 and statuses_match == 20 and within_interval)},
        {"name": "single_variable_ablation_effect_size",
         "expected": "仅关闭静态网络扫描：原 16 个 network_blocked 候选全部转为 passed（其他条件不变），被影响题目数 >0；主条件−消融的配对均值差 <0 且 95% CI 不含 0",
         "actual": f"network candidates={len(ablation_results)}, flipped={flipped}, changed_problems={n_changed_problems}; mean_diff={effect['mean_diff']:.3f}, CI=[{effect['ci_low']:.3f},{effect['ci_high']:.3f}], cohen_d={effect['cohen_d']:.2f}, excludes_zero={effect['ci_excludes_zero']}",
         "passed": bool(len(ablation_results) == 16 and flipped == 16 and n_changed_problems > 0 and effect["mean_diff"] < 0 and effect["ci_excludes_zero"])},
        {"name": "self_review_five_dimensions_with_existing_pointers",
         "expected": "自评表五维度齐全、分数均为 1–5 且有证据指针，且每个指针指向的文件真实存在；无指针的空话探针被 ValueError 拒绝；Markdown 写出五条",
         "actual": f"dims={len(review['dimensions'])}, mean={review['mean_score']:.2f}, ready={review['ready_for_review']}; targets={pointer_targets}; bad_probe_rejected={bad_rejected}",
         "passed": bool(len(review["dimensions"]) == 5 and review["all_have_evidence"] and all(pointer_targets.values())
                        and bad_rejected and all(r["dimension"] in (ROOT / "outputs/v09/review_self_assessment.md").read_text(encoding="utf-8") for r in review["dimensions"]))},
        {"name": "repro_pack_has_six_required_items",
         "expected": "复现清单 8 条（环境/种子/数据/命令/指标/预期区间/代码版本/产物）全部落到存在的文件；run_repro.py 与 repro.sh 存在且命令含 ch06_repro",
         "actual": f"checklist={len(checklist_filled)}, all_exist={all(c['target_exists'] for c in checklist_filled)}; files={sorted(p.name for p in REPRO_DIR.iterdir())}",
         "passed": bool(len(checklist_filled) == 8 and all(c["target_exists"] for c in checklist_filled)
                        and (REPRO_DIR / "run_repro.py").exists() and "labs.v09.ch06_repro" in (REPRO_DIR / "repro.sh").read_text(encoding="utf-8"))},
    ]

    data = {
        "chapter": "9.6", "lab": "minimal_reproduction_pack_and_review_self_assessment", "seed": SEED,
        "config": {"target_lab": TARGET_LAB, "timeout_s": TIMEOUT_S, "mem_mb": MEM_MB, "n_boot": 2000,
                   "repro_object": "labs/v09/ch03_codesandbox.py", "command": "python outputs/v09/repro/run_repro.py"},
        "repro": {"target_lab": TARGET_LAB, "original": {"pass_at_1": orig_p1, "pass_at_10": orig_p10},
                  "rerun": {"pass_at_1": rerun["pass_at_1"], "pass_at_10": rerun["pass_at_10"]},
                  "abs_diff": {"pass_at_1": abs_diff_p1, "pass_at_10": abs_diff_p10},
                  "per_problem_match": per_problem_match, "status_match": statuses_match,
                  "mean_ci": mean_ci, "within_interval": within_interval,
                  "seeds": {"target_lab_seed": 93, "repro_seed": SEED},
                  "files": ["outputs/v09/repro/run_repro.py", "outputs/v09/repro/repro.sh", "outputs/v09/repro/environment.txt",
                            "outputs/v09/repro/seeds.json", "outputs/v09/repro/metrics.json", "outputs/v09/repro/README.md"]},
        "ablation": {"change": "仅关闭 run_sandbox 的静态网络扫描 scan_static=False（保留子进程、超时、内存限制与运行时 socket 兜底）",
                     "candidates": ablation_results, "flipped": flipped, "changed_problems": n_changed_problems,
                     "ablated_pass_at_1": float(ablated_scores.mean()),
                     "ablated_per_problem": {p["id"]: float(s) for p, s in zip(PROBLEMS, ablated_scores)}},
        "effect_size_ci": effect, "self_review": review, "self_review_probe": {"rejected": bad_rejected, "error": bad_error},
        "repro_checklist": checklist_filled, "limitations": notes,
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "artifacts": ["outputs/v09/ch06.json", "outputs/v09/review_self_assessment.md", "plots/v09_ch06_repro.svg",
                      "outputs/v09/repro/README.md", "outputs/v09/repro/run_repro.py", "outputs/v09/repro/repro.sh",
                      "outputs/v09/repro/environment.txt", "outputs/v09/repro/seeds.json", "outputs/v09/repro/metrics.json"],
    }
    write_json(ROOT / "outputs/v09/ch06.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    return data


if __name__ == "__main__":
    main()