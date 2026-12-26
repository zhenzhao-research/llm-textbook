"""卷 1 CPU Lab 输出契约测试（7 个章 JSON；补齐此前缺失的 v01 输出覆盖）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "chapter,runtime_limit,min_assertions",
    [("1.1", 60, 5), ("1.2", 60, 6), ("1.3", 60, 7), ("1.4", 60, 7),
     ("1.5", 60, 7), ("1.6", 120, 8), ("1.7", 60, 8)],
)
def test_v01_lab_output_contract(chapter, runtime_limit, min_assertions):
    path = ROOT / "outputs" / "v01" / f"ch{int(chapter.split('.')[1]):02d}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["chapter"] == chapter
    assert data["seed"] == 42
    assert 0 < data["runtime_sec"] < runtime_limit
    assert len(data["assertions"]) >= min_assertions
    assert all(a.get("passed") for a in data["assertions"])
    assert data["figures"], "卷 1 每个 Lab 至少应输出一张 SVG"
    for rel in data["figures"]:
        p = ROOT / rel
        assert p.is_file() and p.stat().st_size > 500
    assert isinstance(data.get("metrics"), dict) and data["metrics"]


def test_v01_outputs_json_roundtrip_and_seed_consistency():
    for minor in range(1, 8):
        path = ROOT / "outputs" / "v01" / f"ch{minor:02d}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert json.loads(json.dumps(data, ensure_ascii=False)) == data
        assert data["seed"] == 42
        assert "config" in data
