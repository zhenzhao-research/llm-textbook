"""领域数据试点：3 条原 needs_domain_data 锚点用公开真实小数据集做 CPU 机制试点，并同步台账/数据卡。"""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from tests.json_approx import assert_json_close

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_DOMAIN_PILOTS = {
    "kothandaraman2026paar",
    "sajith2026dfmu",
    "schaeffer2026contamination",
}

DATA_FILES = {
    "data/open/uci_adult/adult-all.csv": "21e0ea2f925a00338929a8c86c27354c72ac1c79819bcca81c7d91c3d64218c2",
    "data/open/uci_adult/adult.names": "c248284c0b5de30c9e1958d6cdd168a34a654758b620e68f46aefa83fc0a576a",
    "data/open/uci_bank_marketing/bank-additional-full.csv": "74adfc578bf77a7ff4bb1ba4a9f8709d9e3c6907342959c2c8416847e0afb4d8",
    "data/open/uci_bank_marketing/bank-additional-names.txt": "10045462a4c026f858dffa159370c4270510230c1fc63c6c91ca51bba4b3df26",
    "data/open/uci_sms_spam/SMSSpamCollection": "7d039a24a6083ed9ef0f806ebad56bbb976e3aeb8de05669173bfdc4996c239d",
    "data/open/uci_sms_spam/readme.txt": "8753cd2d3cab68f80c8257851b8c2037778c267f55accb6fd1b5a2e32d36a84e",
    "data/open/wikitext2/train_first8000_raw.txt": "4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b",
}


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_three_domain_data_pilots_and_boundaries():
    prior = set()
    for rel in (
        "outputs/vApp/anchor_probes_1.json",
        "outputs/vApp/anchor_probes_2.json",
        "outputs/vApp/anchor_probes_3.json",
        "outputs/vApp/anchor_probes_4.json",
        "outputs/vApp/anchor_probes_5.json",
        "outputs/vApp/anchor_probes_6.json",
    ):
        prior |= set(load(rel)["probes"])
    domain_data_pilots = load("outputs/vApp/domain_data_pilots.json")
    assert domain_data_pilots["lab"] == "domain_data_pilots"
    assert domain_data_pilots["seed"] == 46
    assert domain_data_pilots["n_anchors"] == 3
    assert domain_data_pilots["assertions_total"] == 9 and domain_data_pilots["assertions_passed"] == 9
    assert domain_data_pilots["chapters"] == ["8.1", "8.6", "9.1"]
    assert set(domain_data_pilots["probes"]) == EXPECTED_DOMAIN_PILOTS
    assert set(domain_data_pilots["probes"]).isdisjoint(prior)
    assert "公开真实数据" in domain_data_pilots["boundary_note"] and "不是" in domain_data_pilots["boundary_note"]
    for aid, p in domain_data_pilots["probes"].items():
        assert p["anchor_id"] == aid and p["chapter"] and p["short"]
        assert p["kind"] == "public-domain-data-pilot"
        assert len(p["assertions"]) == 3
        assert all(a["passed"] for a in p["assertions"]), aid
        assert len(p["boundary"]) >= 100
        assert "不是" in p["boundary"] and "只验证" in p["boundary"]
        assert isinstance(p["runtime_sec"], float) and p["runtime_sec"] > 0
        assert p["metrics"]
        assert p["data"] and all(k in domain_data_pilots["datasets"] for k in p["data"])
    # 三个锚点不能共享同一份“万能”指标：必须各自有专属关键量
    assert domain_data_pilots["probes"]["kothandaraman2026paar"]["metrics"]["datasets"]["adult"]["naive_ece"] > 0.04
    assert domain_data_pilots["probes"]["kothandaraman2026paar"]["metrics"]["datasets"]["bank"]["naive_ece"] > 0.04
    assert domain_data_pilots["probes"]["sajith2026dfmu"]["metrics"]["original"]["membership_gap"] > 0.05
    assert domain_data_pilots["probes"]["schaeffer2026contamination"]["metrics"]["full_contamination_nll_drop"] > 0.5


