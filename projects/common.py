"""卷末综合项目共用工具：读取输出、绘制总览图、写项目报告。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def load_metrics(vol: str, ch: str) -> dict:
    p = ROOT / f"outputs/{vol}/ch{ch}.json"
    return json.loads(p.read_text(encoding="utf-8"))["metrics"]


def save_bar_svg(path: Path, labels: list[str], series: list[tuple[str, list[float]]],
                 title: str, ylabel: str = "score") -> None:
    n = len(labels)
    width = 0.8 / max(1, len(series))
    fig, ax = plt.subplots(figsize=(max(7.0, 0.75 * n + 2), 3.9))
    xs = range(n)
    for i, (name, vals) in enumerate(series):
        offsets = [x + (i - (len(series) - 1) / 2) * width for x in xs]
        ax.bar(offsets, vals, width=width, label=name)
    ax.set_xticks(list(xs))
    ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=8)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10)
    ax.grid(axis="y", alpha=0.25)
    if len(series) > 1:
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def rubric(checks: list[dict]) -> dict:
    passed = sum(1 for c in checks if c["passed"])
    return {
        "checks": checks,
        "n_checks": len(checks),
        "n_passed": passed,
        "score": round(passed / len(checks), 3) if checks else 0.0,
        "all_passed": passed == len(checks),
    }


def write_report(path: Path, title: str, intro: str, sections: list[tuple[str, str]],
                 checks: list[dict], figure_name: str = "overview.svg") -> None:
    lines = [f"# {title}", "", intro, "", f"![项目总览]({figure_name})", ""]
    for heading, body in sections:
        lines += [f"## {heading}", "", body, ""]
    lines += ["## Rubric 核对", "", "| 编号 | 标准 | 结果 | 说明 |", "|---|---|---|---|"]
    for c in checks:
        lines.append(f"| {c['id']} | {c['criterion']} | {'通过' if c['passed'] else '未通过'} | {c['detail']} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")