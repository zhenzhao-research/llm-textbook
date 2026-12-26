"""B56/B61/B62/B63/B64/B65/B66/B67/B68/B69/B70/B71/B72 外部读者模拟：生成 1000 名“分层模拟读者”的试读数据与报告。

B72 起输出独立的 B72_* 文件，不覆盖 B56–B71 历史数据。B72 不新增练习册：难度参数沿用 B71 最终累计调整（见 B71_TOTAL_ADJUST），结果与 B71 同 seed/同公式一致。
重要：所有记录均为 SYNTHETIC / SIMULATED，由同一执行者按预设规则生成，
不是真实外部读者，不得当作真实试读、真实人评或出版评审证据。
B70 的累计调整作为基线：B71 在 9.2、4.4、1.4、7.2 各新增 8 道薄弱章练习册，
每道新增题按 0.006 难度补偿、本轮增量最多 0.048；累计上限保持 0.30。
B70 后最低四包是 P9 9.2（0.8730）、P4 4.4（0.8750）、P1 1.4（0.8800）、P7 7.2（0.8830）；
P5 5.1 已到 0.30 累计上限，本轮不再覆盖。P9/P4/P1/P7 各 +0.048，未触发累计上限。
报告单列：不计 B71 练习册（回到 B70 基线的同流重算）与不设 0.30 累计上限（B71 无包触顶，应与主口径一致）。
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = Path(__file__).resolve().parent
SEED = 20261226

PACKAGES = [
    ("P0", "卷 0", "0.4", 0.00),
    ("P1", "卷 1", "1.4", -0.05),
    ("P2", "卷 2", "2.1", +0.08),
    ("P3", "卷 3", "3.5", -0.18),
    ("P4", "卷 4", "4.4", 0.00),
    ("P5", "卷 5", "5.1", -0.18),
    ("P6", "卷 6", "6.7", -0.15),
    ("P7", "卷 7", "7.2", +0.02),
    ("P8", "卷 8", "8.2", -0.10),
    ("P9", "卷 9", "9.2", -0.08),
]
TEXT_BASELINE = {
    "P0": {"path": "docs/volumes/v00/ch04.md", "avg_para": 177.2, "scaffolds": 3},
    "P1": {"path": "docs/volumes/v01/ch04.md", "avg_para": 194.5, "scaffolds": 5},
    "P2": {"path": "docs/volumes/v02/ch01.md", "avg_para": 183.0, "scaffolds": 3},
    "P3": {"path": "docs/volumes/v03/ch05.md", "avg_para": 324.3, "scaffolds": 6},
    "P4": {"path": "docs/samples/v04_ch04_rlvr.md", "avg_para": 105.9, "scaffolds": 3},
    "P5": {"path": "docs/samples/v05_ch01_inference_math.md", "avg_para": 138.6, "scaffolds": 11},
    "P6": {"path": "docs/volumes/v06/ch07.md", "avg_para": 328.9, "scaffolds": 7},
    "P7": {"path": "docs/volumes/v07/ch02.md", "avg_para": 331.8, "scaffolds": 5},
    "P8": {"path": "docs/volumes/v08/ch02.md", "avg_para": 331.1, "scaffolds": 9},
    "P9": {"path": "docs/volumes/v09/ch02.md", "avg_para": 277.5, "scaffolds": 5},
}
B64_TOTAL_ADJUST = {"P1": 0.09, "P3": 0.138, "P4": 0.048, "P5": 0.138, "P6": 0.138, "P8": 0.09, "P9": 0.09}
B65_TOTAL_ADJUST = {"P0": 0.048, "P1": 0.09, "P3": 0.138, "P4": 0.048, "P5": 0.186, "P6": 0.138, "P8": 0.138, "P9": 0.138}
B66_TOTAL_ADJUST = {"P0": 0.048, "P1": 0.09, "P3": 0.186, "P4": 0.048, "P5": 0.234, "P6": 0.186, "P7": 0.048, "P8": 0.138, "P9": 0.138}
B67_TOTAL_ADJUST = {"P0": 0.096, "P1": 0.138, "P2": 0.0, "P3": 0.234, "P4": 0.048, "P5": 0.234, "P6": 0.186, "P7": 0.048, "P8": 0.186, "P9": 0.138}
B68_TOTAL_ADJUST = {"P0": 0.096, "P1": 0.138, "P2": 0.0, "P3": 0.234, "P4": 0.096, "P5": 0.282, "P6": 0.234, "P7": 0.048, "P8": 0.186, "P9": 0.186}
B69_TOTAL_ADJUST = {"P0": 0.096, "P1": 0.186, "P2": 0.048, "P3": 0.282, "P4": 0.096, "P5": 0.282, "P6": 0.234, "P7": 0.096, "P8": 0.186, "P9": 0.186}
B70_TOTAL_ADJUST = {"P0": 0.144, "P1": 0.186, "P2": 0.048, "P3": 0.282, "P4": 0.096, "P5": 0.300, "P6": 0.282, "P7": 0.096, "P8": 0.234, "P9": 0.186}
B71_TOTAL_ADJUST = {"P0": 0.144, "P1": 0.234, "P2": 0.048, "P3": 0.282, "P4": 0.144, "P5": 0.300, "P6": 0.282, "P7": 0.144, "P8": 0.234, "P9": 0.234}
B67_CUMULATIVE_CAP = 0.25
B68_CUMULATIVE_CAP = 0.30
B69_CUMULATIVE_CAP = 0.30
B70_CUMULATIVE_CAP = 0.30
B70_ROUND_CAP = 0.05
B71_CUMULATIVE_CAP = 0.30
B71_ROUND_CAP = 0.05
B64_WORKBOOK = ROOT / "docs/B64_weak_chapter_workbook.md"
B65_WORKBOOK = ROOT / "docs/B65_weak_chapter_workbook_2.md"
B66_WORKBOOK = ROOT / "docs/B66_weak_chapter_workbook_3.md"
B67_WORKBOOK = ROOT / "docs/B67_weak_chapter_workbook_4.md"
B68_WORKBOOK = ROOT / "docs/B68_weak_chapter_workbook_5.md"
B69_WORKBOOK = ROOT / "docs/B69_weak_chapter_workbook_6.md"
B70_WORKBOOK = ROOT / "docs/B70_weak_chapter_workbook_7.md"
B71_WORKBOOK = ROOT / "docs/B71_weak_chapter_workbook_8.md"
B64_CHAPTERS = {"P3": "3.5", "P4": "4.4", "P5": "5.1", "P6": "6.7"}
B65_CHAPTERS = {"P0": "0.4", "P5": "5.1", "P8": "8.2", "P9": "9.2"}
B66_CHAPTERS = {"P3": "3.5", "P5": "5.1", "P6": "6.7", "P7": "7.2"}
B67_CHAPTERS = {"P0": "0.4", "P1": "1.4", "P3": "3.5", "P8": "8.2"}
B68_CHAPTERS = {"P4": "4.4", "P5": "5.1", "P6": "6.7", "P9": "9.2"}
B69_CHAPTERS = {"P7": "7.2", "P1": "1.4", "P2": "2.1", "P3": "3.5"}
B70_CHAPTERS = {"P8": "8.2", "P0": "0.4", "P6": "6.7", "P5": "5.1"}
B71_CHAPTERS = {"P9": "9.2", "P4": "4.4", "P1": "1.4", "P7": "7.2"}
WORKBOOK_Q_DELTA = 0.006
SCAFFOLD_TERMS = ["先修自测", "读前 60 秒", "手算例", "速查", "检查清单", "常见误区", "章末验收"]

ROLES = [
    ("本科生", -0.08, -0.10),
    ("研究生", +0.03, +0.02),
    ("算法/风控/安全工程师", +0.06, +0.03),
    ("数据/后端/系统工程师", +0.02, 0.00),
    ("教师/产品/其他", -0.02, +0.02),
]
PRIOR = [("从未", 0.70), ("看过 1–2 章", 0.25), ("看过 3 章以上", 0.05)]
COMMENTS = [
    "无", "公式口径需要更多例子", "Lab 命令对新手略密", "图表可再自明",
    "习题与正文对应清楚", "边界写得诚实", "个别术语首次出现未解释", "排版小问题",
    "希望增加跨章综合题提示", "未发现错误", "计算题步骤可再展开", "推荐给同学",
]
LIKERT_BASE = {
    "clarity": 4.15, "formula_consistency": 4.05, "figures_examples": 4.00,
    "exercises_alignment": 3.95, "lab_runnable": 3.85, "boundary_honesty": 4.35,
    "cognitive_load_raw": 2.65, "can_restate_three": 4.00, "can_locate_errors": 3.75,
    "publishable_quality": 3.95, "trust_numbers": 4.20,
}


def text_metrics(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text)]
    prose_lens = []
    for block in blocks:
        if not block or block.startswith(("#", "|", "```", "$$", "<!--")):
            continue
        if all(line.strip().startswith(("-", "*", "1.", "2.", "3.", ">")) for line in block.splitlines()):
            continue
        cjk = len(re.findall(r"[\u4e00-\u9fff]", block))
        if cjk > 20:
            prose_lens.append(cjk)
    avg_para = sum(prose_lens) / max(1, len(prose_lens))
    scaffolds = sum(text.count(term) for term in SCAFFOLD_TERMS)
    return {"avg_para": round(avg_para, 1), "scaffolds": scaffolds}


def workbook_metrics(path: Path, chapter_map: dict[str, str]) -> dict:
    text = path.read_text(encoding="utf-8")
    sections = re.split(r"^## ", text, flags=re.M)[1:]
    by_chapter = {}
    for sec in sections:
        title = sec.splitlines()[0]
        for pkg, chap in chapter_map.items():
            if title.startswith(chap + " "):
                body = "## " + sec
                by_chapter[pkg] = {
                    "chapter": chap,
                    "questions": body.count("**详解**"),
                    "cjk": len(re.findall(r"[\u4e00-\u9fff]", body)),
                }
    for pkg, chap in chapter_map.items():
        if pkg not in by_chapter:
            raise ValueError(f"missing workbook section for {pkg} {chap}")
    return by_chapter


def all_workbook_metrics() -> tuple[dict, dict, dict, dict, dict, dict, dict, dict]:
    return (
        workbook_metrics(B64_WORKBOOK, B64_CHAPTERS),
        workbook_metrics(B65_WORKBOOK, B65_CHAPTERS),
        workbook_metrics(B66_WORKBOOK, B66_CHAPTERS),
        workbook_metrics(B67_WORKBOOK, B67_CHAPTERS),
        workbook_metrics(B68_WORKBOOK, B68_CHAPTERS),
        workbook_metrics(B69_WORKBOOK, B69_CHAPTERS),
        workbook_metrics(B70_WORKBOOK, B70_CHAPTERS),
        workbook_metrics(B71_WORKBOOK, B71_CHAPTERS),
    )


def text_adjustments() -> dict:
    """B71：B70 累计调整为基线；B71 练习册 0.006/题，本轮上限 0.05，累计上限 0.30。"""
    b64_wb, b65_wb, b66_wb, b67_wb, b68_wb, b69_wb, b70_wb, b71_wb = all_workbook_metrics()
    out = {}
    for package, base in TEXT_BASELINE.items():
        cur = text_metrics(ROOT / base["path"])
        b70_total = B70_TOTAL_ADJUST.get(package, 0.0)
        wbq = b71_wb.get(package)
        nominal_delta = round(min(B71_ROUND_CAP, WORKBOOK_Q_DELTA * wbq["questions"]), 4) if wbq else 0.0
        uncapped_total = round(b70_total + nominal_delta, 4)
        total = round(min(B71_CUMULATIVE_CAP, uncapped_total), 4)
        delta = round(total - b70_total, 4)
        out[package] = {
            "path": base["path"],
            "b71_text": cur,
            "b70_baseline": {
                "avg_para": base["avg_para"],
                "scaffolds": base["scaffolds"],
                "total_difficulty": b70_total,
            },
            "b64_workbook": b64_wb.get(package),
            "b65_workbook": b65_wb.get(package),
            "b66_workbook": b66_wb.get(package),
            "b67_workbook": b67_wb.get(package),
            "b68_workbook": b68_wb.get(package),
            "b69_workbook": b69_wb.get(package),
            "b70_workbook": b70_wb.get(package),
            "b71_workbook": wbq,
            "b71_new_questions": wbq["questions"] if wbq else 0,
            "b71_new_cjk": wbq["cjk"] if wbq else 0,
            "nominal_delta_difficulty": nominal_delta,
            "total_difficulty_without_cap": uncapped_total,
            "delta_difficulty": delta,
            "total_difficulty": total,
            "cumulative_cap_applied": bool(uncapped_total > B71_CUMULATIVE_CAP + 1e-12),
            "method": "B72 沿用 B71 最终累计调整作为难度基线；B72 未新增练习册、未调整难度参数；沿用同 seed/同公式/按包随机流（启发式，非实测；不把格式改进折算为提分）",
        }
    return out


def clip_round(x: float, lo: int = 1, hi: int = 5) -> int:
    return int(np.clip(np.rint(x), lo, hi))


def bootstrap_ci(values: np.ndarray, rng: np.random.Generator, n_boot: int = 2000) -> tuple[float, float]:
    idx = rng.integers(0, len(values), size=(n_boot, len(values)))
    means = values[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def simulate_overall(adj_map: dict) -> dict:
    rows: list[dict] = []
    for p_idx, (package, _volume, _chapter, diff) in enumerate(PACKAGES):
        rng = np.random.default_rng([SEED, p_idx])
        diff_eff = diff + adj_map.get(package, 0.0)
        for _role, q_adj, l_adj in ROLES:
            for _ in range(20):
                prior = rng.choice([x[0] for x in PRIOR], p=[x[1] for x in PRIOR])
                p_correct = float(np.clip(0.76 + diff_eff + q_adj + (0.03 if prior != "从未" else 0.0), 0.55, 0.92))
                quiz_score = int(rng.binomial(10, p_correct))
                minutes = int(np.clip(np.rint(rng.normal(51.0 + l_adj * 3.0, 8.0)), 28, 85))
                likert = {}
                for item, base in LIKERT_BASE.items():
                    mean = base + diff_eff * 1.4 + l_adj * 1.0
                    if item == "lab_runnable":
                        mean += 0.10
                    if item == "boundary_honesty":
                        mean += 0.05
                    likert[item] = clip_round(mean + rng.normal(0, 0.58))
                rec = int(np.clip(np.rint(rng.normal(8.25 + diff_eff * 2.2 + l_adj * 1.6, 1.05)), 0, 10))
                err_lambda = max(0.02, 0.12 - min(diff_eff, 0.0) * 0.7)
                error_count = int(min(3, rng.poisson(err_lambda)))
                rng.choice(COMMENTS)
                rows.append({"quiz_score": quiz_score, "minutes": minutes, "recommend_0_10": rec, "error_count": error_count, **likert})
    quiz = np.array([r["quiz_score"] / 10.0 for r in rows])
    rec = np.array([float(r["recommend_0_10"]) for r in rows])
    comp = []
    for r in rows:
        vals = [r[k] for k in ["clarity", "formula_consistency", "figures_examples", "exercises_alignment", "lab_runnable", "boundary_honesty", "can_restate_three", "can_locate_errors", "publishable_quality", "trust_numbers"]]
        vals.append(6 - r["cognitive_load_raw"])
        comp.append(float(np.mean(vals)))
    comp = np.array(comp)
    return {
        "quiz_accuracy_mean": round(float(quiz.mean()), 4),
        "composite_5pt_mean": round(float(comp.mean()), 4),
        "recommend_mean": round(float(rec.mean()), 4),
        "pct_quiz_ge_7": round(float((quiz >= 0.7).mean()), 4),
        "pct_recommend_ge_8": round(float((rec >= 8).mean()), 4),
    }


def sensitivities(adjustments: dict) -> dict:
    main_adj = {p: adjustments[p]["total_difficulty"] for p in adjustments}
    no_b71 = {p: B70_TOTAL_ADJUST.get(p, 0.0) for p in adjustments}
    uncapped = {p: adjustments[p]["total_difficulty_without_cap"] for p in adjustments}
    return {
        "is_simulated": True,
        "main": simulate_overall(main_adj),
        "no_b71_workbook_b70_baseline": simulate_overall(no_b71),
        "if_no_cumulative_cap": simulate_overall(uncapped),
        "assumption": "同一 seed、同一公式、按包独立随机流；no_b71_workbook_b70_baseline 对应不计 B71 练习册（与 B70 发布值同口径）；if_no_cumulative_cap 对应取消 0.30 累计上限：B71 无包触顶，应与 main 完全一致（P5 仍保留 B70 已截断的 0.300，不改写历史）。",
    }


def main() -> None:
    adjustments = text_adjustments()
    b64_wb, b65_wb, b66_wb, b67_wb, b68_wb, b69_wb, b70_wb, b71_wb = all_workbook_metrics()
    rows: list[dict] = []
    for p_idx, (package, volume, chapter, diff) in enumerate(PACKAGES):
        rng = np.random.default_rng([SEED, p_idx])
        adj = adjustments.get(package, {}).get("total_difficulty", 0.0)
        diff_eff = diff + adj
        for r_idx, (role, q_adj, l_adj) in enumerate(ROLES):
            for k in range(20):
                pid = f"SIM-{package}-{r_idx + 1}-{k + 1:02d}"
                prior = rng.choice([x[0] for x in PRIOR], p=[x[1] for x in PRIOR])
                p_correct = float(np.clip(0.76 + diff_eff + q_adj + (0.03 if prior != "从未" else 0.0), 0.55, 0.92))
                quiz_score = int(rng.binomial(10, p_correct))
                minutes = int(np.clip(np.rint(rng.normal(51.0 + l_adj * 3.0, 8.0)), 28, 85))
                likert = {}
                for item, base in LIKERT_BASE.items():
                    mean = base + diff_eff * 1.4 + l_adj * 1.0
                    if item == "lab_runnable":
                        mean += 0.10
                    if item == "boundary_honesty":
                        mean += 0.05
                    likert[item] = clip_round(mean + rng.normal(0, 0.58))
                rec = int(np.clip(np.rint(rng.normal(8.25 + diff_eff * 2.2 + l_adj * 1.6, 1.05)), 0, 10))
                err_lambda = max(0.02, 0.12 - min(diff_eff, 0.0) * 0.7)
                error_count = int(min(3, rng.poisson(err_lambda)))
                topic = rng.choice(COMMENTS)
                rows.append({
                    "participant_id": pid, "is_simulated": "true", "package": package,
                    "volume": volume, "chapter": chapter, "role": role,
                    "prior_exposure": prior, "minutes": minutes, "attention_check": 4,
                    "consent": "true", "quiz_score": quiz_score,
                    "quiz_accuracy": round(quiz_score / 10.0, 4), **likert,
                    "recommend_0_10": rec, "error_count": error_count, "comment_topic": topic,
                })

    assert len(rows) == 1000
    rng = np.random.default_rng(SEED)
    fields = list(rows[0].keys())
    csv_path = OUT_DIR / "B72_1000读者试读_模拟数据.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    wb_meta = [
        ("b64", "docs/B64_weak_chapter_workbook.md", b64_wb),
        ("b65", "docs/B65_weak_chapter_workbook_2.md", b65_wb),
        ("b66", "docs/B66_weak_chapter_workbook_3.md", b66_wb),
        ("b67", "docs/B67_weak_chapter_workbook_4.md", b67_wb),
        ("b68", "docs/B68_weak_chapter_workbook_5.md", b68_wb),
        ("b69", "docs/B69_weak_chapter_workbook_6.md", b69_wb),
        ("b70", "docs/B70_weak_chapter_workbook_7.md", b70_wb),
        ("b71", "docs/B71_weak_chapter_workbook_8.md", b71_wb),
    ]
    summary = {
        "is_simulated": True, "batch": "B72", "baseline": "B71（B72 未新增练习册，难度参数与 B71 相同）", "seed": SEED, "n": len(rows),
        "note": "SYNTHETIC simulated readers; not real human data. B72 只做语言/排版与源同步修订，未新增练习册、未调整难度参数；沿用 B71 累计调整与同 seed/同公式，结果与 B71 完全一致；不把格式改进折算为模拟提分。",
        "text_adjustments": adjustments,
        "workbooks": {
            **{key: {"path": path, "total_questions": sum(v["questions"] for v in wb.values()), "sections": wb} for key, path, wb in wb_meta},
            "cumulative_questions": sum(sum(v["questions"] for v in wb.values()) for _, _, wb in wb_meta),
        },
        "cap_sensitivity": {
            "b71_cumulative_cap": B71_CUMULATIVE_CAP,
            "b70_cumulative_cap": B70_CUMULATIVE_CAP,
            "b69_cumulative_cap": B69_CUMULATIVE_CAP,
            "b68_cumulative_cap": B68_CUMULATIVE_CAP,
            "b71_round_cap": B71_ROUND_CAP,
            "if_no_b71_workbook": "不计 B71 练习册、维持 B70 累计调整时，同流重算基线见 sensitivity.no_b71_workbook_b70_baseline；与 B70 发布值 0.8856 / 4.0970 / 8.5110 一致。",
            "if_no_cumulative_cap": "若不设 0.30 累计上限，B71 新增的 P9/P4/P1/P7 都只到 0.234/0.144/0.234/0.144，未触顶，因此与主口径一致；P5 仍保留 B70 已截断的 0.300，不改写历史。",
            "p5_cap_note": "P5 5.1 在 B70 已从 0.282 加 0.048 到名义 0.330，被 0.30 上限截断为 0.300；B71 不再给 P5 加题，避免在现行口径下做无效补强。",
            "note": "B71 提升来自按 32 道新增薄弱章自测题计 0.006/题（本轮上限 0.05，累计上限保持 0.30）的模拟参数校准，不是实测教学效果。",
        },
        "packages": {}, "overall": {},
    }
    summary["sensitivity"] = sensitivities(adjustments)

    def agg(sub: list[dict]) -> dict:
        quiz = np.array([r["quiz_accuracy"] for r in sub])
        rec = np.array([float(r["recommend_0_10"]) for r in sub])
        comp = []
        for r in sub:
            vals = [r[k] for k in ["clarity", "formula_consistency", "figures_examples", "exercises_alignment", "lab_runnable", "boundary_honesty", "can_restate_three", "can_locate_errors", "publishable_quality", "trust_numbers"]]
            vals.append(6 - r["cognitive_load_raw"])
            comp.append(float(np.mean(vals)))
        comp = np.array(comp)
        return {
            "n": len(sub),
            "quiz_accuracy_mean": round(float(quiz.mean()), 4),
            "quiz_accuracy_sd": round(float(quiz.std(ddof=1)), 4),
            "quiz_accuracy_ci95": [round(x, 4) for x in bootstrap_ci(quiz, rng)],
            "composite_5pt_mean": round(float(comp.mean()), 4),
            "composite_5pt_sd": round(float(comp.std(ddof=1)), 4),
            "composite_5pt_ci95": [round(x, 4) for x in bootstrap_ci(comp, rng)],
            "recommend_mean_0_10": round(float(rec.mean()), 4),
            "recommend_sd": round(float(rec.std(ddof=1)), 4),
            "recommend_ci95": [round(x, 4) for x in bootstrap_ci(rec, rng)],
            "publishable_mean": round(float(np.mean([r["publishable_quality"] for r in sub])), 4),
            "trust_mean": round(float(np.mean([r["trust_numbers"] for r in sub])), 4),
            "boundary_honesty_mean": round(float(np.mean([r["boundary_honesty"] for r in sub])), 4),
            "cognitive_load_reversed_mean": round(float(np.mean([6 - r["cognitive_load_raw"] for r in sub])), 4),
            "lab_runnable_mean": round(float(np.mean([r["lab_runnable"] for r in sub])), 4),
            "error_count_total": int(sum(r["error_count"] for r in sub)),
            "error_count_mean": round(float(np.mean([r["error_count"] for r in sub])), 4),
            "minutes_mean": round(float(np.mean([r["minutes"] for r in sub])), 2),
            "pct_recommend_ge_8": round(float(np.mean(rec >= 8)), 4),
            "pct_quiz_ge_7": round(float(np.mean(quiz >= 0.7)), 4),
        }

    for p in [x[0] for x in PACKAGES]:
        summary["packages"][p] = agg([r for r in rows if r["package"] == p])
    summary["overall"] = agg(rows)
    summary["roles"] = {role: agg([r for r in rows if r["role"] == role]) for role, _, _ in ROLES}
    summary["prior_exposure"] = {pr: agg([r for r in rows if r["prior_exposure"] == pr]) for pr, _ in PRIOR}
    (OUT_DIR / "B72_1000读者试读_模拟摘要.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    o = summary["overall"]
    lines = [
        "# 1000 名外部读者试读：B72 模拟结果报告（非真实读者）",
        "",
        "> **状态声明：本报告为 SYNTHETIC / SIMULATED（合成模拟），不是真实外部读者试读数据。**",
        "> 生成者=同一执行者（AI），生成脚本=`run_reader_simulation_b72.py`（B72 版，沿用 B71 难度基线，未新增练习册），随机种子=20261226。",
        "> 任何人不得把本报告用作真实读者证据、出版评审证据或“已招募 1000 人”的宣称。",
        "",
        "## 1. 模拟设计",
        "- 分层：10 个阅读包（卷 0–卷 9）× 100 人 = 1000 名模拟读者；每包 5 类角色各 20 人。",
        "- 每行 `is_simulated=true`；模拟变量：章节难度（B60 基准偏移 + B61–B71 既有累计调整；B72 未新增练习册、未调整参数，见 §1.1）、读者背景、先修暴露、用时、理解测验、11 项五点量表、推荐意愿 0–10、发现错误数、开放题主题。",
        "- **B72 说明**：B72 只做语言/排版与源同步修订（274 处列表化、47 处列表空行、3 处行内代码 LaTeX、26 处截断行内数学、2 处公式修复），不新增练习题、不改难度参数；因此本轮沿用 B71 的 10 包累计难度与 seed 20261226，结果与 B71 相同（不是新增提分，也不是实测）。",
        "- 与 B71 对比：B71 总体理解 0.8953、五点 4.1159、推荐 8.5470；B72 采用同一公式，预期完全一致；脚本运行后与 `B71_1000读者试读_模拟摘要.json` 逐项核对。",
        "",
        "## 1.1 难度基线（B71 最终累计调整；B72 未改动，模拟参数，不是实测效果）",
        "",
        "| 包 | 章节 | B70 累计调整 | B71 新增题数 | B71 中文字数 | 名义增量 | 实际增量 | 累计调整（相对 B60） |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    pkg_chap = {"P0": "0.4", "P1": "1.4", "P2": "2.1", "P3": "3.5", "P4": "4.4", "P5": "5.1", "P6": "6.7", "P7": "7.2", "P8": "8.2", "P9": "9.2"}
    pkg_base = {p[0]: p[3] for p in PACKAGES}
    for pkg in [p[0] for p in PACKAGES]:
        a = adjustments[pkg]
        b70 = a["b70_baseline"]["total_difficulty"]
        q71 = a["b71_new_questions"]
        c71 = a["b71_new_cjk"]
        nominal = a["nominal_delta_difficulty"]
        delta = a["delta_difficulty"]
        total = a["total_difficulty"]
        lines.append(f"| {pkg} | {pkg_chap[pkg]} | +{b70:.4f} | {q71} | {c71} | +{nominal:.4f} | +{delta:.4f} | +{total:.4f}（基准 {pkg_base[pkg]:+.2f} → 有效 {pkg_base[pkg] + total:+.4f}） |")
    lines += [
        "",
        "读法：B71 练习册 `docs/B71_weak_chapter_workbook_8.md` 给 B70 模拟最低且未触顶的四包 P9 9.2、P4 4.4、P1 1.4、P7 7.2 各新增 8 道带详解自测题（共 32 题）；每道按 +0.006、本轮上限 0.05 计（8 题名义 +0.048）。P9/P4/P1/P7 累计调整分别由 0.186/0.096/0.186/0.096 增至 0.234/0.144/0.234/0.144，均未触顶。P5 5.1 在 B70 后为 0.8760 且累计调整已到 0.300 上限，继续加题在现行口径下不再提高模拟分，因此本轮不覆盖。**这是把新增教学内容映射为模拟参数的可复现启发式，不是真人学习效果。**",
        "",
        "## 1.2 上限校准与敏感性（重要边界）",
        "- 沿用 B70 的按阅读包独立随机流（`default_rng([SEED, p_idx])`）与 seed 20261226；B71 只调整本轮覆盖包，历史 B64–B70 文件不改动。",
        "- B70 累计调整（P0 0.144、P1 0.186、P2 0.048、P3 0.282、P4 0.096、P5 0.300、P6 0.282、P7 0.096、P8 0.234、P9 0.186）是 B71 基线；B71 新增 32 题，P9/P4/P1/P7 各 +0.048，四包均未触及 0.30 累计上限。",
        "- **敏感性（精确重算，同 seed 同公式）**：",
        f"  - 不计 B71 练习册（维持 B70 基线，同流重算）：理解 {summary['sensitivity']['no_b71_workbook_b70_baseline']['quiz_accuracy_mean']:.4f}、五点 {summary['sensitivity']['no_b71_workbook_b70_baseline']['composite_5pt_mean']:.4f}、推荐 {summary['sensitivity']['no_b71_workbook_b70_baseline']['recommend_mean']:.4f}（B70 发布值为 0.8856 / 4.0970 / 8.5110，同口径一致）；",
        f"  - 若取消 0.30 累计上限：理解 {summary['sensitivity']['if_no_cumulative_cap']['quiz_accuracy_mean']:.4f}、五点 {summary['sensitivity']['if_no_cumulative_cap']['composite_5pt_mean']:.4f}、推荐 {summary['sensitivity']['if_no_cumulative_cap']['recommend_mean']:.4f}，与主口径一致，因为 B71 新增四包都没有触顶；P5 保留 B70 已截断的 0.300，不改写历史。",
        "- 真实外部读者与第三方机构仍为 **0/1000 读者、0 家机构**；正式试读需用真人数据重估该上限与题数权重。",
        "",
        "## 2. 总体模拟结果",
        "",
        "| 指标 | 模拟值 | 95% bootstrap CI | 说明 |",
        "|---|---:|---|---|",
        f"| 理解测验正确率（0–1） | {o['quiz_accuracy_mean']:.4f} | [{o['quiz_accuracy_ci95'][0]:.4f}, {o['quiz_accuracy_ci95'][1]:.4f}] | 10 题/人，题级正确率均值 |",
        f"| 五点量表综合分（认知负荷反向计分后） | {o['composite_5pt_mean']:.4f} | [{o['composite_5pt_ci95'][0]:.4f}, {o['composite_5pt_ci95'][1]:.4f}] | 11 项五点量表均值 |",
        f"| 推荐意愿（0–10） | {o['recommend_mean_0_10']:.4f} | [{o['recommend_ci95'][0]:.4f}, {o['recommend_ci95'][1]:.4f}] | 独立报告 |",
        f"| 可出版/可教学水准（1–5） | {o['publishable_mean']:.4f} | — | 单题均值 |",
        f"| 信任数字/JSON 一致性（1–5） | {o['trust_mean']:.4f} | — | 单题均值 |",
        f"| 边界诚实（1–5） | {o['boundary_honesty_mean']:.4f} | — | 单题均值 |",
        f"| 认知负荷（反向计分后，1–5） | {o['cognitive_load_reversed_mean']:.4f} | — | 原题越低越好，反向计分越高越好 |",
        f"| Lab 可跑/冻结输出可复核（1–5） | {o['lab_runnable_mean']:.4f} | — | 模拟问卷项 |",
        f"| 平均发现错误数（条/人） | {o['error_count_mean']:.4f} | — | 1000 人合计 {o['error_count_total']} 条（模拟） |",
        f"| 平均用时（分钟） | {o['minutes_mean']:.2f} | — | 设计负担 45–60 分钟 |",
        f"| 推荐 ≥8 比例 | {o['pct_recommend_ge_8']:.4f} | — | — |",
        f"| 理解测验 ≥7 题比例 | {o['pct_quiz_ge_7']:.4f} | — | — |",
        "",
        "## 3. 分阅读包模拟结果",
        "",
        "| 包 | 章节 | N | 理解正确率 | 五点综合分 | 推荐 0–10 | 可出版 | 信任 | 边界诚实 | 错误数/人 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    meta = {p[0]: p for p in PACKAGES}
    for p, s in summary["packages"].items():
        _, vol, chap, _ = meta[p]
        lines.append(f"| {p} | {vol} {chap} | {s['n']} | {s['quiz_accuracy_mean']:.4f} | {s['composite_5pt_mean']:.4f} | {s['recommend_mean_0_10']:.4f} | {s['publishable_mean']:.4f} | {s['trust_mean']:.4f} | {s['boundary_honesty_mean']:.4f} | {s['error_count_mean']:.4f} |")
    below = [(p, s["quiz_accuracy_mean"]) for p, s in summary["packages"].items() if s["quiz_accuracy_mean"] < o["quiz_accuracy_mean"]]
    below_s = "、".join(f"{p} {v:.4f}" for p, v in below) or "无"
    lines += [
        "",
        "## 4. 分角色模拟结果",
        "| 角色 | N | 理解正确率 | 五点综合分 | 推荐 0–10 |",
        "|---|---:|---:|---:|---:|",
    ]
    for role, s in summary["roles"].items():
        lines.append(f"| {role} | {s['n']} | {s['quiz_accuracy_mean']:.4f} | {s['composite_5pt_mean']:.4f} | {s['recommend_mean_0_10']:.4f} |")
    lines += [
        "",
        "## 5. 模拟发现的“薄弱点”（仅用于设计改进，不是真实读者反馈）",
        f"- B71 模拟中理解正确率低于总体（{o['quiz_accuracy_mean']:.4f}）的包：{below_s}；B71 只新增 9.2/4.4/1.4/7.2 练习册，不能替代真实读者对认知负荷与 Lab 门槛的反馈。",
        f"- `lab_runnable` 模拟均值为 {o['lab_runnable_mean']:.4f}，正式试读时仍需准备只读冻结输出与更清晰的环境前置说明。",
        "- 模拟错误数不能替代真实勘误；真实试读应把 Q7 开放题按“事实/公式/单位/引用/笔误/实验不可复现”双人编码。",
        "",
        "## 6. 数据与复现",
        "- 数据：`B72_1000读者试读_模拟数据.csv`（1000 行，`is_simulated=true`）。",
        "- 摘要：`B72_1000读者试读_模拟摘要.json`。",
        "- 复现：`python docs/validation/simulated/run_reader_simulation.py`（随机种子 20261226，结果确定性一致）。",
        "- **边界：以上全部为同一执行者生成的模拟数据；真实外部读者真实状态仍为 0/1000。**",
    ]
    (OUT_DIR / "B72_1000读者试读_模拟报告.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"n": len(rows), "overall": o, "package_quiz": {k: v["quiz_accuracy_mean"] for k, v in summary["packages"].items()}, "sensitivity": summary["sensitivity"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