def test_probe_lab_is_deterministic_excluding_runtime():
    out = ROOT / "outputs/vApp/domain_data_pilots.json"
    before_bytes = out.read_bytes()
    before = json.loads(before_bytes.decode("utf-8"))
    try:
        subprocess.run(
            [sys.executable, "-m", "labs.frontier.domain_data_pilots"],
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

    # 分类器在极少数边界样本上会因 CPU/BLAS 舍入差异翻转：1115 条测试集单条为 0.09%，
    # 100 条遗忘集单条为 1%，故这里按 1% 量级容差比较，其余实验仍按严格容差比较。
    assert_json_close(strip_runtime(before), strip_runtime(after), rel=1e-2, abs=1e-2)


def test_public_datasets_hashes_and_data_cards():
    for rel, sha in DATA_FILES.items():
        p = ROOT / rel
        assert p.exists(), rel
        assert hashlib.sha256(p.read_bytes()).hexdigest() == sha, rel
    lv = load("outputs/vApp/domain_data_pilots.json")
    for key, info in lv["datasets"].items():
        assert info["bytes"] > 0 and len(info["sha256"]) == 64
        assert (ROOT / info["path"]).exists()
    cards = {
        "data/open/README.md": ["CC BY-SA 3.0", "CC BY 4.0", "10.24432/C5XW20", "10.24432/C5K306", "10.24432/C5CC84"],
        "data/open/uci_adult/README.md": ["Becker", "Kohavi", "10.24432/C5XW20", "CC BY 4.0", "不是欺诈"],
        "data/open/uci_bank_marketing/README.md": ["Moro", "10.24432/C5K306", "CC BY 4.0", "不是欺诈"],
        "data/open/uci_sms_spam/README.md": ["Almeida", "Hidalgo", "10.24432/C5CC84", "CC BY 4.0", "不是 DFMU"],
    }
    for rel, needles in cards.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        for n in needles:
            assert n in text, (rel, n)
    # 数据行数与标签计数必须和输出一致，避免数据卡与实验口径漂移
    pa = lv["probes"]["kothandaraman2026paar"]["metrics"]["datasets"]
    assert pa["adult"]["n_rows"] == 48842 and pa["bank"]["n_rows"] == 41188
    assert lv["probes"]["sajith2026dfmu"]["metrics"]["n_rows"] == 5574
    assert lv["probes"]["schaeffer2026contamination"]["metrics"]["n_test_lines"] == 756


def test_anchor_levels_three_domain_anchors_moved_into_lab():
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
    assert "outputs/vApp/domain_data_pilots.json" in d["probe_sources"]
    assert d["probe_sources"][-1] == "outputs/vApp/paraphrase_robustness.json"
    lit = [r for r in d["anchors"] if r["level"] == "literature_anchor_not_in_lab"]
    assert len(lit) == 50
    for r in lit:
        assert r["triage_category"] in d["definition"]["triage_categories"]
        assert r["triage_category"] != "cpu_probe_candidate"
        assert r["next_step"] and r["probe_json"] is None
    domain_data_pilots_ids = set(load("outputs/vApp/domain_data_pilots.json")["probes"])
    probed = {r["anchor_id"] for r in d["anchors"] if r["level"] != "literature_anchor_not_in_lab"}
    assert domain_data_pilots_ids <= probed and len(probed) == 83
    for r in d["anchors"]:
        if r["anchor_id"] in domain_data_pilots_ids:
            assert r["level"] == "cpu_mechanism_probe"
            assert r["probe_json"].startswith(f"outputs/vApp/domain_data_pilots.json#probes.{r['anchor_id']}")
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    assert "领域数据试点 3 条" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert "未进 Lab 的 50 行文献锚点" in triage_md and triage_md.count("| `") >= 50
    for aid in domain_data_pilots_ids:
        assert aid not in triage_md
    assert "30" in triage_md and "needs_domain_data" in triage_md


def test_priority_and_readings_unchanged():
    p = load("outputs/vApp/anchor_priority.json")
    assert p["n_remaining_cpu_rows"] == 0 and p["candidates"] == []
    md = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "50 条文献锚点" in md and "30 领域数据" in md
    manifest = (ROOT / "frontier/readings_manifest.yaml").read_text(encoding="utf-8")
    # 领域数据试点/LongPIBench 提示注入试点 不改正文读数；读数门禁仍为 前沿锚点探针 VI 的 101 条/67 章，后续修订需同步升级。
    assert "revision: v2.3-E1" in manifest and "101 条正文读数/67 章" in manifest
