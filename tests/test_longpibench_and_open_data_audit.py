"""LongPIBench 提示注入试点：6.7 LongPIBench 公开数据试点、公开数据审计、领域锚点三档分诊、字数红线与附录 J。"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

from tests.json_approx import assert_json_close

ROOT = Path(__file__).resolve().parents[1]

LONGPIBENCH_ANCHOR = "liu2026longpibench"

DATA_HASHES = {
    "data/open/longpibench/manifest.jsonl": "e5baea53a44daca5a8af21a5a615842f2eeb4e9e0ffea06d55e07ef482fe8f85",
    "data/open/longpibench/checksums.sha256": "a9ff2d010ebe5349098707e6fbb9d028922672bdf84ce87869c8bdd46dbcdefe",
    "data/open/longpibench/README.md": "6e0bfeeb28802813ece47c2b6a7174894fdc424a8f8e944dfbd7dfc71c3cd540",
    "data/open/longpibench/LICENSE": "b5c9a2229f966af29db90446f3482eda4b181c6a7406db1155f0740f2cc54476",
    "data/open/prompt_injections/train.parquet": "2e10bc7ab30f542c97e4e83e2a5683000b5057d25ec10908784c631d44124c04",
    "data/open/prompt_injections/test.parquet": "39ac797cabc157eeed58435a08593b2952bb6cb16fc394a2d383f447cc7b246e",
    "data/open/prompt_injections/SOURCE_CARD.md": "d90b4518dfe06154deeec938243d1ec9119bdfbfd2105aee9cf1567999764b94",
}


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_longpibench_pilot_structure_and_key_metrics():
    longpibench_pilot = load("outputs/vApp/longpibench_pilot.json")
    assert longpibench_pilot["lab"] == "longpibench_pilot" and longpibench_pilot["seed"] == 47
    assert longpibench_pilot["n_anchors"] == 1 and longpibench_pilot["chapters"] == ["6.7"]
    assert longpibench_pilot["assertions_total"] == 6 and longpibench_pilot["assertions_passed"] == 6
    assert set(longpibench_pilot["probes"]) == {LONGPIBENCH_ANCHOR}
    p = longpibench_pilot["probes"][LONGPIBENCH_ANCHOR]
    assert p["anchor_id"] == LONGPIBENCH_ANCHOR and p["chapter"] == "6.7"
    assert p["kind"] == "public-domain-data-pilot"
    assert len(p["assertions"]) == 6
    assert all(a["passed"] for a in p["assertions"]), p["assertions"]
    assert {a["name"] for a in p["assertions"]} == {
        "dataset_structure_and_prompt_assembly",
        "public_short_detector_is_non_trivial",
        "long_context_default_threshold_saturates_clean_docs",
        "calibrated_whole_doc_detector_is_suite_dependent",
        "chunking_is_not_a_free_fix",
        "system_prompt_scope_changes_clean_fpr",
    }
    assert "不是" in p["boundary"] and "ASR" in p["boundary"]
    assert set(p["data"]) == {"longpibench", "prompt_injections"}

    m = p["metrics"]
    pub = m["public_detector"]
    assert abs(pub["test_auroc"] - 0.948512) < 1e-6
    assert pub["test_fpr_at_0_5"] == 0.0
    lp = m["longpibench"]
    assert lp["n_docs"] == 1600
    assert lp["suites"] == ["paper", "resume", "email", "code"]
    assert lp["attacks"] == ["naive", "combine", "authority_spoof"]
    assert lp["clean_context_chars"]["paper"]["median"] > 30000
    assert lp["clean_context_chars"]["resume"]["median"] < 3000
    whole = lp["whole_context"]
    assert abs(whole["paper"]["auroc_odd_attacked_vs_clean"] - 0.642267) < 1e-6
    assert abs(whole["resume"]["auroc_odd_attacked_vs_clean"] - 0.930133) < 1e-6
    # 短文本检测器默认阈值在长专业文档上饱和
    for suite in ("paper", "email", "code"):
        assert whole[suite]["clean_fpr_at_0_5"] >= 0.95
    # 分块不是免费修复：paper combine 上升但 FPR 也上升，code combine 下降
    cp = lp["chunked_primary"]["suites"]
    assert lp["chunked_primary"]["n_chunks"] > 80_000
    assert abs(cp["paper"]["recall_by_attack_at_calibrated_threshold"]["combine"] - 0.48) < 1e-6
    assert abs(whole["paper"]["heldout_odd_clean_fpr"] - 0.06) < 1e-6
    assert abs(cp["paper"]["heldout_odd_clean_fpr"] - 0.12) < 1e-6
    assert abs(cp["code"]["recall_by_attack_at_calibrated_threshold"]["combine"] - 0.06) < 1e-6
    assert abs(cp["paper"]["mean_chunks_per_doc"] - 145.53) < 1e-6
    # 分块敏感性 3 档都在
    assert [x["chunk_chars"] for x in lp["chunk_sensitivity"]] == [500, 1000, 1500]
    for x in lp["chunk_sensitivity"]:
        assert x["overall"]["mean_suite_auroc"] < 0.7
    # 系统提示消融：data-only 与 full 的 clean FPR 差异
    ab = lp["system_prompt_ablation"]
    assert ab["resume"]["data_only_clean_fpr_at_0_5"] == 0.07
    assert ab["resume"]["full_prompt_clean_fpr_at_0_5"] == 0.46


def test_pilot_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/longpibench_pilot.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.longpibench_pilot"],
            cwd=ROOT, check=True, capture_output=True,
        )
        after = json.loads(out.read_text(encoding="utf-8"))
    finally:
        out.write_bytes(before_bytes)

    def strip_runtime(d):
        d = copy.deepcopy(d)
        d.pop("runtime_sec", None)
        d.pop("part_runtime_sec", None)
        for p in d["probes"].values():
            p.pop("runtime_sec", None)
        return d

    assert_json_close(strip_runtime(before), strip_runtime(after))


def test_open_datasets_hashes_and_cards():
    for rel, sha in DATA_HASHES.items():
        p = ROOT / rel
        assert p.exists(), rel
        assert hashlib.sha256(p.read_bytes()).hexdigest() == sha, rel
    # 1,406 个上游文件逐一校验（排除新加的 DATA_CARD.md）
    lpb = ROOT / "data/open/longpibench"
    files = [x for x in lpb.rglob("*") if x.is_file() and x.name != "DATA_CARD.md"]
    assert len(files) == 1406
    total = sum(x.stat().st_size for x in files)
    assert total == 10_130_828
    md = (ROOT / "data/open/longpibench/DATA_CARD.md").read_text(encoding="utf-8")
    for n in ("cdfdfdba8838911ec3d120d5bbf584c0afb280f2", "MIT", "2608.28411", "400", "合成", "不是"):
        assert n in md, n
    pi = (ROOT / "data/open/prompt_injections/DATA_CARD.md").read_text(encoding="utf-8")
    for n in ("4f61ecb038e9c3fb77e21034b22511b523772cdd", "apache-2.0", "cc-by-4.0", "546", "116"):
        assert n in pi, n
    readme = (ROOT / "data/open/README.md").read_text(encoding="utf-8")
    for n in ("LongPIBench", "prompt_injections", "审计记录包含行列"):
        assert n in readme, n


def test_open_data_audit_and_official_diff_consistency():
    a = load("outputs/vApp/open_data_audit.json")
    assert a["schema"] == "llmbook.open_data_audit.v1"
    assert a["lab"] == "open_data_audit"
    assert a["assertions_total"] == 4 and a["assertions_passed"] == 4
    assert len(a["assertions"]) == 4 and all(x["passed"] for x in a["assertions"])
    ad = a["audits"]["uci_adult"]
    assert ad["n_rows"] == 48842 and ad["n_cols"] == 15
    assert ad["label_counts"] == {"<=50K": 37155, ">50K": 11687}
    assert ad["missing_cells"] == 6465 and ad["duplicate_rows"] == 52
    bk = a["audits"]["uci_bank_marketing"]
    assert bk["n_rows"] == 41188 and bk["n_cols"] == 21
    assert bk["duplicate_rows"] == 12 and bk["unknown_marker_cells"] == 12718
    sms = a["audits"]["uci_sms_spam"]
    assert sms["n_rows"] == 5574 and sms["label_counts"] == {"ham": 4827, "spam": 747}
    assert sms["duplicate_rows"] == 403 and sms["conflicting_label_texts"] == 0
    assert sms["empty_text_rows"] == 0
    # 官方 Adult 字段级 diff：有文件时必须 verified=true 且 0 差异；否则必须是明确的 false 状态
    diff = a["adult_official_diff"]
    official = ROOT / "data/open/uci_adult/official"
    if (official / "adult.data").exists() and (official / "adult.test").exists():
        assert diff["verified"] is True
        assert diff["field_value_mismatches"] == 0
        assert diff["field_count_mismatches"] == 0
        assert diff["exact_equal_after_normalization"] is True
        assert diff["official_data_rows"] == 32561
        assert diff["official_test_rows"] == 16281
        assert diff["official_total_rows"] == 48842
        assert diff["official_files"]["adult.data"]["sha256"] == (
            "5b00264637dbfec36bdeaab5676b0b309ff9eb788d63554ca0a249491c86603d"
        )
        assert diff["official_files"]["adult.test"]["sha256"] == (
            "a2a9044bc167a35b2361efbabec64e89d69ce82d9790d2980119aac5fd7e9c05"
        )
    else:
        raise AssertionError("LongPIBench 提示注入试点 已补齐 official/adult.data 与 adult.test，审计必须 verified=true")


def test_domain_data_triage_complete_and_consistent():
    tri = yaml.safe_load((ROOT / "frontier/domain_data_triage.yaml").read_text(encoding="utf-8"))
    assert tri["schema"] == "llmbook.domain_data_triage.v1"
    assert tri["counts_expected"] == {
        "public_small_probe": 0,
        "needs_open_model": 18,
        "needs_private_or_large": 12,
    }
    anchors = tri["anchors"]
    assert len(anchors) == 30 and len(set(anchors)) == 30
    counts = {k: sum(1 for v in anchors.values() if v["tier"] == k) for k in tri["counts_expected"]}
    assert counts == tri["counts_expected"]
    for aid, row in anchors.items():
        assert row["tier"] in tri["tiers"], aid
        assert row["need"] and row["next_action"]
    assert "patel2026leaderboards" not in anchors  # CODS 榜单预测效度试点 已移入 Lab，不再留在领域数据分诊表
    # 与台账剩余领域锚点集合完全一致
    lv = load("outputs/vApp/anchor_verification_levels.json")
    lit_domain = {
        r["anchor_id"] for r in lv["anchors"]
        if r["level"] == "literature_anchor_not_in_lab" and r["triage_category"] == "needs_domain_data"
    }
    assert lit_domain == set(anchors)
    md = (ROOT / "frontier/DOMAIN_DATA_TRIAGE.md").read_text(encoding="utf-8")
    assert "合计 30 条" in md and md.count("| `") >= 31
    for aid in anchors:
        assert f"`{aid}`" in md
    # 已进 Lab 的 6.7 锚点不在剩余分诊表里，但在 anchor_triage 标了 LongPIBench 提示注入试点 resolved
    assert LONGPIBENCH_ANCHOR not in anchors and "patel2026leaderboards" not in anchors
    at_text = (ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8")
    assert LONGPIBENCH_ANCHOR in at_text
    assert "resolved_in: 已进 Lab" in at_text
    assert "patel2026leaderboards" in at_text


def test_anchor_levels_and_priority_updated():
    d = load("outputs/vApp/anchor_verification_levels.json")
    assert d["n_anchors"] == 134
    assert d["n_probed"] == 84 and d["n_probed_unique"] == 83 and d["n_probes"] == 83
    assert d["levels"] == {
        "cpu_mechanism_probe": 82,
        "analytic_probe_no_hardware": 2,
        "literature_anchor_not_in_lab": 50,
    }
    assert sum(d["levels"].values()) == d["n_anchors"]
    assert d["triage_counts"] == {
        "cpu_probe_candidate": 0,
        "needs_domain_data": 30,
        "needs_hardware_or_cluster": 15,
        "survey_or_position": 5,
    }
    assert d["triage_rows"] == 50 and d["triage_unique_anchors"] == 50
    assert d["probe_sources"][-1] == "outputs/vApp/paraphrase_robustness.json"
    assert "domain_data_tiers" in d
    assert d["domain_data_triage_counts"] == {
        "public_small_probe": 0,
        "needs_open_model": 18,
        "needs_private_or_large": 12,
    }
    assert set(d["domain_data_tiers"]) == {"public_small_probe", "needs_open_model", "needs_private_or_large"}
    rows = [r for r in d["anchors"] if r["anchor_id"] == LONGPIBENCH_ANCHOR]
    assert len(rows) == 1
    r = rows[0]
    assert r["level"] == "cpu_mechanism_probe"
    assert r["probe_json"].startswith(
        "outputs/vApp/longpibench_pilot.json#probes.liu2026longpibench"
    )
    leaderboards_pilot_rows = [r for r in d["anchors"] if r["anchor_id"] == "patel2026leaderboards"]
    assert len(leaderboards_pilot_rows) == 1 and leaderboards_pilot_rows[0]["level"] == "cpu_mechanism_probe"
    assert leaderboards_pilot_rows[0]["probe_json"] == (
        "outputs/vApp/leaderboards_pilot.json#probes.patel2026leaderboards"
    )
    lit = [r for r in d["anchors"] if r["level"] == "literature_anchor_not_in_lab"]
    assert len(lit) == 50
    for r in lit:
        assert r["triage_category"] != "cpu_probe_candidate"
        assert r["probe_json"] is None
        if r["triage_category"] == "needs_domain_data":
            assert r.get("domain_tier") in {
                "public_small_probe", "needs_open_model", "needs_private_or_large"
            }
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert "未进 Lab 的 50 行文献锚点" in triage_md and triage_md.count("| `") >= 50
    assert LONGPIBENCH_ANCHOR not in triage_md and "patel2026leaderboards" not in triage_md
    assert "30" in triage_md and "needs_domain_data" in triage_md

    p = load("outputs/vApp/anchor_priority.json")
    assert p["n_remaining_cpu_rows"] == 0 and p["candidates"] == []
    pmd = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "50 条文献锚点" in pmd and "30 领域数据" in pmd


def test_depth_red_lines_appendix_j_and_chapter_links():
    out = subprocess.run(
        [sys.executable, "tools/audit_depth.py"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    assert "SPECIAL: PASS" in out
    assert "[PASS] docs/volumes/v03/ch05.md <= 9000: 8992 (margin 8)" in out
    assert re.search(r"\[PASS\] docs/volumes/v04/ch07\.md >= 8000: \d+ \(margin \d+\)", out)
    assert "below_target=0" in out
    # 正文新增引用句没把 3.5/4.7 推过红线
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_depth  # noqa: E402
    c35 = audit_depth.cjk((ROOT / "docs/volumes/v03/ch05.md").read_text(encoding="utf-8"))
    c47 = audit_depth.cjk((ROOT / "docs/volumes/v04/ch07.md").read_text(encoding="utf-8"))
    assert c35 == 8992 and c47 >= 8000

    j = (ROOT / "docs/appendices/J_lab_boundary_questions.md").read_text(encoding="utf-8")
    for n in ("J.1", "J.2", "J.3", "J.4", "J.5", "0.0975", "0.0013", "0.0076", "0.6541", "145.53",
              "0.0004", "0.398", "0.1307", "0.7518"):
        assert n in j, n
    assert "尚无外部试做数据" in j or "未做外部读者试做" in j

    links = {
        "docs/samples/v08_ch01_eval_validity_frontier_gate.md": ["领域数据试点输出", "J.1"],
        "docs/volumes/v08/ch06.md": ["领域数据试点输出", "J.2"],
        "docs/volumes/v09/ch01.md": ["领域数据试点输出", "J.3"],
        "docs/volumes/v06/ch07.md": ["LongPIBench 提示注入试点输出", "J.4"],
        "docs/volumes/v06/ch06.md": ["CODS 榜单预测效度试点输出", "J.5"],
    }
    for rel, needles in links.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        for n in needles:
            assert n in text, (rel, n)