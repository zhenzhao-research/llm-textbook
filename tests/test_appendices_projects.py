"""B25 收口测试：附录 A–G、H.2 Lab、补齐鲁 1/2/4/5 项目与 10 个项目齐全性。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_appendices_metadata_and_files():
    meta = json.loads((ROOT / "outputs/vApp/appendices.json").read_text(encoding="utf-8"))
    assert meta["chapters"] == 67
    assert meta["exercises"] >= 67 * 6
    assert meta["anchors"] == 134
    assert meta["unique_works"] == 133 and meta["bib_entries"] == 133
    assert meta["cross_chapter_reuse"] == 1
    assert meta["duplicate_works"] == 0 and meta["duplicate_bibkeys"] == 0
    assert meta["chapter_exercise_gaps"] == []
    assert all(a["passed"] for a in meta["assertions"])
    names = ["A_symbols_glossary.md", "B_paper_map.md", "C_diagnostic_test.md",
             "D_exercise_answers.md", "E_troubleshooting.md", "F_templates.md",
             "G_engineering_schedule.md"]
    for name in names:
        p = ROOT / "docs/appendices" / name
        assert p.exists() and p.stat().st_size > 1500, name
        text = p.read_text(encoding="utf-8")
        for bad in ("[待查]", "TBD", "待补", "TODO"):
            assert bad not in text, (name, bad)


def test_h2_stats_prelim_outputs():
    out = ROOT / "outputs/vH/h02_stats_prelim.json"
    if not out.exists():
        subprocess.run([sys.executable, "-m", "labs.vH.h02_stats_prelim"], cwd=ROOT, check=True)
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["chapter"] == "H.2"
    assert len(d["assertions"]) == 4 and all(a["passed"] for a in d["assertions"])
    cov = d["metrics"]["coverage"][0]
    assert cov["wilson_coverage"] > cov["wald_coverage"]
    hg = d["metrics"]["hypergeom_pass_at_k"]
    assert hg["abs_bias"] < 0.01
    assert d["metrics"]["required_sample_size"]["half_width_0.05"] == 385
    assert (ROOT / "docs/appendices/H2_stats_prelim.md").exists()


def test_new_projects_outputs():
    for vol in ("v01", "v02", "v04", "v05"):
        p = ROOT / f"outputs/{vol}/project.json"
        assert p.exists(), p
        d = json.loads(p.read_text(encoding="utf-8"))
        assert d["rubric"]["all_passed"] is True, vol
        assert d["rubric"]["score"] == 1.0, vol
        for rel in d["artifacts"]:
            assert (ROOT / rel).exists(), (vol, rel)


def test_ten_volume_projects_exist_and_pass():
    existing = []
    for v in range(10):
        p = ROOT / f"outputs/v{v:02d}/project.json"
        if p.exists():
            existing.append(v)
    assert existing == [0, 1, 2, 4, 5, 6, 7, 8, 9]
    v3 = json.loads((ROOT / "projects/v03_7b_design/results.json").read_text(encoding="utf-8"))
    assert all(a["passed"] for a in v3["assertions"]) and len(v3["assertions"]) == 9
    # 卷 0 项目无 rubric score 时也必须有 checks 全通过
    v0 = json.loads((ROOT / "outputs/v00/project.json").read_text(encoding="utf-8"))
    assert all(c["passed"] for c in v0["rubric"]["checks"])
    assert len(existing) + 1 == 10


def test_docs_final_markers():
    for rel in ("README.md", "docs/API_CONTRACT.md", "docs/OUTPUT_SCHEMA.md",
                "docs/PACKAGE_MAP.md", "docs/SYMBOLS.md", "docs/V2.3.1_ERRATA.md",
                "frontier/OWNERS.md"):
        assert (ROOT / rel).exists(), rel
    assert "# API 契约（v2.3-E1）" in (ROOT / "docs/API_CONTRACT.md").read_text(encoding="utf-8")
    readme_detailed = (ROOT / "docs/README_DETAILED.md").read_text(encoding="utf-8")
    assert "v2.3-E1" in readme_detailed and "EXPERIMENT_INDEX.md" in readme_detailed
    assert "本卷无强近作章：0.1" in (ROOT / "frontier/v00_FRONTIER.md").read_text(encoding="utf-8")