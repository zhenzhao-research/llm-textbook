"""证据加固 证据加固：四章字数缓冲、3.6 七轮标定稳定性与七章独立进程复跑审计。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_four_chapters_have_wordcount_buffer():
    expected = {
        "docs/volumes/v02/ch07.md": 8100,
        "docs/volumes/v02/ch08.md": 8100,
        "docs/volumes/v03/ch02.md": 8100,
        "docs/volumes/v03/ch03.md": 8100,
        "docs/volumes/v03/ch06.md": 8500,
    }
    for rel, floor in expected.items():
        n = cjk((ROOT / rel).read_text(encoding="utf-8"))
        assert n >= floor, (rel, n)


def test_3_6_stability_study_matches_chapter():
    d = json.loads((ROOT / "outputs/v03/ch06_calibration_stability.json").read_text(encoding="utf-8"))
    s = d["summary"]
    assert len(d["rounds"]) == 7 and s["repeat_per_round"] == 5
    assert s["rounds"] == 7 and s["total_bw_samples"] == 35 and s["total_matmul_samples"] == 35
    assert len(d["rounds"]) == 7
    assert s["first_compute_batch_counts"] == {"8": 5, "16": 2}
    assert round(s["ridge_point"]["median"], 4) == 6.8376
    assert round(s["ridge_point"]["min"], 4) == 5.3279
    assert round(s["ridge_point"]["max"], 4) == 7.9065
    assert round(s["headline_est_time_s"]["min"], 2) == 18.51
    assert round(s["headline_est_time_s"]["max"], 2) == 27.43
    for r in d["rounds"]:
        assert len(r["bw_samples_gbps"]) == 5 and len(r["matmul_samples_tflops"]) == 5
    # 冻结主实验的标定值落在 7 轮分布的慢端
    assert 5.1914 < s["ridge_point"]["min"]
    assert 28.5596 > s["headline_est_time_s"]["max"]

    body = (ROOT / "docs/volumes/v03/ch06.md").read_text(encoding="utf-8")
    for needle in ("7 轮标定稳定性", "outputs/v03/ch06_calibration_stability.json",
                   "python tools/calib_stability_3_6.py", "24.7326", "0.1692", "6.8376",
                   "21.39", "5/7", "B16"):
        assert needle in body, needle


def test_repro_audit_passes_two_independent_runs():
    d = json.loads((ROOT / "outputs/vApp/repro_anchor_probes_1.json").read_text(encoding="utf-8"))
    assert d["all_ok"] is True and d["runs_per_chapter"] == 2
    assert len(d["results"]) == 7
    assert {r["chapter"] for r in d["results"]} == {"2.4", "2.5", "2.7", "2.8", "3.2", "3.3", "3.6"}
    for r in d["results"]:
        assert r["ok"] is True and r["restored_byte_identical"] is True
        assert len(r["runs"]) == 2
        for run in r["runs"]:
            assert run["returncode"] == 0 and run["assertions_all_passed"] is True
            assert run["mismatch_count"] == 0
            assert run["max_abs_diff"] == 0 and run["max_rel_diff"] == 0
