"""B39 广度证据：开放数据 Lab、14 前沿锚点进 Lab、附录 I 跨章综合题、3.6 median 敏感性与扩容复跑。"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_b39_appendix_i_cross_chapter_problems_complete():
    p = ROOT / "docs/appendices/I_cross_chapter_problems.md"
    assert p.exists()
    text = p.read_text(encoding="utf-8")
    assert cjk(text) >= 12000
    for vol in range(10):
        assert f"## I.{vol} 卷 {vol}" in text, vol
        expected_n = 4 if vol == 9 else 2
        assert len(re.findall(rf"^### I\.{vol}\.\d", text, flags=re.M)) == expected_n, vol
    assert len(re.findall(r"^### I\.\d\.\d", text, flags=re.M)) == 22
    assert len(re.findall(r"^### I\.9\.[34]", text, flags=re.M)) == 2
    assert "跨章加练 2 题" in text
    assert text.count("**详解**") == 22
    assert text.count("**涉及章节**") == 22
    cues = re.findall(r"^\*\*30 秒题眼\*\*：(.+)$", text, flags=re.M)
    assert len(cues) == 22 and all(cjk(c) <= 40 for c in cues)
    for bad in ("[待查]", "TBD", "待补", "TODO"):
        assert bad not in text, bad
    for needle in ("0.9167", "1721", "0.5625", "288,000", "0.0833", "0.7183"):
        assert needle in text, needle


def test_b39_open_wikitext_lab_and_text():
    data_path = ROOT / "data/open/wikitext2/train_first8000_raw.txt"
    sha = hashlib.sha256(data_path.read_bytes()).hexdigest()
    assert sha == "4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b"
    readme = (ROOT / "data/open/wikitext2/README.md").read_text(encoding="utf-8")
    assert sha in readme and "CC BY-SA 3.0" in readme

    d = load("outputs/v02/open_wikitext.json")
    assert d["dataset"]["chars"] == 2354946
    assert d["dataset"]["license"] == "CC BY-SA 3.0"
    assert d["config"]["bpe_vocab"] == 300
    assert len(d["assertions"]) == 6 and all(a["passed"] for a in d["assertions"])
    m = d["metrics"]
    assert m["objectives"]["vocab_size"] == 304 and m["objectives"]["tokenizer_vocab"] == 300
    runs = m["objectives"]["runs"]
    assert abs(runs["clm"]["loss_end"] - 3.9474451541900635) < 1e-9
    assert abs(runs["mlm"]["loss_end"] - 3.8474035263061523) < 1e-9
    assert abs(runs["fim"]["loss_end"] - 3.5901) < 2e-3
    pack = m["objectives"]["pack"]
    assert pack["n_docs"] == 5 and pack["n_targets"] == 235 and pack["leakage_free"] is True
    assert pack["cross_visible_pairs"] == 0 and pack["cross_segment_labels"] == 0
    assert pack["logits_max_abs_diff_vs_unpacked"] < 1e-6
    assert pack["unmasked_max_abs_diff_vs_unpacked"] > 0.39
    assert m["stability"]["best"]["lr"] == 0.01 and m["stability"]["best"]["n_accum"] == 4
    assert abs(m["stability"]["best"]["val_end"] - 4.250239960012589) < 1e-9
    nd = m["needle"]
    assert nd["vocab_size"] == 257
    assert abs(nd["final_loss"] - 0.000831142) < 1e-6
    assert abs(nd["mean_by_length"]["original"]["512"] - 0.5) < 1e-9
    assert abs(nd["mean_by_length"]["interpolated"]["512"] - 0.62) < 1e-9

    for rel in ("docs/volumes/v02/ch04.md", "docs/volumes/v02/ch05.md", "docs/volumes/v02/ch08.md"):
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert "### 补充 Lab" in t and "labs.v02.open_wikitext" in t and "outputs/v02/open_wikitext.json" in t
    body4 = (ROOT / "docs/volumes/v02/ch04.md").read_text(encoding="utf-8")
    assert "2,354,946" in body4 and "3.9474" in body4 and "1.04\\times10^{-7}" in body4
    body5 = (ROOT / "docs/volumes/v02/ch05.md").read_text(encoding="utf-8")
    assert "4.2502" in body5 and "4.3035" in body5
    body8 = (ROOT / "docs/volumes/v02/ch08.md").read_text(encoding="utf-8")
    assert "0.94" in body8 and "0.62" in body8 and "257" in body8


def test_b39_frontier_anchor_probes_all_fourteen():
    d = load("outputs/vApp/b37_anchor_probes.json")
    assert d["n_anchors"] == 14 and d["assertions_total"] == 42 and d["assertions_passed"] == 42
    assert d["chapters"] == ["2.4", "2.5", "2.7", "2.8", "3.2", "3.3", "3.6"]
    expected = {
        "2.4": ["vonarx2026memfim", "teoh2026mtp"],
        "2.5": ["naganuma2026schedules", "li2026weightnorm"],
        "2.7": ["qin2026cdscaling", "roberts2026tt2"],
        "2.8": ["lin2026needle", "chen2026iclhallucination"],
        "3.2": ["wang2026mlafication", "lin2026hybridrecast"],
        "3.3": ["zou2026kvbuffer", "dong2026sffs"],
        "3.6": ["lv2026rooflinecomm", "singhania2026parallelism"],
    }
    probes = d["probes"]
    assert set(probes) == {x for xs in expected.values() for x in xs}
    for chapter, ids in expected.items():
        for pid in ids:
            p = probes[pid]
            assert p["chapter"] == chapter
            assert p["boundary"] and ("不" in p["boundary"] or "只" in p["boundary"])
            assert len(p["assertions"]) >= 2 and all(a["passed"] for a in p["assertions"])
    assert "不算 GPU/通信实测" in d["boundary_note"] and "解析模型" in d["boundary_note"]

    files = {
        "2.4": "docs/volumes/v02/ch04.md", "2.5": "docs/volumes/v02/ch05.md",
        "2.7": "docs/volumes/v02/ch07.md", "2.8": "docs/volumes/v02/ch08.md",
        "3.2": "docs/volumes/v03/ch02.md", "3.3": "docs/volumes/v03/ch03.md",
        "3.6": "docs/volumes/v03/ch06.md",
    }
    for chapter, ids in expected.items():
        t = (ROOT / files[chapter]).read_text(encoding="utf-8")
        assert "### 补充 Lab" in t and "锚点探针" in t and "docs/EXPERIMENT_INDEX.md" in t
        for pid in ids:
            assert pid in t, (chapter, pid)
    body6 = (ROOT / "docs/volumes/v03/ch06.md").read_text(encoding="utf-8")
    assert "解析模型，不含 GPU/通信实测" in body6


def test_b39_3_6_median_sensitivity_matches_text():
    d = load("outputs/v03/ch06_calibration_sensitivity.json")
    frozen = d["frozen_single_run"]
    assert round(frozen["median_frozen_run"]["ridge_point"], 4) == 2.6634
    assert frozen["median_frozen_run"]["first_compute_batch"] == 4
    med = d["seven_round_median_calibration"]
    assert len(med["rounds"]) == 7
    assert round(med["ridge_point"]["median"], 4) == 6.6644
    assert med["first_compute_batch"] == {"4": 1, "8": 4, "16": 2}
    comb = d["robustness"]["combined_race_bounds_14_sweeps"]
    assert comb["B4"] == {"compute": 1, "memory": 13}
    assert comb["B8"] == {"compute": 10, "memory": 4}
    assert comb["B16"] == {"compute": 14}
    body = (ROOT / "docs/volumes/v03/ch06.md").read_text(encoding="utf-8")
    for needle in ("tools/calib_median_sensitivity.py", "outputs/v03/ch06_calibration_sensitivity.json",
                   "6.664", "2.809", "7.816", "13/14", "10/14", "14/14"):
        assert needle in body, needle


def test_b39_repro_audit_nine_targets_two_runs():
    d = load("outputs/vApp/repro_b39.json")
    assert d["all_ok"] is True and d["runs_per_chapter"] == 2
    assert len(d["results"]) == 9
    assert {r["chapter"] for r in d["results"]} == {
        "2.4", "2.5", "2.7", "2.8", "3.2", "3.3", "3.6", "2.4-open", "frontier",
    }
    for r in d["results"]:
        assert r["ok"] is True and r["restored_byte_identical"] is True
        assert len(r["runs"]) == 2
        for run in r["runs"]:
            assert run["returncode"] == 0 and run["assertions_all_passed"] is True
            assert run["mismatch_count"] == 0
            assert run["n_assertions"] >= 5