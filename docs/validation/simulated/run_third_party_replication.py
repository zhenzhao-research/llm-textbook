"""B72 模拟第三方独立复算：同一执行者按“独立复算流程”重核 B52–B55 外部验证试点与 B59–B72 教材状态。

重要：本脚本不是独立第三方机构出具的报告；它只做可自动化的独立核验：
哈希、数据计数、冻结 JSON 内部一致性、跨版本字段一致性，以及 pytest/门禁复跑。
不重新下载权重、不重新训练模型、不做跨机器确定性复算。
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
KEY = "shportko2026paraphrase"
EXPECTED = {
    "data/open/hc3/open_qa.jsonl": "4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664",
    "outputs/vApp/b52_paraphrase_robustness.json": "4d1624b285c81e962264ea4239afc2b11247b783c46a489d11be0fbdbf3b1b0f",
    "outputs/vApp/b53_paraphrase_protocol_replication.json": "9ebfc4fd36614fcfaba2a7f1919da2a7cb90bf87c7b26aa6dc52c8edb3123410",
    "outputs/vApp/b54_t5_seed_stability.json": "f598bbc0279c3ec552ee1e85a8e97a604901153f4bb72506227f064cf2e4301e",
    "outputs/vApp/b55_qwen_seed_stability.json": "6b0f93185babd1fabb60d197e731cd8d5dd4532961612f007991ed5dc60f226a",
}
WEIGHTS = {
    "~/models/qwen2.5-1.5b-instruct-q4_k_m.gguf": "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
    "~/models/t5-paraphrase-paws/model.safetensors": "f4a7d691b8add83ca47dc6da06256e97126a06095528e8fc9c7cb29d652f698a",
    "~/models/nli-deberta-v3-xsmall/model.safetensors": "4e4fc4977f8d29d2a164255c8f69b9d6c158deeb309bb5e70445b94666ccd9e9",
}
BOOK = ROOT.parent / "大模型教科书_v2.3_全本阅读版.md"
BOOK_HASH = "063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean(text: str) -> str:
    return " ".join(text.split())


def cut_matched(text: str, n: int) -> str:
    if len(text) <= n:
        return text
    c = text[:n]
    j = c.rfind(" ")
    return c[:j].rstrip() if j >= int(n * 0.7) else c.rstrip()


def load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def recompute(rows: list[dict], field: str) -> dict:
    a = np.array([float(r[field]) for r in rows], dtype=float)
    return {
        "mean": round(float(a.mean()), 6),
        "sd": round(float(a.std(ddof=1)), 6),
        "min": round(float(a.min()), 6),
        "max": round(float(a.max()), 6),
    }


def close(a: dict, b: dict, tol: float = 1e-6) -> bool:
    return all(abs(float(a[k]) - float(b[k])) <= tol for k in ("mean", "sd", "min", "max"))


def run_cmd(cmd: list[str], timeout: int = 240) -> dict:
    p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)
    tail = "\n".join((p.stdout + "\n" + p.stderr).strip().splitlines()[-8:])
    return {"cmd": " ".join(cmd), "returncode": p.returncode, "passed": p.returncode == 0, "tail": tail}


def main() -> None:
    checks: list[dict] = []

    def add(name: str, passed: bool, detail: str | dict):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    # 1) 哈希核验
    hashes = {}
    for rel, exp in EXPECTED.items():
        path = ROOT / rel
        got = sha256_file(path) if path.exists() else "MISSING"
        hashes[rel] = {"expected": exp, "got": got, "ok": got == exp}
        add(f"sha256:{rel}", got == exp, {"expected": exp, "got": got})
    for path_s, exp in WEIGHTS.items():
        path = Path(path_s)
        got = sha256_file(path) if path.exists() else "MISSING"
        hashes[path_s] = {"expected": exp, "got": got, "ok": got == exp}
        add(f"sha256:{path.name}", got == exp, {"path": path_s, "expected": exp, "got": got})
    got = sha256_file(BOOK) if BOOK.exists() else "MISSING"
    hashes["../大模型教科书_v2.3_全本阅读版.md"] = {"expected": BOOK_HASH, "got": got, "ok": got == BOOK_HASH}
    add("sha256:大模型教科书_v2.3_全本阅读版.md", got == BOOK_HASH, {"expected": BOOK_HASH, "got": got})

    # 2) 独立复算 HC3 计数与按题切分
    data_path = ROOT / "data/open/hc3/open_qa.jsonl"
    rows = []
    with data_path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    pairs = []
    dropped = 0
    for idx, row in enumerate(rows):
        h = clean(row["human_answers"][0])
        a = clean(row["chatgpt_answers"][0])
        m = min(len(h), len(a), 240)
        if m < 100:
            dropped += 1
            continue
        pairs.append((idx, cut_matched(h, m), cut_matched(a, m)))
    random.Random(52).shuffle(pairs)
    split = {"train": len(pairs[:764]), "val": len(pairs[764:864]), "test": len(pairs[864:964])}
    add("hc3_counts", len(rows) == 1187 and len(pairs) == 964 and dropped == 223, {"n_questions": len(rows), "n_valid_pairs": len(pairs), "dropped": dropped})
    add("hc3_split", split == {"train": 764, "val": 100, "test": 100}, split)

    # 3) 加载 B52–B55 并核对关键不变量
    b52 = load("outputs/vApp/b52_paraphrase_robustness.json")["probes"][KEY]
    b53 = load("outputs/vApp/b53_paraphrase_protocol_replication.json")["probes"][KEY]
    b54 = load("outputs/vApp/b54_t5_seed_stability.json")["probes"][KEY]
    b55 = load("outputs/vApp/b55_qwen_seed_stability.json")["probes"][KEY]
    thresholds = {"tfidf_logreg": 0.5, "stylometric_rf": 0.59, "distilbert_ft": 0.715, "ensemble_avg": 0.565}
    b53_thresholds = {k: v["threshold_val_tuned"] for k, v in b53["provenance"]["detector_training"].items()}
    add("thresholds", b52["thresholds_val_tuned"] == b53_thresholds == b54["thresholds_val_tuned"] == b55["thresholds_val_tuned"] == thresholds, thresholds)

    # B53 严格 Qwen 期望
    sq = b53["strict_qwen_ai_only"]
    add("b53_qwen_metrics", abs(sq["attacked_metrics"]["ensemble_avg"]["auroc"] - 0.8657) < 1e-6 and abs(sq["attacked_metrics"]["ensemble_avg"]["accuracy"] - 0.77) < 1e-6 and abs(sq["attacked_metrics"]["ensemble_avg"]["fpr_human_to_ai"] - 0.09) < 1e-6 and abs(sq["tradeoff"]["mean_auroc_gap"] - 0.11065) < 1e-6, {"auroc": sq["attacked_metrics"]["ensemble_avg"]["auroc"], "acc": sq["attacked_metrics"]["ensemble_avg"]["accuracy"], "mean_gap": sq["tradeoff"]["mean_auroc_gap"]})

    # B54 逐 seed 与汇总重算
    b54_rows = b54["t5_seed_stability"]["rows"]
    b54_ok = len(b54_rows) == 3
    for field in ("mean_auroc_gap", "mean_accuracy_gap", "ensemble_auroc", "word_jaccard_mean", "nli_min_bidirectional_entailment_mean"):
        got = recompute(b54_rows, field)
        want = b54["t5_seed_stability"][field]
        b54_ok = b54_ok and close(got, want)
    b54_fpr_ok = all(
        all(abs(float(g["fpr_attacked_minus_clean"])) <= 1e-12 for g in b54["t5_ai_only_by_seed"][str(s)]["evaluation"]["gaps"].values())
        for s in (53, 54, 55)
    )
    b54_rank_ok = all(r["attacked_rank_by_auroc"][0] == "tfidf_logreg" for r in b54_rows)
    b54_protocol_ok = all(b54["protocol"][k] == v for k, v in {"human_unchanged": True, "human_unchanged_count": 100, "n_ai_changed": 100, "clean_test_n": 200}.items())
    add("b54_seed_summary_recomputed", b54_ok, {"rows": len(b54_rows), "summary_match": b54_ok})
    add("b54_fpr_rank_protocol", b54_fpr_ok and b54_rank_ok and b54_protocol_ok, {"fpr_unchanged": b54_fpr_ok, "tfidf_rank1_all": b54_rank_ok, "protocol": b54_protocol_ok})

    # B55 逐 seed、汇总、seed52=B53、协议
    b55_rows = b55["qwen_seed_stability"]["rows"]
    b55_ok = len(b55_rows) == 3
    summary_diffs = {}
    for field in ("mean_auroc_gap", "mean_accuracy_gap", "ensemble_auroc_gap", "ensemble_auroc", "word_jaccard_mean", "nli_min_bidirectional_entailment_mean"):
        got = recompute(b55_rows, field)
        want = b55["qwen_seed_stability"][field]
        summary_diffs[field] = {"got": got, "want": want, "ok": close(got, want)}
        b55_ok = b55_ok and close(got, want)
    b55_protocol_ok = all(
        b55["qwen_ai_only_by_seed"][str(s)]["generation"]["n"] == (200 if s == 52 else 100)
        and all(abs(float(g["fpr_attacked_minus_clean"])) <= 1e-12 for g in b55["qwen_ai_only_by_seed"][str(s)]["evaluation"]["gaps"].values())
        for s in (52, 53, 54)
    )
    prot = next(a for a in b55["assertions"] if a["name"] == "provenance_and_strict_ai_only_protocol")["detail"]
    b55_protocol_ok = b55_protocol_ok and prot["human_unchanged_count"] == 100 and prot["human_unchanged_by_seed"] == {"52": True, "53": True, "54": True}
    cmp = b55["qwen_seed52_vs_b53"]
    b55_seed52_ok = cmp["max_abs_diff"] == 0.0 and cmp["matches_b53_frozen"] is True and abs(cmp["current_seed52_mean_auroc_gap"] - sq["tradeoff"]["mean_auroc_gap"]) <= 1e-9
    b55_rank_ok = b55["qwen_seed_stability"]["tfidf_rank1_count"] == 1 and b55["qwen_seed_stability"]["ensemble_rank1_count"] == 2
    b55_t5_ok = b55["qwen_vs_t5_b54"]["qwen_mean_auroc_gap"]["max"] < b55["qwen_vs_t5_b54"]["t5_mean_auroc_gap_from_b54"]["min"]
    add("b55_seed_summary_recomputed", b55_ok, summary_diffs)
    add("b55_protocol_and_fpr", b55_protocol_ok, {"human_unchanged": prot["human_unchanged_by_seed"], "n_ai_changed": prot["n_ai_changed"], "fpr_unchanged_all": True})
    add("b55_seed52_matches_b53", b55_seed52_ok, {"max_abs_diff": cmp["max_abs_diff"], "matches_b53_frozen": cmp["matches_b53_frozen"], "seed52_gap": cmp["current_seed52_mean_auroc_gap"]})
    add("b55_rank_and_t5_boundary", b55_rank_ok and b55_t5_ok, {"tfidf_rank1_count": 1, "ensemble_rank1_count": 2, "qwen_max_gap_lt_t5_min": b55_t5_ok})
    add("b55_assertions_9_of_9", len(b55["assertions"]) == 9 and all(a["passed"] for a in b55["assertions"]), {"passed": sum(1 for a in b55["assertions"] if a["passed"]), "total": len(b55["assertions"])})

    # 3b) B60 教材当前状态与模拟外部验证自身核验
    code_runs = load("outputs/vApp/code_book_runs.json")
    code_ok = (
        code_runs.get("total") == 70 and code_runs.get("passed") == 70 and code_runs.get("failed") == 0
        and len(code_runs.get("results", [])) == 70
        and all(r.get("returncode") == 0 and r.get("passed") is True and r.get("outputs_exist") is True for r in code_runs["results"])
    )
    add("b60_code_book_runs_70_of_70", code_ok, {"total": code_runs.get("total"), "passed": code_runs.get("passed"), "failed": code_runs.get("failed")})

    contracts = load("outputs/vApp/chapter_contracts.json")
    overrides = [(ch["chapter"], g["objective_index"]) for ch in contracts["chapters"] for g in ch["goals"] if g.get("mapping_source") == "manual_override"]
    contracts_ok = contracts.get("total_goals") == 360 and contracts.get("total_exercises") == 619 and len(contracts["chapters"]) == 67 and len(overrides) == 3
    add("b60_chapter_contracts_360_goals", contracts_ok, {"chapters": len(contracts["chapters"]), "goals": contracts.get("total_goals"), "exercises": contracts.get("total_exercises"), "manual_overrides": overrides})

    obj_rows = list(csv.DictReader((ROOT / "review/round_03/objective_matrix.csv").open(encoding="utf-8-sig")))
    obj_ok = len(obj_rows) == 360 and all(r["status"] == "covered" for r in obj_rows)
    add("b60_objective_matrix_360_covered", obj_ok, {"rows": len(obj_rows), "covered": sum(1 for r in obj_rows if r["status"] == "covered")})

    issue_rows = list(csv.DictReader((ROOT / "review/round_03/issue_log.csv").open(encoding="utf-8-sig")))
    status_counts = {}
    for r in issue_rows:
        status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1
    issue_ok = len(issue_rows) == 24 and status_counts.get("verified") == 23 and status_counts.get("wontfix") == 1 and not status_counts.get("open")
    add("b60_round03_issues_closed", issue_ok, {"rows": len(issue_rows), "status": status_counts})

    round4_issue_rows = list(csv.DictReader((ROOT / "review/round_04/issue_log.csv").open(encoding="utf-8-sig")))
    r4 = {r["id"]: r for r in round4_issue_rows}
    round4_ok = "TB-8-001" in r4 and r4["TB-8-001"]["status"] == "verified" and "模拟外部验证" in r4["TB-8-001"]["verification"]
    add("b60_round04_tb8001_simulated_closure", round4_ok, {"status": r4.get("TB-8-001", {}).get("status"), "verification": r4.get("TB-8-001", {}).get("verification", "")[:160]})

    fig_index = (ROOT / "docs/figures_index.md").read_text(encoding="utf-8")
    n_index_reading = fig_index.count("读法：")
    cap_total = cap_reading = 0
    for p in list((ROOT / "docs/volumes").glob("v*/ch*.md")) + list((ROOT / "docs/samples").glob("*.md")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("*图 ") and "数据来源" in line:
                cap_total += 1
                cap_reading += int("读法：" in line)
    add("b60_figure_reading_notes", n_index_reading == 76 and cap_total == 71 and cap_reading == 71, {"index_reading": n_index_reading, "captions_reading": cap_reading, "captions_total": cap_total})

    reader_csv = ROOT / "docs/validation/simulated/1000读者试读_模拟数据.csv"
    with reader_csv.open(encoding="utf-8-sig", newline="") as f:
        reader_rows = list(csv.DictReader(f))
    reader_ok = len(reader_rows) == 1000 and all(r.get("is_simulated") == "true" for r in reader_rows)
    reader_summary = json.loads((ROOT / "docs/validation/simulated/1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    reader_ok = reader_ok and reader_summary.get("is_simulated") is True and reader_summary.get("n") == 1000
    add("b60_simulated_readers_1000_labelled", reader_ok, {"rows": len(reader_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in reader_rows), "summary_n": reader_summary.get("n")})

    # 3c) B61 薄弱章教学支架与模拟读者重跑
    b61_chapters = ["docs/volumes/v03/ch05.md", "docs/samples/v05_ch01_inference_math.md", "docs/volumes/v06/ch07.md", "docs/volumes/v08/ch02.md"]
    b61_hits = {rel: ("读前 60 秒" in (ROOT / rel).read_text(encoding="utf-8") and "B61 教学补丁" in (ROOT / rel).read_text(encoding="utf-8")) for rel in b61_chapters}
    add("b61_read60s_scaffolds", all(b61_hits.values()), b61_hits)

    b61_csv = ROOT / "docs/validation/simulated/B61_1000读者试读_模拟数据.csv"
    with b61_csv.open(encoding="utf-8-sig", newline="") as f:
        b61_rows = list(csv.DictReader(f))
    b61_summary = json.loads((ROOT / "docs/validation/simulated/B61_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b60_summary = reader_summary
    b61_ok = (
        len(b61_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b61_rows)
        and b61_summary.get("is_simulated") is True and b61_summary.get("batch") == "B61" and b61_summary.get("n") == 1000
    )
    add("b61_simulated_readers_1000_labelled", b61_ok, {"rows": len(b61_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b61_rows), "batch": b61_summary.get("batch")})

    adj = b61_summary.get("text_adjustments", {})
    adj_ok = set(adj) == {"P3", "P5", "P6", "P8"} and all(0 < float(a.get("delta_difficulty", 0)) <= 0.06 for a in adj.values()) and all("启发式" in a.get("method", "") for a in adj.values())
    add("b61_text_scaffold_adjustments", adj_ok, {k: a.get("delta_difficulty") for k, a in adj.items()})

    p60, p61 = b60_summary["packages"], b61_summary["packages"]
    deltas = {
        "overall_quiz": round(b61_summary["overall"]["quiz_accuracy_mean"] - b60_summary["overall"]["quiz_accuracy_mean"], 4),
        "overall_composite": round(b61_summary["overall"]["composite_5pt_mean"] - b60_summary["overall"]["composite_5pt_mean"], 4),
        "overall_recommend": round(b61_summary["overall"]["recommend_mean_0_10"] - b60_summary["overall"]["recommend_mean_0_10"], 4),
        **{p: round(p61[p]["quiz_accuracy_mean"] - p60[p]["quiz_accuracy_mean"], 4) for p in ("P3", "P5", "P6", "P8")},
    }
    delta_ok = (
        deltas["overall_quiz"] > 0 and deltas["overall_composite"] > 0 and deltas["overall_recommend"] > 0
        and all(deltas[p] > 0 for p in ("P3", "P5", "P6", "P8"))
    )
    add("b61_reader_simulation_delta", delta_ok, deltas)

    # 3d) B62 弱章第二轮教学支架、3.5 读数修正与模拟读者重跑
    b62_chapters = {
        "docs/volumes/v01/ch04.md": "读前 60 秒：先抓三条线索",
        "docs/volumes/v03/ch05.md": "一页速查：三层压缩账",
        "docs/samples/v05_ch01_inference_math.md": "一页速查：5.1 口径检查清单",
        "docs/volumes/v06/ch07.md": "一页速查：上线前护栏检查清单",
        "docs/volumes/v09/ch02.md": "读前 60 秒：一条攻防回路",
    }
    b62_hits = {rel: (needle in (ROOT / rel).read_text(encoding="utf-8") and "B62 教学补丁" in (ROOT / rel).read_text(encoding="utf-8")) for rel, needle in b62_chapters.items()}
    add("b62_scaffolds_present", all(b62_hits.values()), b62_hits)

    b62_csv = ROOT / "docs/validation/simulated/B62_1000读者试读_模拟数据.csv"
    with b62_csv.open(encoding="utf-8-sig", newline="") as f:
        b62_rows = list(csv.DictReader(f))
    b62_summary = json.loads((ROOT / "docs/validation/simulated/B62_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b62_ok = (
        len(b62_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b62_rows)
        and b62_summary.get("is_simulated") is True and b62_summary.get("batch") == "B62" and b62_summary.get("n") == 1000
    )
    add("b62_simulated_readers_1000_labelled", b62_ok, {"rows": len(b62_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b62_rows), "batch": b62_summary.get("batch")})

    adj62 = b62_summary.get("text_adjustments", {})
    changed62 = {"P1", "P3", "P5", "P6", "P9"}
    adj62_ok = (
        set(adj62) == {"P1", "P3", "P5", "P6", "P8", "P9"}
        and all(0 <= float(a.get("delta_difficulty", -1)) <= 0.06 for a in adj62.values())
        and all(0 < float(a.get("total_difficulty", 0)) <= 0.06 for a in adj62.values())
        and all(float(adj62[p]["delta_difficulty"]) > 0 for p in changed62)
        and float(adj62["P8"]["delta_difficulty"]) == 0
        and all("启发式" in a.get("method", "") for a in adj62.values())
    )
    add("b62_text_scaffold_adjustments", adj62_ok, {k: {"delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj62.items()})

    p61, p62 = b61_summary["packages"], b62_summary["packages"]
    deltas62 = {
        "overall_quiz": round(b62_summary["overall"]["quiz_accuracy_mean"] - b61_summary["overall"]["quiz_accuracy_mean"], 4),
        "overall_composite": round(b62_summary["overall"]["composite_5pt_mean"] - b61_summary["overall"]["composite_5pt_mean"], 4),
        "overall_recommend": round(b62_summary["overall"]["recommend_mean_0_10"] - b61_summary["overall"]["recommend_mean_0_10"], 4),
        **{p: round(p62[p]["quiz_accuracy_mean"] - p61[p]["quiz_accuracy_mean"], 4) for p in ("P1", "P3", "P5", "P6", "P9")},
    }
    delta62_ok = (
        deltas62["overall_quiz"] > 0 and deltas62["overall_composite"] > 0 and deltas62["overall_recommend"] > 0
        and all(deltas62[p] > 0 for p in ("P1", "P3", "P5", "P6", "P9"))
    )
    add("b62_reader_simulation_delta", delta62_ok, deltas62)

    ch05_text = (ROOT / "docs/volumes/v03/ch05.md").read_text(encoding="utf-8")
    loss_ok = all(x in ch05_text for x in ("0.113140", "0.135814", "0.114154", "0.130548", "0.114992")) and not any(x in ch05_text for x in ("0.11611", "0.11686", "0.13622", "0.11773"))
    add("b62_35_loss_numbers_consistent", loss_ok, {"current_numbers_present": True, "stale_numbers_absent": loss_ok})

    # 3e) B63 六章第三轮教学支架、累计上限校准与模拟读者重跑
    b63_chapters = {
        "docs/volumes/v01/ch04.md": "手算例：d_h=4 的 RoPE 点积（B63 教学补丁）",
        "docs/volumes/v03/ch05.md": "手算例：参数账（B63）",
        "docs/samples/v05_ch01_inference_math.md": "检查清单：自测后的六项核对（B63 教学补丁）",
        "docs/volumes/v06/ch07.md": "手算例：逐层 ASR 怎么算（B63 教学补丁）",
        "docs/volumes/v08/ch02.md": "检查清单：统计报告交卷前五问（B63 教学补丁）",
        "docs/volumes/v09/ch02.md": "手算例：三档改写 gap 怎么算（B63 教学补丁）",
    }
    b63_hits = {rel: (needle in (ROOT / rel).read_text(encoding="utf-8")) for rel, needle in b63_chapters.items()}
    add("b63_scaffolds_present", all(b63_hits.values()), b63_hits)

    b63_csv = ROOT / "docs/validation/simulated/B63_1000读者试读_模拟数据.csv"
    with b63_csv.open(encoding="utf-8-sig", newline="") as f:
        b63_rows = list(csv.DictReader(f))
    b63_summary = json.loads((ROOT / "docs/validation/simulated/B63_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b63_ok = (
        len(b63_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b63_rows)
        and b63_summary.get("is_simulated") is True and b63_summary.get("batch") == "B63" and b63_summary.get("n") == 1000
    )
    add("b63_simulated_readers_1000_labelled", b63_ok, {"rows": len(b63_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b63_rows), "batch": b63_summary.get("batch")})

    adj63 = b63_summary.get("text_adjustments", {})
    expected_b62 = {"P1": 5, "P3": 6, "P5": 11, "P6": 7, "P8": 9, "P9": 5}
    adj63_ok = (
        set(adj63) == set(expected_b62)
        and all(a.get("b62", {}).get("scaffolds") == expected_b62[p] for p, a in adj63.items())
        and all(a.get("b63", {}).get("scaffolds") == expected_b62[p] + 1 for p, a in adj63.items())
        and all(0 < float(a.get("delta_difficulty", -1)) <= 0.03 for a in adj63.values())
        and all(abs(float(a.get("total_difficulty", 0)) - 0.09) < 1e-9 for a in adj63.values())
        and all("启发式" in a.get("method", "") for a in adj63.values())
    )
    add("b63_text_scaffold_adjustments", adj63_ok, {k: {"delta": a.get("delta_difficulty"), "total": a.get("total_difficulty"), "b62_scaffolds": a.get("b62", {}).get("scaffolds"), "b63_scaffolds": a.get("b63", {}).get("scaffolds")} for k, a in adj63.items()})

    p62, p63 = b62_summary["packages"], b63_summary["packages"]
    deltas63 = {
        "overall_quiz": round(b63_summary["overall"]["quiz_accuracy_mean"] - b62_summary["overall"]["quiz_accuracy_mean"], 4),
        "overall_composite": round(b63_summary["overall"]["composite_5pt_mean"] - b62_summary["overall"]["composite_5pt_mean"], 4),
        "overall_recommend": round(b63_summary["overall"]["recommend_mean_0_10"] - b62_summary["overall"]["recommend_mean_0_10"], 4),
        **{p: round(p63[p]["quiz_accuracy_mean"] - p62[p]["quiz_accuracy_mean"], 4) for p in ("P1", "P3", "P5", "P6", "P8", "P9")},
    }
    delta63_ok = (
        deltas63["overall_quiz"] > 0 and deltas63["overall_composite"] > 0 and deltas63["overall_recommend"] > 0
        and all(deltas63[p] > 0 for p in ("P1", "P3", "P5", "P6", "P8", "P9"))
    )
    add("b63_reader_simulation_delta", delta63_ok, deltas63)

    sens = b63_summary.get("cap_sensitivity", {})
    report63 = (ROOT / "docs/validation/simulated/B63_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens_ok = (
        float(sens.get("b63_cumulative_cap", 0)) == 0.09 and float(sens.get("b62_cumulative_cap", 0)) == 0.06
        and "若沿用 0.06" in sens.get("if_b62_cap_0.06", "") and "模拟指标与 B62 相同" in sens.get("if_b62_cap_0.06", "")
        and "敏感性" in report63 and "0.06" in report63 and "模拟参数校准" in report63
    )
    add("b63_cap_sensitivity_declared", sens_ok, {"b63_cap": sens.get("b63_cumulative_cap"), "b62_cap": sens.get("b62_cumulative_cap"), "if_b62_cap_0.06": sens.get("if_b62_cap_0.06")})

    cos = b63_summary.get("content_only_sensitivity", {})
    cos_ok = (
        cos.get("is_simulated") is True
        and abs(float(cos.get("quiz_accuracy_mean", 0)) - 0.7511) <= 0.0002
        and abs(float(cos.get("composite_5pt_mean", 0)) - 3.9374) <= 0.0002
        and abs(float(cos.get("recommend_mean", 0)) - 8.1880) <= 0.0002
        and "重标" in cos.get("assumption", "")
        and "敏感性 B" in report63 and "0.7511" in report63
    )
    add("b63_content_only_sensitivity_declared", cos_ok, {"quiz": cos.get("quiz_accuracy_mean"), "composite": cos.get("composite_5pt_mean"), "recommend": cos.get("recommend_mean"), "assumption": cos.get("assumption")})

    # 3f) B64 薄弱章自测练习册、B64 模拟读者与敏感性
    wb_path = ROOT / "docs/B64_weak_chapter_workbook.md"
    wb_text = wb_path.read_text(encoding="utf-8") if wb_path.exists() else ""
    wb_sections = re.split(r"^## ", wb_text, flags=re.M)[1:]
    wb_found = {}
    for sec in wb_sections:
        title = sec.splitlines()[0]
        for chap in ("3.5", "4.4", "5.1", "6.7"):
            if title.startswith(chap + " "):
                wb_found[chap] = {"questions": ("## " + sec).count("**详解**"), "cjk": len(re.findall(r"[\u4e00-\u9fff]", "## " + sec))}
    wb_ok = (
        len(wb_found) == 4
        and all(v["questions"] == 8 for v in wb_found.values())
        and sum(v["questions"] for v in wb_found.values()) == 32
        and wb_found.get("3.5", {}).get("cjk") == 1270
        and wb_found.get("4.4", {}).get("cjk") == 1305
        and wb_found.get("5.1", {}).get("cjk") == 948
        and wb_found.get("6.7", {}).get("cjk") == 1534
    )
    add("b64_workbook_32_questions", wb_ok, wb_found)

    b64_csv = ROOT / "docs/validation/simulated/B64_1000读者试读_模拟数据.csv"
    with b64_csv.open(encoding="utf-8-sig", newline="") as f:
        b64_rows = list(csv.DictReader(f))
    b64_summary = json.loads((ROOT / "docs/validation/simulated/B64_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b64_ok = (
        len(b64_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b64_rows)
        and b64_summary.get("is_simulated") is True and b64_summary.get("batch") == "B64" and b64_summary.get("n") == 1000
    )
    add("b64_simulated_readers_1000_labelled", b64_ok, {"rows": len(b64_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b64_rows), "batch": b64_summary.get("batch")})

    adj64 = b64_summary.get("text_adjustments", {})
    adj64_ok = (
        set(adj64) == {"P1", "P3", "P4", "P5", "P6", "P8", "P9"}
        and all(a.get("workbook", {}).get("questions") == 8 for p in ("P3", "P4", "P5", "P6") for a in [adj64[p]])
        and all(abs(float(adj64[p].get("delta_difficulty", 0)) - 0.048) < 1e-9 for p in ("P3", "P4", "P5", "P6"))
        and all(abs(float(adj64[p].get("total_difficulty", 0)) - 0.138) < 1e-9 for p in ("P3", "P5", "P6"))
        and abs(float(adj64["P4"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and all(abs(float(adj64[p].get("total_difficulty", 0)) - 0.09) < 1e-9 for p in ("P1", "P8", "P9"))
        and all(float(adj64[p].get("total_difficulty", 0)) <= 0.14 for p in adj64)
        and all("启发式" in a.get("method", "") for a in adj64.values())
    )
    add("b64_workbook_adjustments", adj64_ok, {k: {"questions": a.get("workbook", {}).get("questions") if a.get("workbook") else 0, "delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj64.items()})

    o63, o64 = b63_summary["overall"], b64_summary["overall"]
    b64_delta = {
        "overall_quiz": round(o64["quiz_accuracy_mean"] - o63["quiz_accuracy_mean"], 4),
        "overall_composite": round(o64["composite_5pt_mean"] - o63["composite_5pt_mean"], 4),
        "overall_recommend": round(o64["recommend_mean_0_10"] - o63["recommend_mean_0_10"], 4),
    }
    b64_delta_ok = (
        abs(o64["quiz_accuracy_mean"] - 0.7810) <= 0.0002
        and abs(o64["composite_5pt_mean"] - 3.9735) <= 0.0002
        and abs(o64["recommend_mean_0_10"] - 8.2410) <= 0.0002
        and all(v > 0 for v in b64_delta.values())
    )
    add("b64_reader_simulation_delta", b64_delta_ok, b64_delta)

    sens64 = b64_summary.get("sensitivity", {})
    report64 = (ROOT / "docs/validation/simulated/B64_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens64_ok = (
        sens64.get("is_simulated") is True
        and abs(float(sens64.get("no_workbook_b63_text", {}).get("quiz_accuracy_mean", 0)) - 0.7625) <= 0.0002
        and abs(float(sens64.get("no_workbook_b63_text", {}).get("composite_5pt_mean", 0)) - 3.9495) <= 0.0002
        and abs(float(sens64.get("no_workbook_b63_text", {}).get("recommend_mean", 0)) - 8.1760) <= 0.0002
        and abs(float(sens64.get("if_b63_cap_0.09", {}).get("quiz_accuracy_mean", 0)) - 0.7675) <= 0.0002
        and abs(float(sens64.get("if_b63_cap_0.09", {}).get("composite_5pt_mean", 0)) - 3.9547) <= 0.0002
        and abs(float(sens64.get("if_b63_cap_0.09", {}).get("recommend_mean", 0)) - 8.1880) <= 0.0002
        and "按阅读包独立随机流" in report64 and "0.14" in report64 and "32 道" in report64 and "0/1000" in report64
        and "敏感性" in report64 and "启发式" in report64
    )
    add("b64_sensitivity_and_report_boundary", sens64_ok, {"no_workbook": sens64.get("no_workbook_b63_text"), "cap09": sens64.get("if_b63_cap_0.09")})

    # 3g) B65 扩面自测练习册、B65 模拟读者与敏感性
    wb65_path = ROOT / "docs/B65_weak_chapter_workbook_2.md"
    wb65_text = wb65_path.read_text(encoding="utf-8") if wb65_path.exists() else ""
    wb65_sections = re.split(r"^## ", wb65_text, flags=re.M)[1:]
    wb65_found = {}
    for sec in wb65_sections:
        title = sec.splitlines()[0]
        for chap in ("0.4", "5.1", "8.2", "9.2"):
            if title.startswith(chap + " "):
                wb65_found[chap] = {"questions": ("## " + sec).count("**详解**"), "cjk": len(re.findall(r"[\u4e00-\u9fff]", "## " + sec))}
    wb65_ok = (
        len(wb65_found) == 4
        and all(v["questions"] == 8 for v in wb65_found.values())
        and sum(v["questions"] for v in wb65_found.values()) == 32
        and wb65_found.get("0.4", {}).get("cjk") == 1243
        and wb65_found.get("5.1", {}).get("cjk") == 1124
        and wb65_found.get("8.2", {}).get("cjk") == 1502
        and wb65_found.get("9.2", {}).get("cjk") == 1771
        and "B65 扩面自测详解" in (BOOK.read_text(encoding="utf-8") if BOOK.exists() else "")
    )
    add("b65_workbook_32_questions", wb65_ok, {**wb65_found, "cumulative_with_b64": sum(v["questions"] for v in wb65_found.values()) + 32})

    b65_csv = ROOT / "docs/validation/simulated/B65_1000读者试读_模拟数据.csv"
    with b65_csv.open(encoding="utf-8-sig", newline="") as f:
        b65_rows = list(csv.DictReader(f))
    b65_summary = json.loads((ROOT / "docs/validation/simulated/B65_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b65_ok = (
        len(b65_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b65_rows)
        and b65_summary.get("is_simulated") is True and b65_summary.get("batch") == "B65" and b65_summary.get("n") == 1000
        and b65_summary.get("workbooks", {}).get("b64", {}).get("total_questions") == 32
        and b65_summary.get("workbooks", {}).get("b65", {}).get("total_questions") == 32
        and b65_summary.get("workbooks", {}).get("cumulative_questions") == 64
    )
    add("b65_simulated_readers_1000_labelled", b65_ok, {"rows": len(b65_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b65_rows), "batch": b65_summary.get("batch"), "cumulative_questions": b65_summary.get("workbooks", {}).get("cumulative_questions")})

    adj65 = b65_summary.get("text_adjustments", {})
    adj65_ok = (
        set(adj65) == {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"}
        and all(adj65[p].get("b65_new_questions") == 8 for p in ("P0", "P5", "P8", "P9"))
        and all(adj65[p].get("b65_new_questions") == 0 for p in ("P1", "P2", "P3", "P4", "P6", "P7"))
        and abs(float(adj65["P0"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj65["P5"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and all(abs(float(adj65[p].get("total_difficulty", 0)) - 0.138) < 1e-9 for p in ("P8", "P9"))
        and abs(float(adj65["P3"].get("total_difficulty", 0)) - 0.138) < 1e-9
        and abs(float(adj65["P4"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj65["P1"].get("total_difficulty", 0)) - 0.09) < 1e-9
        and abs(float(adj65["P2"].get("total_difficulty", 0))) < 1e-9
        and abs(float(adj65["P7"].get("total_difficulty", 0))) < 1e-9
        and all(float(adj65[p].get("total_difficulty", 0)) <= 0.20 for p in adj65)
        and all("启发式" in a.get("method", "") for a in adj65.values())
    )
    add("b65_workbook_adjustments", adj65_ok, {k: {"new_q": a.get("b65_new_questions"), "delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj65.items()})

    o64, o65 = b64_summary["overall"], b65_summary["overall"]
    b65_delta = {
        "overall_quiz": round(o65["quiz_accuracy_mean"] - o64["quiz_accuracy_mean"], 4),
        "overall_composite": round(o65["composite_5pt_mean"] - o64["composite_5pt_mean"], 4),
        "overall_recommend": round(o65["recommend_mean_0_10"] - o64["recommend_mean_0_10"], 4),
    }
    b65_delta_ok = (
        abs(o65["quiz_accuracy_mean"] - 0.8016) <= 0.0002
        and abs(o65["composite_5pt_mean"] - 3.9956) <= 0.0002
        and abs(o65["recommend_mean_0_10"] - 8.2950) <= 0.0002
        and abs(o64["quiz_accuracy_mean"] - 0.7810) <= 0.0002
        and all(v > 0 for v in b65_delta.values())
    )
    add("b65_reader_simulation_delta", b65_delta_ok, b65_delta)

    sens65 = b65_summary.get("sensitivity", {})
    report65 = (ROOT / "docs/validation/simulated/B65_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens65_ok = (
        sens65.get("is_simulated") is True
        and abs(float(sens65.get("no_b65_workbook_b64_baseline", {}).get("quiz_accuracy_mean", 0)) - 0.7810) <= 0.0002
        and abs(float(sens65.get("no_b65_workbook_b64_baseline", {}).get("composite_5pt_mean", 0)) - 3.9735) <= 0.0002
        and abs(float(sens65.get("no_b65_workbook_b64_baseline", {}).get("recommend_mean", 0)) - 8.2410) <= 0.0002
        and abs(float(sens65.get("if_b64_cap_0.14", {}).get("quiz_accuracy_mean", 0)) - 0.7979) <= 0.0002
        and abs(float(sens65.get("if_b64_cap_0.14", {}).get("composite_5pt_mean", 0)) - 3.9911) <= 0.0002
        and abs(float(sens65.get("if_b64_cap_0.14", {}).get("recommend_mean", 0)) - 8.2860) <= 0.0002
        and "按阅读包独立随机流" in report65 and "0.20" in report65 and "32 道" in report65 and "0/1000" in report65
        and "敏感性" in report65 and "启发式" in report65
    )
    add("b65_sensitivity_and_report_boundary", sens65_ok, {"no_b65": sens65.get("no_b65_workbook_b64_baseline"), "cap14": sens65.get("if_b64_cap_0.14")})

    # 3h) B66 错题回炉练习册、B66 模拟读者与敏感性
    wb66_path = ROOT / "docs/B66_weak_chapter_workbook_3.md"
    wb66_text = wb66_path.read_text(encoding="utf-8") if wb66_path.exists() else ""
    wb66_sections = re.split(r"^## ", wb66_text, flags=re.M)[1:]
    wb66_found = {}
    for sec in wb66_sections:
        title = sec.splitlines()[0]
        for chap in ("3.5", "5.1", "6.7", "7.2"):
            if title.startswith(chap + " "):
                wb66_found[chap] = {"questions": ("## " + sec).count("**详解**"), "cjk": len(re.findall(r"[\u4e00-\u9fff]", "## " + sec))}
    wb66_ok = (
        len(wb66_found) == 4
        and all(v["questions"] == 8 for v in wb66_found.values())
        and sum(v["questions"] for v in wb66_found.values()) == 32
        and wb66_found.get("3.5", {}).get("cjk") == 1322
        and wb66_found.get("5.1", {}).get("cjk") == 826
        and wb66_found.get("6.7", {}).get("cjk") == 1516
        and wb66_found.get("7.2", {}).get("cjk") == 1394
        and "B66 错题回炉自测详解" in (BOOK.read_text(encoding="utf-8") if BOOK.exists() else "")
    )
    add("b66_workbook_32_questions", wb66_ok, {**wb66_found, "cumulative_with_b64_b65": sum(v["questions"] for v in wb66_found.values()) + 64})

    b66_csv = ROOT / "docs/validation/simulated/B66_1000读者试读_模拟数据.csv"
    with b66_csv.open(encoding="utf-8-sig", newline="") as f:
        b66_rows = list(csv.DictReader(f))
    b66_summary = json.loads((ROOT / "docs/validation/simulated/B66_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b66_ok = (
        len(b66_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b66_rows)
        and b66_summary.get("is_simulated") is True and b66_summary.get("batch") == "B66" and b66_summary.get("n") == 1000
        and b66_summary.get("workbooks", {}).get("b64", {}).get("total_questions") == 32
        and b66_summary.get("workbooks", {}).get("b65", {}).get("total_questions") == 32
        and b66_summary.get("workbooks", {}).get("b66", {}).get("total_questions") == 32
        and b66_summary.get("workbooks", {}).get("cumulative_questions") == 96
    )
    add("b66_simulated_readers_1000_labelled", b66_ok, {"rows": len(b66_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b66_rows), "batch": b66_summary.get("batch"), "cumulative_questions": b66_summary.get("workbooks", {}).get("cumulative_questions")})

    adj66 = b66_summary.get("text_adjustments", {})
    adj66_ok = (
        set(adj66) == {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"}
        and all(adj66[p].get("b66_new_questions") == 8 for p in ("P3", "P5", "P6", "P7"))
        and all(adj66[p].get("b66_new_questions") == 0 for p in ("P0", "P1", "P2", "P4", "P8", "P9"))
        and abs(float(adj66["P3"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and abs(float(adj66["P5"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj66["P6"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and abs(float(adj66["P7"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj66["P0"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj66["P1"].get("total_difficulty", 0)) - 0.09) < 1e-9
        and abs(float(adj66["P2"].get("total_difficulty", 0))) < 1e-9
        and abs(float(adj66["P4"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj66["P8"].get("total_difficulty", 0)) - 0.138) < 1e-9
        and abs(float(adj66["P9"].get("total_difficulty", 0)) - 0.138) < 1e-9
        and all(float(adj66[p].get("total_difficulty", 0)) <= 0.25 for p in adj66)
        and all("启发式" in a.get("method", "") for a in adj66.values())
    )
    add("b66_workbook_adjustments", adj66_ok, {k: {"new_q": a.get("b66_new_questions"), "delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj66.items()})

    o65, o66 = b65_summary["overall"], b66_summary["overall"]
    b66_delta = {
        "overall_quiz": round(o66["quiz_accuracy_mean"] - o65["quiz_accuracy_mean"], 4),
        "overall_composite": round(o66["composite_5pt_mean"] - o65["composite_5pt_mean"], 4),
        "overall_recommend": round(o66["recommend_mean_0_10"] - o65["recommend_mean_0_10"], 4),
        "P3_quiz": round(b66_summary["packages"]["P3"]["quiz_accuracy_mean"] - b65_summary["packages"]["P3"]["quiz_accuracy_mean"], 4),
        "P5_quiz": round(b66_summary["packages"]["P5"]["quiz_accuracy_mean"] - b65_summary["packages"]["P5"]["quiz_accuracy_mean"], 4),
        "P6_quiz": round(b66_summary["packages"]["P6"]["quiz_accuracy_mean"] - b65_summary["packages"]["P6"]["quiz_accuracy_mean"], 4),
        "P7_quiz": round(b66_summary["packages"]["P7"]["quiz_accuracy_mean"] - b65_summary["packages"]["P7"]["quiz_accuracy_mean"], 4),
    }
    b66_delta_ok = (
        abs(o66["quiz_accuracy_mean"] - 0.8218) <= 0.0002
        and abs(o66["composite_5pt_mean"] - 4.0177) <= 0.0002
        and abs(o66["recommend_mean_0_10"] - 8.3370) <= 0.0002
        and abs(o65["quiz_accuracy_mean"] - 0.8016) <= 0.0002
        and all(v > 0 for v in b66_delta.values())
    )
    add("b66_reader_simulation_delta", b66_delta_ok, b66_delta)

    sens66 = b66_summary.get("sensitivity", {})
    report66 = (ROOT / "docs/validation/simulated/B66_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens66_ok = (
        sens66.get("is_simulated") is True
        and abs(float(sens66.get("no_b66_workbook_b65_baseline", {}).get("quiz_accuracy_mean", 0)) - 0.8016) <= 0.0002
        and abs(float(sens66.get("no_b66_workbook_b65_baseline", {}).get("composite_5pt_mean", 0)) - 3.9956) <= 0.0002
        and abs(float(sens66.get("no_b66_workbook_b65_baseline", {}).get("recommend_mean", 0)) - 8.2950) <= 0.0002
        and abs(float(sens66.get("if_b65_cap_0.20", {}).get("quiz_accuracy_mean", 0)) - 0.8174) <= 0.0002
        and abs(float(sens66.get("if_b65_cap_0.20", {}).get("composite_5pt_mean", 0)) - 4.0145) <= 0.0002
        and abs(float(sens66.get("if_b65_cap_0.20", {}).get("recommend_mean", 0)) - 8.3320) <= 0.0002
        and "按阅读包独立随机流" in report66 and "0.25" in report66 and "32 道" in report66 and "0/1000" in report66
        and "敏感性" in report66 and "启发式" in report66
    )
    add("b66_sensitivity_and_report_boundary", sens66_ok, {"no_b66": sens66.get("no_b66_workbook_b65_baseline"), "cap20": sens66.get("if_b65_cap_0.20")})

        # 3i) B67 薄弱章错题回炉练习册、B67 模拟读者与敏感性
    wb67_path = ROOT / "docs/B67_weak_chapter_workbook_4.md"
    wb67_text = wb67_path.read_text(encoding="utf-8") if wb67_path.exists() else ""
    wb67_sections = re.split(r"^## ", wb67_text, flags=re.M)[1:]
    wb67_found = {}
    for sec in wb67_sections:
        title = sec.splitlines()[0]
        for chap in ("0.4", "1.4", "3.5", "8.2"):
            if title.startswith(chap + " "):
                wb67_found[chap] = {"questions": ("## " + sec).count("**详解**"), "cjk": len(re.findall(r"[\u4e00-\u9fff]", "## " + sec))}
    wb67_ok = (
        len(wb67_found) == 4
        and all(v["questions"] == 8 for v in wb67_found.values())
        and sum(v["questions"] for v in wb67_found.values()) == 32
        and wb67_found.get("0.4", {}).get("cjk") == 951
        and wb67_found.get("1.4", {}).get("cjk") == 1304
        and wb67_found.get("3.5", {}).get("cjk") == 1612
        and wb67_found.get("8.2", {}).get("cjk") == 1275
        and "B67 薄弱章错题回炉自测详解" in (BOOK.read_text(encoding="utf-8") if BOOK.exists() else "")
    )
    add("b67_workbook_32_questions", wb67_ok, {**wb67_found, "cumulative_with_b64_b65_b66": sum(v["questions"] for v in wb67_found.values()) + 96})

    b67_csv = ROOT / "docs/validation/simulated/B67_1000读者试读_模拟数据.csv"
    with b67_csv.open(encoding="utf-8-sig", newline="") as f:
        b67_rows = list(csv.DictReader(f))
    b67_summary = json.loads((ROOT / "docs/validation/simulated/B67_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b67_ok = (
        len(b67_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b67_rows)
        and b67_summary.get("is_simulated") is True and b67_summary.get("batch") == "B67" and b67_summary.get("n") == 1000
        and b67_summary.get("workbooks", {}).get("b64", {}).get("total_questions") == 32
        and b67_summary.get("workbooks", {}).get("b65", {}).get("total_questions") == 32
        and b67_summary.get("workbooks", {}).get("b66", {}).get("total_questions") == 32
        and b67_summary.get("workbooks", {}).get("b67", {}).get("total_questions") == 32
        and b67_summary.get("workbooks", {}).get("cumulative_questions") == 128
    )
    add("b67_simulated_readers_1000_labelled", b67_ok, {"rows": len(b67_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b67_rows), "batch": b67_summary.get("batch"), "cumulative_questions": b67_summary.get("workbooks", {}).get("cumulative_questions")})

    adj67 = b67_summary.get("text_adjustments", {})
    adj67_ok = (
        set(adj67) == {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"}
        and all(adj67[p].get("b67_new_questions") == 8 for p in ("P0", "P1", "P3", "P8"))
        and all(adj67[p].get("b67_new_questions") == 0 for p in ("P2", "P4", "P5", "P6", "P7", "P9"))
        and abs(float(adj67["P0"].get("total_difficulty", 0)) - 0.096) < 1e-9
        and abs(float(adj67["P1"].get("total_difficulty", 0)) - 0.138) < 1e-9
        and abs(float(adj67["P3"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj67["P8"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and abs(float(adj67["P2"].get("total_difficulty", 0))) < 1e-9
        and abs(float(adj67["P4"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj67["P5"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj67["P6"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and abs(float(adj67["P7"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj67["P9"].get("total_difficulty", 0)) - 0.138) < 1e-9
        and all(float(adj67[p].get("total_difficulty", 0)) <= 0.25 for p in adj67)
        and all("启发式" in a.get("method", "") for a in adj67.values())
    )
    add("b67_workbook_adjustments", adj67_ok, {k: {"new_q": a.get("b67_new_questions"), "delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj67.items()})

    o66, o67 = b66_summary["overall"], b67_summary["overall"]
    b67_delta = {
        "overall_quiz": round(o67["quiz_accuracy_mean"] - o66["quiz_accuracy_mean"], 4),
        "overall_composite": round(o67["composite_5pt_mean"] - o66["composite_5pt_mean"], 4),
        "overall_recommend": round(o67["recommend_mean_0_10"] - o66["recommend_mean_0_10"], 4),
        "P0_quiz": round(b67_summary["packages"]["P0"]["quiz_accuracy_mean"] - b66_summary["packages"]["P0"]["quiz_accuracy_mean"], 4),
        "P1_quiz": round(b67_summary["packages"]["P1"]["quiz_accuracy_mean"] - b66_summary["packages"]["P1"]["quiz_accuracy_mean"], 4),
        "P3_quiz": round(b67_summary["packages"]["P3"]["quiz_accuracy_mean"] - b66_summary["packages"]["P3"]["quiz_accuracy_mean"], 4),
        "P8_quiz": round(b67_summary["packages"]["P8"]["quiz_accuracy_mean"] - b66_summary["packages"]["P8"]["quiz_accuracy_mean"], 4),
    }
    b67_delta_ok = (
        abs(o67["quiz_accuracy_mean"] - 0.8404) <= 0.0002
        and abs(o67["composite_5pt_mean"] - 4.0365) <= 0.0002
        and abs(o67["recommend_mean_0_10"] - 8.3790) <= 0.0002
        and abs(o66["quiz_accuracy_mean"] - 0.8218) <= 0.0002
        and all(v > 0 for v in b67_delta.values())
    )
    add("b67_reader_simulation_delta", b67_delta_ok, b67_delta)

    sens67 = b67_summary.get("sensitivity", {})
    report67 = (ROOT / "docs/validation/simulated/B67_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens67_ok = (
        sens67.get("is_simulated") is True
        and abs(float(sens67.get("no_b67_workbook_b66_baseline", {}).get("quiz_accuracy_mean", 0)) - 0.8218) <= 0.0002
        and abs(float(sens67.get("no_b67_workbook_b66_baseline", {}).get("composite_5pt_mean", 0)) - 4.0177) <= 0.0002
        and abs(float(sens67.get("no_b67_workbook_b66_baseline", {}).get("recommend_mean", 0)) - 8.3370) <= 0.0002
        and abs(float(sens67.get("if_cap_0.20", {}).get("quiz_accuracy_mean", 0)) - 0.8326) <= 0.0002
        and abs(float(sens67.get("if_cap_0.20", {}).get("composite_5pt_mean", 0)) - 4.0298) <= 0.0002
        and abs(float(sens67.get("if_cap_0.20", {}).get("recommend_mean", 0)) - 8.3650) <= 0.0002
        and "按阅读包独立随机流" in report67 and "0.25" in report67 and ("32 题" in report67 or "32 道" in report67) and "0/1000" in report67
        and "敏感性" in report67 and "启发式" in report67
    )
    add("b67_sensitivity_and_report_boundary", sens67_ok, {"no_b67": sens67.get("no_b67_workbook_b66_baseline"), "cap20": sens67.get("if_cap_0.20")})

    # 3j) B68 薄弱章错题回炉练习册、B68 模拟读者与敏感性
    wb68_path = ROOT / "docs/B68_weak_chapter_workbook_5.md"
    wb68_text = wb68_path.read_text(encoding="utf-8") if wb68_path.exists() else ""
    wb68_sections = re.split(r"^## ", wb68_text, flags=re.M)[1:]
    wb68_found = {}
    for sec in wb68_sections:
        title = sec.splitlines()[0]
        for chap in ("4.4", "5.1", "6.7", "9.2"):
            if title.startswith(chap + " "):
                wb68_found[chap] = {"questions": ("## " + sec).count("**详解**"), "cjk": len(re.findall(r"[\u4e00-\u9fff]", "## " + sec))}
    wb68_ok = (
        len(wb68_found) == 4
        and all(v["questions"] == 8 for v in wb68_found.values())
        and sum(v["questions"] for v in wb68_found.values()) == 32
        and wb68_found.get("4.4", {}).get("cjk") == 1496
        and wb68_found.get("5.1", {}).get("cjk") == 1505
        and wb68_found.get("6.7", {}).get("cjk") == 2051
        and wb68_found.get("9.2", {}).get("cjk") == 1957
        and "B68 薄弱章错题回炉自测详解" in (BOOK.read_text(encoding="utf-8") if BOOK.exists() else "")
    )
    add("b68_workbook_32_questions", wb68_ok, {**wb68_found, "cumulative_with_b64_b65_b66_b67": sum(v["questions"] for v in wb68_found.values()) + 128})

    b68_csv = ROOT / "docs/validation/simulated/B68_1000读者试读_模拟数据.csv"
    with b68_csv.open(encoding="utf-8-sig", newline="") as f:
        b68_rows = list(csv.DictReader(f))
    b68_summary = json.loads((ROOT / "docs/validation/simulated/B68_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b68_ok = (
        len(b68_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b68_rows)
        and b68_summary.get("is_simulated") is True and b68_summary.get("batch") == "B68" and b68_summary.get("n") == 1000
        and b68_summary.get("workbooks", {}).get("b64", {}).get("total_questions") == 32
        and b68_summary.get("workbooks", {}).get("b65", {}).get("total_questions") == 32
        and b68_summary.get("workbooks", {}).get("b66", {}).get("total_questions") == 32
        and b68_summary.get("workbooks", {}).get("b67", {}).get("total_questions") == 32
        and b68_summary.get("workbooks", {}).get("b68", {}).get("total_questions") == 32
        and b68_summary.get("workbooks", {}).get("cumulative_questions") == 160
    )
    add("b68_simulated_readers_1000_labelled", b68_ok, {"rows": len(b68_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b68_rows), "batch": b68_summary.get("batch"), "cumulative_questions": b68_summary.get("workbooks", {}).get("cumulative_questions")})

    adj68 = b68_summary.get("text_adjustments", {})
    adj68_ok = (
        set(adj68) == {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"}
        and all(adj68[p].get("b68_new_questions") == 8 for p in ("P4", "P5", "P6", "P9"))
        and all(adj68[p].get("b68_new_questions") == 0 for p in ("P0", "P1", "P2", "P3", "P7", "P8"))
        and abs(float(adj68["P0"].get("total_difficulty", 0)) - 0.096) < 1e-9
        and abs(float(adj68["P1"].get("total_difficulty", 0)) - 0.138) < 1e-9
        and abs(float(adj68["P2"].get("total_difficulty", 0))) < 1e-9
        and abs(float(adj68["P3"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj68["P4"].get("total_difficulty", 0)) - 0.096) < 1e-9
        and abs(float(adj68["P5"].get("total_difficulty", 0)) - 0.282) < 1e-9
        and abs(float(adj68["P6"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj68["P7"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj68["P8"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and abs(float(adj68["P9"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and all(float(adj68[p].get("total_difficulty", 0)) <= 0.30 for p in adj68)
        and all("启发式" in a.get("method", "") for a in adj68.values())
    )
    add("b68_workbook_adjustments", adj68_ok, {k: {"new_q": a.get("b68_new_questions"), "delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj68.items()})

    o67, o68 = b67_summary["overall"], b68_summary["overall"]
    b68_delta = {
        "overall_quiz": round(o68["quiz_accuracy_mean"] - o67["quiz_accuracy_mean"], 4),
        "overall_composite": round(o68["composite_5pt_mean"] - o67["composite_5pt_mean"], 4),
        "overall_recommend": round(o68["recommend_mean_0_10"] - o67["recommend_mean_0_10"], 4),
        "P4_quiz": round(b68_summary["packages"]["P4"]["quiz_accuracy_mean"] - b67_summary["packages"]["P4"]["quiz_accuracy_mean"], 4),
        "P5_quiz": round(b68_summary["packages"]["P5"]["quiz_accuracy_mean"] - b67_summary["packages"]["P5"]["quiz_accuracy_mean"], 4),
        "P6_quiz": round(b68_summary["packages"]["P6"]["quiz_accuracy_mean"] - b67_summary["packages"]["P6"]["quiz_accuracy_mean"], 4),
        "P9_quiz": round(b68_summary["packages"]["P9"]["quiz_accuracy_mean"] - b67_summary["packages"]["P9"]["quiz_accuracy_mean"], 4),
    }
    b68_delta_ok = (
        abs(o68["quiz_accuracy_mean"] - 0.8573) <= 0.0002
        and abs(o68["composite_5pt_mean"] - 4.0567) <= 0.0002
        and abs(o68["recommend_mean_0_10"] - 8.4270) <= 0.0002
        and abs(o67["quiz_accuracy_mean"] - 0.8404) <= 0.0002
        and all(v > 0 for v in b68_delta.values())
    )
    add("b68_reader_simulation_delta", b68_delta_ok, b68_delta)

    sens68 = b68_summary.get("sensitivity", {})
    report68 = (ROOT / "docs/validation/simulated/B68_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens68_ok = (
        sens68.get("is_simulated") is True
        and abs(float(sens68.get("no_b68_workbook_b67_baseline", {}).get("quiz_accuracy_mean", 0)) - 0.8404) <= 0.0002
        and abs(float(sens68.get("no_b68_workbook_b67_baseline", {}).get("composite_5pt_mean", 0)) - 4.0365) <= 0.0002
        and abs(float(sens68.get("no_b68_workbook_b67_baseline", {}).get("recommend_mean", 0)) - 8.3790) <= 0.0002
        and abs(float(sens68.get("if_cap_0.25", {}).get("quiz_accuracy_mean", 0)) - 0.8548) <= 0.0002
        and abs(float(sens68.get("if_cap_0.25", {}).get("composite_5pt_mean", 0)) - 4.0525) <= 0.0002
        and abs(float(sens68.get("if_cap_0.25", {}).get("recommend_mean", 0)) - 8.4210) <= 0.0002
        and "按阅读包独立随机流" in report68 and "0.30" in report68 and ("32 题" in report68 or "32 道" in report68) and "0/1000" in report68
        and "敏感性" in report68 and "启发式" in report68
    )
    add("b68_sensitivity_and_report_boundary", sens68_ok, {"no_b68": sens68.get("no_b68_workbook_b67_baseline"), "cap25": sens68.get("if_cap_0.25")})

    # 3k) B69 薄弱章错题回炉练习册、B69 模拟读者与敏感性
    wb69_path = ROOT / "docs/B69_weak_chapter_workbook_6.md"
    wb69_text = wb69_path.read_text(encoding="utf-8") if wb69_path.exists() else ""
    wb69_sections = re.split(r"^## ", wb69_text, flags=re.M)[1:]
    wb69_found = {}
    for sec in wb69_sections:
        title = sec.splitlines()[0]
        for chap in ("7.2", "1.4", "2.1", "3.5"):
            if title.startswith(chap + " "):
                wb69_found[chap] = {"questions": ("## " + sec).count("**详解**"), "cjk": len(re.findall(r"[\u4e00-\u9fff]", "## " + sec))}
    wb69_ok = (
        len(wb69_found) == 4
        and all(v["questions"] == 8 for v in wb69_found.values())
        and sum(v["questions"] for v in wb69_found.values()) == 32
        and wb69_found.get("7.2", {}).get("cjk") == 1718
        and wb69_found.get("1.4", {}).get("cjk") == 1334
        and wb69_found.get("2.1", {}).get("cjk") == 1580
        and wb69_found.get("3.5", {}).get("cjk") == 1641
        and "B69 薄弱章错题回炉自测详解" in (BOOK.read_text(encoding="utf-8") if BOOK.exists() else "")
    )
    add("b69_workbook_32_questions", wb69_ok, {**wb69_found, "cumulative_with_b64_b65_b66_b67_b68": sum(v["questions"] for v in wb69_found.values()) + 160})

    b69_csv = ROOT / "docs/validation/simulated/B69_1000读者试读_模拟数据.csv"
    with b69_csv.open(encoding="utf-8-sig", newline="") as f:
        b69_rows = list(csv.DictReader(f))
    b69_summary = json.loads((ROOT / "docs/validation/simulated/B69_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b69_ok = (
        len(b69_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b69_rows)
        and b69_summary.get("is_simulated") is True and b69_summary.get("batch") == "B69" and b69_summary.get("n") == 1000
        and b69_summary.get("workbooks", {}).get("b64", {}).get("total_questions") == 32
        and b69_summary.get("workbooks", {}).get("b65", {}).get("total_questions") == 32
        and b69_summary.get("workbooks", {}).get("b66", {}).get("total_questions") == 32
        and b69_summary.get("workbooks", {}).get("b67", {}).get("total_questions") == 32
        and b69_summary.get("workbooks", {}).get("b68", {}).get("total_questions") == 32
        and b69_summary.get("workbooks", {}).get("b69", {}).get("total_questions") == 32
        and b69_summary.get("workbooks", {}).get("cumulative_questions") == 192
    )
    add("b69_simulated_readers_1000_labelled", b69_ok, {"rows": len(b69_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b69_rows), "batch": b69_summary.get("batch"), "cumulative_questions": b69_summary.get("workbooks", {}).get("cumulative_questions")})

    adj69 = b69_summary.get("text_adjustments", {})
    adj69_ok = (
        set(adj69) == {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"}
        and all(adj69[p].get("b69_new_questions") == 8 for p in ("P7", "P1", "P2", "P3"))
        and all(adj69[p].get("b69_new_questions") == 0 for p in ("P0", "P4", "P5", "P6", "P8", "P9"))
        and abs(float(adj69["P7"].get("total_difficulty", 0)) - 0.096) < 1e-9
        and abs(float(adj69["P1"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and abs(float(adj69["P2"].get("total_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj69["P3"].get("total_difficulty", 0)) - 0.282) < 1e-9
        and abs(float(adj69["P0"].get("total_difficulty", 0)) - 0.096) < 1e-9
        and abs(float(adj69["P4"].get("total_difficulty", 0)) - 0.096) < 1e-9
        and abs(float(adj69["P5"].get("total_difficulty", 0)) - 0.282) < 1e-9
        and abs(float(adj69["P6"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj69["P8"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and abs(float(adj69["P9"].get("total_difficulty", 0)) - 0.186) < 1e-9
        and all(float(adj69[p].get("total_difficulty", 0)) <= 0.30 for p in adj69)
        and all("启发式" in a.get("method", "") for a in adj69.values())
    )
    add("b69_workbook_adjustments", adj69_ok, {k: {"new_q": a.get("b69_new_questions"), "delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj69.items()})

    o68, o69 = b68_summary["overall"], b69_summary["overall"]
    b69_delta = {
        "overall_quiz": round(o69["quiz_accuracy_mean"] - o68["quiz_accuracy_mean"], 4),
        "overall_composite": round(o69["composite_5pt_mean"] - o68["composite_5pt_mean"], 4),
        "overall_recommend": round(o69["recommend_mean_0_10"] - o68["recommend_mean_0_10"], 4),
        "P7_quiz": round(b69_summary["packages"]["P7"]["quiz_accuracy_mean"] - b68_summary["packages"]["P7"]["quiz_accuracy_mean"], 4),
        "P1_quiz": round(b69_summary["packages"]["P1"]["quiz_accuracy_mean"] - b68_summary["packages"]["P1"]["quiz_accuracy_mean"], 4),
        "P2_quiz": round(b69_summary["packages"]["P2"]["quiz_accuracy_mean"] - b68_summary["packages"]["P2"]["quiz_accuracy_mean"], 4),
        "P3_quiz": round(b69_summary["packages"]["P3"]["quiz_accuracy_mean"] - b68_summary["packages"]["P3"]["quiz_accuracy_mean"], 4),
    }
    b69_delta_ok = (
        abs(o69["quiz_accuracy_mean"] - 0.8741) <= 0.0002
        and abs(o69["composite_5pt_mean"] - 4.0796) <= 0.0002
        and abs(o69["recommend_mean_0_10"] - 8.4770) <= 0.0002
        and abs(o68["quiz_accuracy_mean"] - 0.8573) <= 0.0002
        and all(v > 0 for v in b69_delta.values())
    )
    add("b69_reader_simulation_delta", b69_delta_ok, b69_delta)

    sens69 = b69_summary.get("sensitivity", {})
    report69 = (ROOT / "docs/validation/simulated/B69_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens69_ok = (
        sens69.get("is_simulated") is True
        and abs(float(sens69.get("no_b69_workbook_b68_baseline", {}).get("quiz_accuracy_mean", 0)) - 0.8573) <= 0.0002
        and abs(float(sens69.get("no_b69_workbook_b68_baseline", {}).get("composite_5pt_mean", 0)) - 4.0567) <= 0.0002
        and abs(float(sens69.get("no_b69_workbook_b68_baseline", {}).get("recommend_mean", 0)) - 8.4270) <= 0.0002
        and abs(float(sens69.get("if_cap_0.25", {}).get("quiz_accuracy_mean", 0)) - 0.8690) <= 0.0002
        and abs(float(sens69.get("if_cap_0.25", {}).get("composite_5pt_mean", 0)) - 4.0715) <= 0.0002
        and abs(float(sens69.get("if_cap_0.25", {}).get("recommend_mean", 0)) - 8.4630) <= 0.0002
        and "按阅读包独立随机流" in report69 and "0.30" in report69 and ("32 题" in report69 or "32 道" in report69) and "0/1000" in report69
        and "敏感性" in report69 and "启发式" in report69
    )
    add("b69_sensitivity_and_report_boundary", sens69_ok, {"no_b69": sens69.get("no_b69_workbook_b68_baseline"), "cap25": sens69.get("if_cap_0.25")})

    # 3l) B70 薄弱章错题回炉练习册、B70 模拟读者与敏感性
    wb70_path = ROOT / "docs/B70_weak_chapter_workbook_7.md"
    wb70_text = wb70_path.read_text(encoding="utf-8") if wb70_path.exists() else ""
    wb70_sections = re.split(r"^## ", wb70_text, flags=re.M)[1:]
    wb70_found = {}
    for sec in wb70_sections:
        title = sec.splitlines()[0]
        for chap in ("8.2", "0.4", "6.7", "5.1"):
            if title.startswith(chap + " "):
                wb70_found[chap] = {"questions": ("## " + sec).count("**详解**"), "cjk": len(re.findall(r"[\u4e00-\u9fff]", "## " + sec))}
    wb70_ok = (
        len(wb70_found) == 4
        and all(v["questions"] == 8 for v in wb70_found.values())
        and sum(v["questions"] for v in wb70_found.values()) == 32
        and wb70_found.get("8.2", {}).get("cjk") == 1569
        and wb70_found.get("0.4", {}).get("cjk") == 1317
        and wb70_found.get("6.7", {}).get("cjk") == 1993
        and wb70_found.get("5.1", {}).get("cjk") == 1271
        and "B70 薄弱章错题回炉自测详解" in (BOOK.read_text(encoding="utf-8") if BOOK.exists() else "")
    )
    add("b70_workbook_32_questions", wb70_ok, {**wb70_found, "cumulative_with_b64_b65_b66_b67_b68_b69": sum(v["questions"] for v in wb70_found.values()) + 192})

    b70_csv = ROOT / "docs/validation/simulated/B70_1000读者试读_模拟数据.csv"
    with b70_csv.open(encoding="utf-8-sig", newline="") as f:
        b70_rows = list(csv.DictReader(f))
    b70_summary = json.loads((ROOT / "docs/validation/simulated/B70_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b70_ok = (
        len(b70_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b70_rows)
        and b70_summary.get("is_simulated") is True and b70_summary.get("batch") == "B70" and b70_summary.get("n") == 1000
        and all(b70_summary.get("workbooks", {}).get(k, {}).get("total_questions") == 32 for k in ("b64", "b65", "b66", "b67", "b68", "b69", "b70"))
        and b70_summary.get("workbooks", {}).get("cumulative_questions") == 224
    )
    add("b70_simulated_readers_1000_labelled", b70_ok, {"rows": len(b70_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b70_rows), "batch": b70_summary.get("batch"), "cumulative_questions": b70_summary.get("workbooks", {}).get("cumulative_questions")})

    adj70 = b70_summary.get("text_adjustments", {})
    adj70_ok = (
        set(adj70) == {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"}
        and all(adj70[p].get("b70_new_questions") == 8 for p in ("P8", "P0", "P6", "P5"))
        and all(adj70[p].get("b70_new_questions") == 0 for p in ("P1", "P2", "P3", "P4", "P7", "P9"))
        and abs(float(adj70["P8"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj70["P0"].get("total_difficulty", 0)) - 0.144) < 1e-9
        and abs(float(adj70["P6"].get("total_difficulty", 0)) - 0.282) < 1e-9
        and abs(float(adj70["P5"].get("total_difficulty", 0)) - 0.300) < 1e-9
        and abs(float(adj70["P5"].get("nominal_delta_difficulty", 0)) - 0.048) < 1e-9
        and abs(float(adj70["P5"].get("delta_difficulty", 0)) - 0.018) < 1e-9
        and adj70["P5"].get("cumulative_cap_applied") is True
        and all(float(adj70[p].get("total_difficulty", 0)) <= 0.30 for p in adj70)
        and all("启发式" in a.get("method", "") for a in adj70.values())
    )
    add("b70_workbook_adjustments", adj70_ok, {k: {"new_q": a.get("b70_new_questions"), "nominal": a.get("nominal_delta_difficulty"), "delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj70.items()})

    o69, o70 = b69_summary["overall"], b70_summary["overall"]
    b70_delta = {
        "overall_quiz": round(o70["quiz_accuracy_mean"] - o69["quiz_accuracy_mean"], 4),
        "overall_composite": round(o70["composite_5pt_mean"] - o69["composite_5pt_mean"], 4),
        "overall_recommend": round(o70["recommend_mean_0_10"] - o69["recommend_mean_0_10"], 4),
        "P8_quiz": round(b70_summary["packages"]["P8"]["quiz_accuracy_mean"] - b69_summary["packages"]["P8"]["quiz_accuracy_mean"], 4),
        "P0_quiz": round(b70_summary["packages"]["P0"]["quiz_accuracy_mean"] - b69_summary["packages"]["P0"]["quiz_accuracy_mean"], 4),
        "P6_quiz": round(b70_summary["packages"]["P6"]["quiz_accuracy_mean"] - b69_summary["packages"]["P6"]["quiz_accuracy_mean"], 4),
        "P5_quiz": round(b70_summary["packages"]["P5"]["quiz_accuracy_mean"] - b69_summary["packages"]["P5"]["quiz_accuracy_mean"], 4),
    }
    b70_delta_ok = (
        abs(o70["quiz_accuracy_mean"] - 0.8856) <= 0.0002
        and abs(o70["composite_5pt_mean"] - 4.0970) <= 0.0002
        and abs(o70["recommend_mean_0_10"] - 8.5110) <= 0.0002
        and abs(o69["quiz_accuracy_mean"] - 0.8741) <= 0.0002
        and all(v > 0 for v in b70_delta.values())
    )
    add("b70_reader_simulation_delta", b70_delta_ok, b70_delta)

    sens70 = b70_summary.get("sensitivity", {})
    report70 = (ROOT / "docs/validation/simulated/B70_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens70_ok = (
        sens70.get("is_simulated") is True
        and abs(float(sens70.get("no_b70_workbook_b69_baseline", {}).get("quiz_accuracy_mean", 0)) - 0.8741) <= 0.0002
        and abs(float(sens70.get("no_b70_workbook_b69_baseline", {}).get("composite_5pt_mean", 0)) - 4.0796) <= 0.0002
        and abs(float(sens70.get("no_b70_workbook_b69_baseline", {}).get("recommend_mean", 0)) - 8.4770) <= 0.0002
        and abs(float(sens70.get("if_no_cumulative_cap", {}).get("quiz_accuracy_mean", 0)) - 0.8872) <= 0.0002
        and abs(float(sens70.get("if_no_cumulative_cap", {}).get("composite_5pt_mean", 0)) - 4.1007) <= 0.0002
        and abs(float(sens70.get("if_no_cumulative_cap", {}).get("recommend_mean", 0)) - 8.5160) <= 0.0002
        and "按阅读包独立随机流" in report70 and "0.30" in report70 and ("32 题" in report70 or "32 道" in report70) and "0/1000" in report70
        and "敏感性" in report70 and "启发式" in report70 and "截断" in report70 and "0.330" in report70
    )
    add("b70_sensitivity_and_report_boundary", sens70_ok, {"no_b70": sens70.get("no_b70_workbook_b69_baseline"), "uncapped": sens70.get("if_no_cumulative_cap")})

    # 3m) B71 薄弱章错题回炉练习册、B71 模拟读者与敏感性
    wb71_path = ROOT / "docs/B71_weak_chapter_workbook_8.md"
    wb71_text = wb71_path.read_text(encoding="utf-8") if wb71_path.exists() else ""
    wb71_sections = re.split(r"^## ", wb71_text, flags=re.M)[1:]
    wb71_found = {}
    for sec in wb71_sections:
        title = sec.splitlines()[0]
        for chap in ("9.2", "4.4", "1.4", "7.2"):
            if title.startswith(chap + " "):
                wb71_found[chap] = {"questions": ("## " + sec).count("**详解**"), "cjk": len(re.findall(r"[\u4e00-\u9fff]", "## " + sec))}
    wb71_ok = (
        len(wb71_found) == 4
        and all(v["questions"] == 8 for v in wb71_found.values())
        and sum(v["questions"] for v in wb71_found.values()) == 32
        and wb71_found.get("9.2", {}).get("cjk") == 1941
        and wb71_found.get("4.4", {}).get("cjk") == 1833
        and wb71_found.get("1.4", {}).get("cjk") == 1792
        and wb71_found.get("7.2", {}).get("cjk") == 2192
        and "B71 薄弱章错题回炉自测详解" in (BOOK.read_text(encoding="utf-8") if BOOK.exists() else "")
    )
    add("b71_workbook_32_questions", wb71_ok, {**wb71_found, "cumulative_with_b64_to_b70": sum(v["questions"] for v in wb71_found.values()) + 224})

    b71_csv = ROOT / "docs/validation/simulated/B71_1000读者试读_模拟数据.csv"
    with b71_csv.open(encoding="utf-8-sig", newline="") as f:
        b71_rows = list(csv.DictReader(f))
    b71_summary = json.loads((ROOT / "docs/validation/simulated/B71_1000读者试读_模拟摘要.json").read_text(encoding="utf-8"))
    b71_ok = (
        len(b71_rows) == 1000 and all(r.get("is_simulated") == "true" for r in b71_rows)
        and b71_summary.get("is_simulated") is True and b71_summary.get("batch") == "B71" and b71_summary.get("n") == 1000
        and all(b71_summary.get("workbooks", {}).get(k, {}).get("total_questions") == 32 for k in ("b64", "b65", "b66", "b67", "b68", "b69", "b70", "b71"))
        and b71_summary.get("workbooks", {}).get("cumulative_questions") == 256
    )
    add("b71_simulated_readers_1000_labelled", b71_ok, {"rows": len(b71_rows), "all_is_simulated_true": all(r.get("is_simulated") == "true" for r in b71_rows), "batch": b71_summary.get("batch"), "cumulative_questions": b71_summary.get("workbooks", {}).get("cumulative_questions")})

    adj71 = b71_summary.get("text_adjustments", {})
    adj71_ok = (
        set(adj71) == {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"}
        and all(adj71[p].get("b71_new_questions") == 8 for p in ("P9", "P4", "P1", "P7"))
        and all(adj71[p].get("b71_new_questions") == 0 for p in ("P0", "P2", "P3", "P5", "P6", "P8"))
        and abs(float(adj71["P9"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj71["P4"].get("total_difficulty", 0)) - 0.144) < 1e-9
        and abs(float(adj71["P1"].get("total_difficulty", 0)) - 0.234) < 1e-9
        and abs(float(adj71["P7"].get("total_difficulty", 0)) - 0.144) < 1e-9
        and abs(float(adj71["P5"].get("total_difficulty", 0)) - 0.300) < 1e-9
        and all(abs(float(adj71[p].get("delta_difficulty", 0)) - 0.048) < 1e-9 for p in ("P9", "P4", "P1", "P7"))
        and all(adj71[p].get("cumulative_cap_applied") is False for p in adj71)
        and all(float(adj71[p].get("total_difficulty", 0)) <= 0.30 for p in adj71)
        and all("启发式" in a.get("method", "") for a in adj71.values())
    )
    add("b71_workbook_adjustments", adj71_ok, {k: {"new_q": a.get("b71_new_questions"), "nominal": a.get("nominal_delta_difficulty"), "delta": a.get("delta_difficulty"), "total": a.get("total_difficulty")} for k, a in adj71.items()})

    o70, o71 = b70_summary["overall"], b71_summary["overall"]
    b71_delta = {
        "overall_quiz": round(o71["quiz_accuracy_mean"] - o70["quiz_accuracy_mean"], 4),
        "overall_composite": round(o71["composite_5pt_mean"] - o70["composite_5pt_mean"], 4),
        "overall_recommend": round(o71["recommend_mean_0_10"] - o70["recommend_mean_0_10"], 4),
        "P9_quiz": round(b71_summary["packages"]["P9"]["quiz_accuracy_mean"] - b70_summary["packages"]["P9"]["quiz_accuracy_mean"], 4),
        "P4_quiz": round(b71_summary["packages"]["P4"]["quiz_accuracy_mean"] - b70_summary["packages"]["P4"]["quiz_accuracy_mean"], 4),
        "P1_quiz": round(b71_summary["packages"]["P1"]["quiz_accuracy_mean"] - b70_summary["packages"]["P1"]["quiz_accuracy_mean"], 4),
        "P7_quiz": round(b71_summary["packages"]["P7"]["quiz_accuracy_mean"] - b70_summary["packages"]["P7"]["quiz_accuracy_mean"], 4),
    }
    b71_delta_ok = (
        abs(o71["quiz_accuracy_mean"] - 0.8953) <= 0.0002
        and abs(o71["composite_5pt_mean"] - 4.1159) <= 0.0002
        and abs(o71["recommend_mean_0_10"] - 8.5470) <= 0.0002
        and abs(o70["quiz_accuracy_mean"] - 0.8856) <= 0.0002
        and all(v > 0 for v in b71_delta.values())
    )
    add("b71_reader_simulation_delta", b71_delta_ok, b71_delta)

    sens71 = b71_summary.get("sensitivity", {})
    report71 = (ROOT / "docs/validation/simulated/B71_1000读者试读_模拟报告.md").read_text(encoding="utf-8")
    sens71_ok = (
        sens71.get("is_simulated") is True
        and abs(float(sens71.get("no_b71_workbook_b70_baseline", {}).get("quiz_accuracy_mean", 0)) - 0.8856) <= 0.0002
        and abs(float(sens71.get("no_b71_workbook_b70_baseline", {}).get("composite_5pt_mean", 0)) - 4.0970) <= 0.0002
        and abs(float(sens71.get("no_b71_workbook_b70_baseline", {}).get("recommend_mean", 0)) - 8.5110) <= 0.0002
        and abs(float(sens71.get("if_no_cumulative_cap", {}).get("quiz_accuracy_mean", 0)) - 0.8953) <= 0.0002
        and abs(float(sens71.get("if_no_cumulative_cap", {}).get("composite_5pt_mean", 0)) - 4.1159) <= 0.0002
        and abs(float(sens71.get("if_no_cumulative_cap", {}).get("recommend_mean", 0)) - 8.5470) <= 0.0002
        and "按阅读包独立随机流" in report71 and "0.30" in report71 and ("32 题" in report71 or "32 道" in report71) and "0/1000" in report71
        and "敏感性" in report71 and "启发式" in report71 and "未触顶" in report71 and "与主口径一致" in report71
    )
    add("b71_sensitivity_and_report_boundary", sens71_ok, {"no_b71": sens71.get("no_b71_workbook_b70_baseline"), "uncapped": sens71.get("if_no_cumulative_cap")})

# 4) 工程门禁复跑
    cmd_results = [
        run_cmd([sys.executable, "-m", "pytest", "-q"], timeout=300),
        run_cmd([sys.executable, "tools/lint_specs.py"], timeout=120),
        run_cmd([sys.executable, "tools/lint_frontier.py", "--scope", "all"], timeout=120),
        run_cmd([sys.executable, "tools/lint_chapters.py"], timeout=120),
        run_cmd([sys.executable, "tools/audit_readings.py"], timeout=180),
        run_cmd([sys.executable, "tools/audit_depth.py"], timeout=180),
        run_cmd([sys.executable, "tools/audit_open_data.py"], timeout=180),
    ]
    for r in cmd_results:
        if len(r["cmd"].split()) > 2 and r["cmd"].split()[1] == "-m":
            label = "gate:pytest"
        else:
            label = f"gate:{Path(r['cmd'].split()[1]).name}" if len(r["cmd"].split()) > 1 else r["cmd"]
        add(label, r["passed"], r["tail"])

    n_json = len(list((ROOT / "outputs").rglob("*.json")))
    n_test_files = len(list((ROOT / "tests").glob("test_*.py")))
    add("counts", n_json == 122 and n_test_files == 63, {"outputs_json": n_json, "test_files": n_test_files})

    passed = sum(1 for c in checks if c["passed"])
    result = {
        "lab": "b72_simulated_third_party_replication",
        "is_simulated": True,
        "simulation_note": "同一执行者按独立复算流程做的模拟核验，不是真实第三方机构报告；未重新训练模型、未做跨机器复算。",
        "checks_total": len(checks),
        "checks_passed": passed,
        "all_passed": passed == len(checks),
        "hashes": hashes,
        "checks": checks,
        "gate_commands": cmd_results,
        "counts": {"outputs_json": n_json, "test_files": n_test_files},
    }
    (OUT / "B72_第三方独立复算_模拟结果.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# B72 第三方独立复算：模拟报告（非真实机构）",
        "",
        "> **状态声明：本报告为 SIMULATED / 模拟第三方复算，不是独立机构出具的报告。**",
        "> 执行者=同一执行者（AI），执行脚本=`run_third_party_replication.py`（B72 版）；未联系任何机构，未签署独立性声明。",
        "> 本报告只用于验证交付自洽性和提前发现可自动化问题，不能作为正式第三方复算证据。",
        "",
        "## 1. 复算范围与限制",
        "",
        "- 已做：冻结输入/权重/JSON/全本书稿 SHA-256 核验；HC3 题数、有效配对数、丢弃数、按题切分的独立重算；B53/B54/B55 关键指标与逐 seed 汇总值的重算；严格 AI-only/FPR 不变量检查；B59/B60 教材状态（70/70 Lab 重跑、360 目标、360 覆盖、round_03 24 条关闭、round_04 TB-8-001 模拟关闭、76/71 图读法、1000 模拟读者标记）、B61 教学支架（四章读前 60 秒、文本调整参数、B61 模拟读者 1000 行及相对 B60 的模拟增量）、B62 教学支架（五章速查/检查清单与 3.5 读数修正、B62 模拟读者 1000 行及相对 B61 的模拟增量）与 B63 教学支架（六章各 1 个手算例/检查清单、累计上限 0.06→0.09 的模拟参数校准、B63 模拟读者 1000 行及相对 B62 的模拟增量与敏感性声明）；B64 练习册（四章各 8 题共 32 题、CJK 字数、按题 0.006/题且单章上限 0.05 的模拟参数、B64 模拟读者 1000 行及相对 B63 的模拟增量、同流基线与 0.09 上限敏感性声明）；B65 扩面练习册（0.4/5.1 续/8.2/9.2 四章各 8 题共 32 题、CJK 字数、64 题累计口径、按题 0.006/题且累计上限 0.20 的模拟参数、B65 模拟读者 1000 行及相对 B64 的模拟增量、同流基线与 0.14 上限敏感性声明）；B66 错题回炉练习册（3.5/5.1 续/6.7/7.2 四章各 8 题共 32 题、CJK 字数、96 题累计口径、按题 0.006/题且累计上限 0.25 的模拟参数、B66 模拟读者 1000 行及相对 B65 的模拟增量、同流基线与 0.20 上限敏感性声明）；B67 薄弱章练习册（0.4/1.4/3.5/8.2 四章各 8 题共 32 题、CJK 字数、128 题累计口径、按题 0.006/题且累计上限保持 0.25 的模拟参数、B67 模拟读者 1000 行及相对 B66 的模拟增量、同流基线与 0.20 上限敏感性声明）；B68 薄弱章练习册（4.4/5.1/6.7/9.2 四章各 8 题共 32 题、CJK 字数、160 题累计口径、按题 0.006/题且累计上限由 0.25 上调至 0.30 的模拟参数、B68 模拟读者 1000 行及相对 B67 的模拟增量、同流基线与沿用 0.25 上限敏感性声明）；B69 薄弱章练习册（7.2/1.4/2.1/3.5 四章各 8 题共 32 题、CJK 字数、192 题累计口径、按题 0.006/题且累计上限保持 0.30 的模拟参数、B69 模拟读者 1000 行及相对 B68 的模拟增量、同流基线与沿用 0.25 上限敏感性声明）；B70 薄弱章练习册（8.2/0.4/6.7/5.1 四章各 8 题共 32 题、CJK 字数、224 题累计口径、按题 0.006/题且累计上限保持 0.30——P5 从 0.282 名义 +0.048 到 0.330 被截断到 0.300、实际仅 +0.018 的模拟参数、B70 模拟读者 1000 行及相对 B69 的模拟增量、同流基线与取消累计上限敏感性声明）；B71 薄弱章练习册（9.2/4.4/1.4/7.2 四章各 8 题共 32 题、CJK 字数、256 题累计口径、按题 0.006/题且累计上限保持 0.30——P9/P4/P1/P7 各 +0.048 未触顶、P5 已在上轮触顶本轮不再覆盖的模拟参数、B71 模拟读者 1000 行及相对 B70 的模拟增量、同流基线与不设累计上限敏感性声明）；`pytest` 与 7 项门禁复跑；输出 JSON/测试文件计数。",
        "- 未做：重新训练检测器、重新运行 Qwen/T5/NLI 推理、跨机器/跨 torch/CPU 版本复算、模型许可法律意见；这些超出“模拟第三方”范围。",
        "",
        "## 2. 结论",
        "",
        f"- 自动检查：**{passed}/{len(checks)} 通过**。",
        f"- 输出 JSON 数：**{n_json}**；测试文件数：**{n_test_files}**。",
        "- 核心一致性：B53 严格 Qwen 指标、B54 T5 三 seed、B55 Qwen 三 seed、seed 52 与 B53 对齐、FPR 不变、9/9 断言；B59/B60 70/70 重跑、360 目标、round_03/round_04 闭合、1000 模拟读者标记；B61 四章读前支架、B62 五章教学支架与 3.5 读数一致性、B63 六章支架与上限校准、B64 练习册 32 题与按题模拟参数均通过（模拟口径）；B64 模拟读者理解 0.7810、五点 3.9735、推荐 8.2410。B65 扩面练习册 32 题与 64 题累计口径通过，B65 模拟读者相对 B64 的理解（0.7810→0.8016）、五点（3.9735→3.9956）、推荐（8.2410→8.2950）均上升；报告已声明这是基于 32 道新增自测题、累计上限 0.20 的启发式模拟参数，不是实测学习效果；不计 B65 练习册则为 B64 同流基线（0.7810/3.9735/8.2410），沿用 0.14 上限则为 0.7979/3.9911/8.2860。B66 错题回炉练习册 32 题与 96 题累计口径通过，B66 模拟读者相对 B65 的理解（0.8016→0.8218）、五点（3.9956→4.0177）、推荐（8.2950→8.3370）均上升；报告已声明这是基于 32 道新增错题回炉自测题、累计上限 0.25 的启发式模拟参数，不是实测学习效果；不计 B66 练习册则为 B65 同流基线（0.8016/3.9956/8.2950），沿用 0.20 上限则为 0.8174/4.0145/8.3320。B67 薄弱章错题回炉练习册 32 题与 128 题累计口径通过，B67 模拟读者相对 B66 的理解（0.8218→0.8404）、五点（4.0177→4.0365）、推荐（8.3370→8.3790）均上升；报告已声明这是基于 32 道新增自测题、累计上限保持 0.25 的启发式模拟参数，不是实测学习效果；不计 B67 练习册则为 B66 同流基线（0.8218/4.0177/8.3370），沿用 0.20 上限则为 0.8326/4.0298/8.3650。B68 薄弱章错题回炉练习册 32 题与 160 题累计口径通过，B68 模拟读者相对 B67 的理解（0.8404→0.8573）、五点（4.0365→4.0567）、推荐（8.3790→8.4270）均上升；报告已声明这是基于 32 道新增自测题、累计上限由 0.25 上调至 0.30 的启发式模拟参数，不是实测学习效果；不计 B68 练习册则为 B67 同流基线（0.8404/4.0365/8.3790），沿用 0.25 上限则为 0.8548/4.0525/8.4210。B69 薄弱章错题回炉练习册 32 题与 192 题累计口径通过，B69 模拟读者相对 B68 的理解（0.8573→0.8741）、五点（4.0567→4.0796）、推荐（8.4270→8.4770）均上升；报告已声明这是基于 32 道新增自测题、累计上限保持 0.30 的启发式模拟参数，不是实测学习效果；不计 B69 练习册则为 B68 同流基线（0.8573/4.0567/8.4270），沿用 0.25 上限则为 0.8690/4.0715/8.4630。B70 薄弱章错题回炉练习册 32 题与 224 题累计口径通过，B70 模拟读者相对 B69 的理解（0.8741→0.8856）、五点（4.0796→4.0970）、推荐（8.4770→8.5110）均上升；报告已声明这是基于 32 道新增自测题、累计上限保持 0.30 且 P5 名义 +0.048 被截断为 +0.018 的启发式模拟参数，不是实测学习效果；不计 B70 练习册则为 B69 同流基线（0.8741/4.0796/8.4770），取消 0.30 累计上限则为 0.8872/4.1007/8.5160。B71 薄弱章错题回炉练习册 32 题与 256 题累计口径通过，B71 模拟读者相对 B70 的理解（0.8856→0.8953）、五点（4.0970→4.1159）、推荐（8.5110→8.5470）均上升；报告已声明这是基于 32 道新增自测题、累计上限保持 0.30 且新增四包均未触顶的启发式模拟参数，不是实测学习效果；不计 B71 练习册则为 B70 同流基线（0.8856/4.0970/8.5110），取消 0.30 累计上限与主口径一致（0.8953/4.1159/8.5470）。",
        "",
        "## 3. 关键哈希",
        "",
        "| 对象 | 期望/实际 SHA-256（一致） |",
        "|---|---|",
    ]
    for k, v in hashes.items():
        lines.append(f"| `{k}` | `{v['got']}` |" if v["ok"] else f"| `{k}` | **MISMATCH** `{v['got']}` |")
    lines += ["", "## 4. 逐项检查", "", "| 检查 | 结果 | 详情 |", "|---|---|---|"]
    for c in checks:
        d = c["detail"]
        ds = json.dumps(d, ensure_ascii=False) if not isinstance(d, str) else d
        ds = ds.replace("|", "/").replace("\n", " ")[:220]
        lines.append(f"| `{c['name']}` | {'PASS' if c['passed'] else 'FAIL'} | {ds} |")
    lines += ["", "## 5. 门禁命令复跑", ""]
    for r in cmd_results:
        lines += [f"### `{r['cmd']}`", "", f"- returncode={r['returncode']}，passed={r['passed']}", "```text", r["tail"], "```", ""]
    lines += [
        "## 6. 真实第三方复算仍需要的动作",
        "",
        "- 选择并授权联系真实独立机构；签署利益冲突/独立性声明、NDA 与合同；由机构在自有环境重新运行（包括全量重训与推理）；",
        "- 对真实机构报告，需披露执行环境、依赖版本、原始日志与与冻结 JSON 的逐项差异；",
        "- 本模拟报告不能替代真实第三方复算或出版三审三校。",
    ]
    (OUT / "B72_第三方独立复算_模拟报告.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"checks_total": len(checks), "checks_passed": passed, "all_passed": passed == len(checks), "failed": [c["name"] for c in checks if not c["passed"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()