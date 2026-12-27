"""复现审计 稳定复现与导航：全 68 章 Lab 复跑、锚点台账、附录 I 索引、字数回压与边界声明。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_anchor_verification_levels():
    d = load("outputs/vApp/anchor_verification_levels.json")
    # 前沿锚点探针 II–SmolLM2-135M 压缩交互试点 在 复现审计 基础上继续新增机制探针；SmolLM2-135M 压缩交互试点 后为 82 行/81 唯一锚点已进 Lab。
    assert d["n_anchors"] == 134 and d["n_probed"] == 84
    assert d["levels"] == {
        "cpu_mechanism_probe": 82,
        "analytic_probe_no_hardware": 2,
        "literature_anchor_not_in_lab": 50,
    }
    assert d["n_chapters_with_anchors"] == 66
    assert len(d["anchors"]) == 134
    for r in d["anchors"]:
        assert r["level"] in d["levels"]
        if r["level"] == "literature_anchor_not_in_lab":
            assert r["probe_json"] is None
            assert r["triage_category"] in d["definition"]["triage_categories"]
            assert r["next_step"]
        else:
            assert r["probe_json"] and r["boundary"]
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "84 行已进" in md and "50 条未进" in md
    assert md.count("`cpu_mechanism_probe`") >= 1 and "`analytic_probe_no_hardware`" in md


def test_appendix_i_index_and_reverse_links():
    p = ROOT / "docs/appendices/I_cross_chapter_problems.md"
    text = p.read_text(encoding="utf-8")
    assert "难度与建议用时索引（作者自评，非外部实测）" in text
    idx = text.split("难度与建议用时索引", 1)[1].split("## I.0", 1)[0]
    assert idx.count("| I.") == 22
    assert "作者自评" in idx and "不是难度测量结论" in idx
    chapters = sorted((ROOT / "docs/volumes").glob("v[0-9][0-9]/ch*.md"))
    chapters += sorted((ROOT / "docs/samples").glob("v[0-9][0-9]_*.md"))
    assert len(chapters) == 67
    for f in chapters:
        t = f.read_text(encoding="utf-8")
        assert "\n\n> 跨章综合题：见附录 I" in t, f
        assert "。 > 跨章综合题" not in t, f


def test_word_budget_and_data_boundary():
    t25 = (ROOT / "docs/volumes/v02/ch05.md").read_text(encoding="utf-8")
    assert 8000 <= cjk(t25) <= 8800, cjk(t25)
    for needle in ("4.2502", "4.3035", "4.3961", "42.25", "53.47"):
        assert needle in t25, needle
    t36 = (ROOT / "docs/volumes/v03/ch06.md").read_text(encoding="utf-8")
    assert 8000 <= cjk(t36) <= 8800, cjk(t36)
    readme = (ROOT / "data/open/wikitext2/README.md").read_text(encoding="utf-8")
    assert "未做全量 PII、毒性、偏见、版权逐条扫描或法务级许可审核" in readme
    assert "CC BY-SA 3.0" in readme


def test_appendices_metadata_registers_static_i():
    meta = load("outputs/vApp/appendices.json")
    assert meta["appendix"] == "A-I"
    assert len(meta["static_appendices"]) == 1
    si = meta["static_appendices"][0]
    assert si["path"] == "docs/appendices/I_cross_chapter_problems.md"
    assert si["static"] is True and si["questions"] == 22
    assert all(a["passed"] for a in meta["assertions"])
    assert meta["exercises"] == 619 and meta["chapters"] == 67


def _check_repro(rel: str, expected_n: int):
    d = load(rel)
    assert d["schema"] == "llmbook.repro_audit.v2"
    assert d["runs_per_chapter"] == 2 and len(d["results"]) == expected_n
    assert d["all_ok"] is True
    for r in d["results"]:
        assert r["ok"] is True and r["restored_byte_identical"] is True
        assert len(r["runs"]) == 2
        for run in r["runs"]:
            assert run["returncode"] == 0 and run["assertions_all_passed"] is True
            assert run["mismatch_count"] == 0
    return {r["chapter"] for r in d["results"]}


def test_repro_all_68_chapter_labs_two_runs():
    fast_rel = "outputs/vApp/repro_all_chapters_fast.json"
    slow_rel = "outputs/vApp/repro_all_chapters_slow.json"
    fast = _check_repro(fast_rel, 58)
    slow = _check_repro(slow_rel, 10)
    assert fast.isdisjoint(slow)
    assert len(fast | slow) == 68
    assert all(re.match(r"v\d\d/ch[0-9a-z_]+$", x) for x in fast | slow)
    fast_doc = load(fast_rel)
    policy = fast_doc["comparison_policy"]
    assert policy["ignored_timing_key_tokens"]
    for tok in ("elapsed", "latency", "p50_ms", "forward_ms", "peak_mem_mb"):
        assert tok in policy["ignored_timing_key_tokens"]
    assert "5.1" in policy and "hardware-invariant" in policy["5.1"]
    # 广度证据复核 九目标审计保留且仍全过
    default_audit = load("outputs/vApp/repro_default_audit.json")
    assert default_audit["all_ok"] is True and len(default_audit["results"]) == 9
    assert (ROOT / "outputs/vApp/repro_anchor_probes_1.json").exists()