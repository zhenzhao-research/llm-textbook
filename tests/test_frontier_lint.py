"""B0 前沿 lint 的正反例测试（tools/lint_frontier.py）。"""

from __future__ import annotations

import importlib.util
import shutil
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_lint():
    path = ROOT / "tools" / "lint_frontier.py"
    spec = importlib.util.spec_from_file_location("lint_frontier_baseline", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


LINT = _load_lint()
AS_OF = date(2026, 12, 25)


def _copy_repo(tmp_path: Path) -> Path:
    dst = tmp_path / "repo"
    shutil.copytree(
        ROOT, dst,
        ignore=shutil.ignore_patterns(".pytest_cache", "__pycache__", "outputs", "plots", "*.pyc"),
    )
    return dst


def _failed(checks: list[dict]) -> list[str]:
    return [c["name"] for c in checks if not c["passed"]]


def test_baseline_scope_passes_and_covers_five_gate_samples():
    checks, summary = LINT.run_lint(ROOT, "baseline", None, AS_OF)
    assert _failed(checks) == []
    assert summary["failed"] == 0
    assert summary["target_chapters"] == ["0.1", "1.3", "4.4", "5.1", "8.1"]
    assert summary["passed"] >= 100


@pytest.mark.parametrize("ch", ["1.3", "4.4", "5.1", "0.1", "8.1"])
def test_each_gate_sample_branch_passes(ch):
    checks, summary = LINT.run_lint(ROOT, "baseline", ch, AS_OF)
    assert _failed(checks) == []
    assert summary["target_chapters"] == [ch]
    names = {c["name"] for c in checks}
    if ch == "0.1":
        assert "exempt_phrase_in_frontier" in names
        assert "exempt_revisit_not_expired" in names
    if ch in {"5.1", "8.1"}:
        assert "class_C_has_C_tier_source" in names
    if ch == "4.4":
        assert "freshness_window" in names


def test_all_scope_passes_when_67_chapters_are_migrated():
    """B25 收口后全库 67 章已迁移，all scope 必须零失败（旧版曾断言迁移前失败）。"""
    checks, summary = LINT.run_lint(ROOT, "all", None, AS_OF)
    assert summary["failed"] == 0, _failed(checks)[:5]
    assert summary["passed"] >= 1500
    assert "coverage_covers_all_67" in {c["name"] for c in checks}
    assert summary["target_chapters"] == sorted(summary["target_chapters"], key=lambda x: tuple(int(p) for p in x.split(".")))


def test_anchor_outside_18m_window_fails(tmp_path):
    root = _copy_repo(tmp_path)
    p = root / "frontier" / "anchors.yaml"
    txt = p.read_text(encoding="utf-8")
    assert 'published: "2026-12-04"' in txt and 'published: "2026-10-30"' in txt
    txt = txt.replace('published: "2026-12-04"', 'published: "2024-01-01"')
    txt = txt.replace('published: "2026-10-30"', 'published: "2024-01-01"')
    p.write_text(txt, encoding="utf-8")
    checks, summary = LINT.run_lint(root, "baseline", "1.3", AS_OF)
    assert summary["failed"] > 0
    failed = _failed(checks)
    assert "anchor_in_18m_window_ge_1" in failed
    assert "anchor_in_12m_window_ge_1" in failed
    assert "anchor_dates_in_window" in failed


def test_class_c_without_c_tier_source_fails(tmp_path):
    root = _copy_repo(tmp_path)
    p = root / "frontier" / "anchors.yaml"
    txt = p.read_text(encoding="utf-8")
    assert 'evidence_tier: "C"' in txt
    p.write_text(txt.replace('evidence_tier: "C"', 'evidence_tier: "B"'), encoding="utf-8")
    checks, _ = LINT.run_lint(root, "baseline", "5.1", AS_OF)
    assert "class_C_has_C_tier_source" in _failed(checks)


def test_exempt_missing_phrase_fails(tmp_path):
    root = _copy_repo(tmp_path)
    for rel in ["frontier/v00_FRONTIER.md", "docs/samples/v00_ch01_linear_algebra_frontier_gate.md"]:
        p = root / rel
        p.write_text(p.read_text(encoding="utf-8").replace("本卷无强近作章：0.1", ""), encoding="utf-8")
    checks, _ = LINT.run_lint(root, "baseline", "0.1", AS_OF)
    failed = _failed(checks)
    assert "exempt_phrase_in_frontier" in failed
    assert "exempt_phrase_in_chapter_doc" in failed


def test_fast_chapter_stale_verification_fails(tmp_path):
    root = _copy_repo(tmp_path)
    p = root / "frontier" / "coverage.yaml"
    txt = p.read_text(encoding="utf-8")
    p.write_text(txt.replace('last_verified_at: "2026-12-25"', 'last_verified_at: "2026-08-01"'), encoding="utf-8")
    checks, _ = LINT.run_lint(root, "baseline", "4.4", AS_OF)
    assert "freshness_window" in _failed(checks)


def test_placeholder_in_chapter_fails(tmp_path):
    root = _copy_repo(tmp_path)
    p = root / "docs" / "samples" / "v01_ch03_attention.md"
    p.write_text(p.read_text(encoding="utf-8") + "\nTODO\n", encoding="utf-8")
    checks, _ = LINT.run_lint(root, "baseline", "1.3", AS_OF)
    assert "chapter_doc_no_placeholders" in _failed(checks)


def test_bib_without_frontier_keyword_fails(tmp_path):
    root = _copy_repo(tmp_path)
    p = root / "papers" / "bibliography.bib"
    txt = p.read_text(encoding="utf-8")
    old = "keywords = {frontier, attention, sparse-attention}"
    assert old in txt
    p.write_text(txt.replace(old, "keywords = {attention}"), encoding="utf-8")
    checks, _ = LINT.run_lint(root, "baseline", "1.3", AS_OF)
    assert "anchor_fields_complete" in _failed(checks)
    detail = next(c["detail"] for c in checks if c["name"] == "anchor_fields_complete")
    assert "bib_without_frontier_keyword" in detail