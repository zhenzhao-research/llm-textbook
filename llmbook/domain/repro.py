"""9.6 研究方法与论文写作：复现清单、配对效应量 bootstrap 置信区间与审稿式自评表。"""
from __future__ import annotations

import re

import numpy as np

DIMENSIONS = [
    ("novelty", "新颖性：相对已有工作，增量是否清楚且不过度声称？"),
    ("reliability", "可靠性：对照/消融是否单变量，指标与区间是否支持结论？"),
    ("clarity", "清晰度：问题、方法、结果与边界是否可被读者复述与核对？"),
    ("reproducibility", "复现性：代码、种子、环境、命令、指标与预期区间是否齐全？"),
    ("limitations", "局限：外推边界、负结果与失败模式是否如实写出？"),
]
_POINTER_RE = re.compile(r"^(outputs|labs|llmbook|tests|plots|docs|projects|frontier)/[^#\s]+(#[\w.\-/]+)?$")


def repro_checklist() -> list[dict]:
    """最小复现包清单：环境、种子、数据、命令、指标、预期区间（外加代码版本与产物）。"""
    items = [
        ("C01", "environment", "Python 与依赖库版本、操作系统/硬件；环境导出文件", "outputs/v09/repro/environment.txt"),
        ("C02", "seeds", "全部随机种子与重复次数；确定性说明", "outputs/v09/repro/seeds.json"),
        ("C03", "data", "数据来源、划分与校验和；无外部数据时写明内置题集/生成方式", "outputs/v09/repro/README.md#data"),
        ("C04", "command", "从仓库根目录可复制执行的完整命令", "outputs/v09/repro/repro.sh"),
        ("C05", "metrics", "指标定义、聚合方式与逐题明细", "outputs/v09/repro/metrics.json"),
        ("C06", "expected_interval", "指标预期值与置信区间/可接受范围", "outputs/v09/repro/README.md#expected"),
        ("C07", "code_version", "代码版本或提交哈希；本仓库为工作树快照时记录生成日期", "outputs/v09/repro/environment.txt"),
        ("C08", "artifacts", "原始 JSON、汇总表、图与校验哈希", "outputs/v09/ch03.json"),
    ]
    return [{"id": i, "item": name, "description": desc, "evidence": ev} for i, name, desc, ev in items]


def effect_size_ci(scores_a, scores_b, n_boot: int = 2000, seed: int = 0, alpha: float = 0.05) -> dict:
    """配对效应量：Δ = mean(a − b)，配对 bootstrap 百分位置信区间与 Cohen's d_z。
    scores_a/scores_b 为同一批样本/题目在两种条件下的得分，长度必须相同。"""
    a = np.asarray(scores_a, dtype=float); b = np.asarray(scores_b, dtype=float)
    if a.shape != b.shape or a.ndim != 1:
        raise ValueError("scores_a 与 scores_b 必须为等长一维数组（配对样本）")
    n = len(a)
    if n < 2:
        raise ValueError("至少需要 2 对观测才能估计区间")
    d = a - b
    mean_diff = float(d.mean())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = d[idx].mean(axis=1)
    lo, hi = np.percentile(boot_means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    sd = float(d.std(ddof=1))
    cohen_d = mean_diff / sd if sd > 0 else float("inf") if mean_diff != 0 else 0.0
    return {"n": int(n), "mean_a": float(a.mean()), "mean_b": float(b.mean()), "mean_diff": mean_diff,
            "ci_low": float(lo), "ci_high": float(hi), "alpha": alpha, "n_boot": int(n_boot), "seed": int(seed),
            "cohen_d": float(cohen_d), "ci_excludes_zero": bool(lo > 0 or hi < 0),
            "prob_a_better": float((d > 0).mean())}


def review_self_assessment(artifact: dict) -> dict:
    """审稿式自评表：artifact={'title':..., 'dimensions': {dim: {'assessment': str, 'score': 1..5, 'evidence': 'outputs/...#字段'}}}。
    五个维度必须齐全，每条必须有合规证据指针，否则抛 ValueError（拒绝“效果良好”式无指针空话）。"""
    errors = []
    dims = artifact.get("dimensions", {}) if isinstance(artifact, dict) else {}
    rows = []
    for key, question in DIMENSIONS:
        entry = dims.get(key)
        if not isinstance(entry, dict):
            errors.append(f"缺少维度 {key}"); continue
        assessment = str(entry.get("assessment", "")).strip()
        evidence = str(entry.get("evidence", "")).strip()
        score = entry.get("score")
        if len(assessment) < 8:
            errors.append(f"{key}: assessment 过短（至少 8 字，写清判断与依据）")
        if not _POINTER_RE.match(evidence):
            errors.append(f"{key}: evidence 指针不合规（应形如 outputs/xxx.json#字段 或 labs/xxx.py）")
        if not isinstance(score, int) or not (1 <= score <= 5):
            errors.append(f"{key}: score 须为 1–5 整数")
        rows.append({"dimension": key, "question": question, "assessment": assessment,
                     "score": score if isinstance(score, int) else None, "evidence": evidence})
    if errors:
        raise ValueError("; ".join(errors))
    scores = [r["score"] for r in rows]
    return {"title": str(artifact.get("title", "")), "dimensions": rows, "mean_score": float(np.mean(scores)),
            "min_score": int(min(scores)), "all_have_evidence": True, "ready_for_review": bool(min(scores) >= 3)}


def format_self_assessment_markdown(review: dict) -> str:
    lines = [f"# 审稿式自评表：{review['title']}", "",
             f"- 平均分：{review['mean_score']:.2f} / 5；最低分：{review['min_score']}；是否达到送审门槛（各维 ≥3）：{'是' if review['ready_for_review'] else '否'}",
             "", "| 维度 | 检查问题 | 自评（判断与依据） | 分数 | 证据指针 |", "|---|---|---|---|---|"]
    for r in review["dimensions"]:
        lines.append(f"| {r['dimension']} | {r['question']} | {r['assessment']} | {r['score']} | `{r['evidence']}` |")
    lines += ["", "## 规则", "",
              "- 每条自评都必须带可打开的证据指针（文件路径，可带 # 字段）；没有指针的形容词不算证据。",
              "- 分数只用于定位薄弱维度，不是投稿录用预测；任一维度 <3 时应先补证据而不是改措辞。", ""]
    return "\n".join(lines)