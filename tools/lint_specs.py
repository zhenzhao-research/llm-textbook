#!/usr/bin/env python3
"""v2.3 章节规划结构 lint：读取历史编写规划作为结构基线（67 章、10 字段、6 题配比、学时 534h、前沿标签）。

用法：
  python tools/lint_specs.py
  python tools/lint_specs.py --plan docs/大模型教科书编写总规划_v2.3_前沿覆盖修订版.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "docs" / "大模型教科书编写总规划_v2.3_前沿覆盖修订版.md"
FIELDS = [
    "定位与先修", "学习目标", "知识点清单", "核心公式与推导", "Lab 规格",
    "常见误区", "习题", "论文地图（v2.3）", "章末验收", "衔接",
]
HOURS_RE = re.compile(r"^#### \d+\.\d+ .*?建议学时 (\d+(?:\.\d+)?)h")


def run_lint(plan_path: Path) -> tuple[list[dict], dict]:
    text = plan_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    checks: list[dict] = []

    def add(name, passed, detail):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    heads = [(i, m.group(1)) for i, line in enumerate(lines)
             if (m := re.match(r"^#### (\d+\.\d+) ", line))]
    numbers = [h[1] for h in heads]
    add("chapter_count_67", len(numbers) == 67, f"found {len(numbers)}")
    add("chapter_numbers_unique", len(set(numbers)) == len(numbers), f"unique {len(set(numbers))}")

    hours = [float(m.group(1)) for line in lines if (m := HOURS_RE.match(line))]
    add("hours_count_67", len(hours) == 67, f"found {len(hours)}")
    add("hours_sum_534", len(hours) == 67 and abs(sum(hours) - 534.0) < 1e-9,
        f"sum={sum(hours):.2f} (expected 534)")
    add("hours_range_7_to_10", bool(hours) and min(hours) >= 7 and max(hours) <= 10,
        f"min={min(hours) if hours else None}, max={max(hours) if hours else None}")

    missing_fields = []
    bad_map = []
    bad_ex = []
    for k, (i, ch) in enumerate(heads):
        j = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        sec = "\n".join(lines[i:j])
        miss = [f for f in FIELDS if f not in sec]
        if miss:
            missing_fields.append((ch, miss))
        if "**论文地图（v2.3）**" not in sec:
            bad_map.append(ch)
        c1 = len(re.findall(r"^\s*-\s*★\s", sec, re.M))
        c2 = len(re.findall(r"^\s*-\s*★★\s", sec, re.M))
        c3 = len(re.findall(r"^\s*-\s*★★★\s", sec, re.M))
        if not (c1 >= 2 and c2 >= 2 and c3 >= 1 and c1 + c2 + c3 >= 6):
            bad_ex.append({"chapter": ch, "star1": c1, "star2": c2, "star3": c3})

    add("all_chapters_10_fields", not missing_fields, f"missing={missing_fields}")
    add("all_paper_maps_v23", not bad_map, f"bad={bad_map}")
    add("all_chapters_exercise_mix", not bad_ex, f"bad={bad_ex[:8]}")
    add("appendix_H1_present", "### H.1 RL 最小前置" in text, "H.1 heading present")
    add("appendix_H2_present", "### H.2 概率统计最小补充" in text, "H.2 heading present")
    add("total_hours_540_mentioned", "540 学时" in text, "540 学时 phrase present")
    add("frontier_total_560_person_days", "560 人日" in text, "560 人日 phrase present")
    add("f_freeze_rule_present", "版次冻结日 F" in text, "版次冻结日 F phrase present")

    summary = {
        "plan": str(plan_path),
        "chapters": len(numbers),
        "hours_total": sum(hours),
        "checks": len(checks),
        "passed": sum(1 for c in checks if c["passed"]),
        "failed": sum(1 for c in checks if not c["passed"]),
    }
    return checks, summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = ap.parse_args()
    if not args.plan.exists():
        print(f"ERROR: plan not found: {args.plan}", file=sys.stderr)
        return 2
    checks, summary = run_lint(args.plan)
    if args.json:
        print(json.dumps({"summary": summary, "checks": checks}, ensure_ascii=False, indent=2))
    else:
        for c in checks:
            mark = "PASS" if c["passed"] else "FAIL"
            print(f"[{mark}] {c['name']}: {c['detail']}")
        print(f"\nSUMMARY: {summary['passed']}/{summary['checks']} checks passed; "
              f"chapters={summary['chapters']}, hours={summary['hours_total']:.1f}")
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())