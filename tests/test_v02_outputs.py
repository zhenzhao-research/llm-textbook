"""卷 2 CPU Lab 输出契约测试（不重跑训练，只校验冻结的 JSON/SVG；B1.4 扩到 2.7–2.8）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "chapter,lab,runtime_limit",
    [
        ("2.1", "profile", 30), ("2.2", "dedup", 120), ("2.3", "mix", 600),
        ("2.4", "objectives", 120), ("2.5", "stability", 120), ("2.6", "distributed", 120),
        ("2.7", "scaling", 300), ("2.8", "long_context", 600),
    ],
)
def test_v02_lab_output_contract(chapter, lab, runtime_limit):
    path = ROOT / "outputs" / "v02" / f"ch{int(chapter.split('.')[1]):02d}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["chapter"] == chapter and data["lab"] == lab
    assert data["seed"] == 42
    assert data["runtime_sec"] > 0 and data["runtime_sec"] < runtime_limit
    assert data["assertions"], "每个 Lab 必须至少有一条断言"
    assert all(a["passed"] for a in data["assertions"])
    assert data["figures"]
    for rel in data["figures"]:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 1000


def test_v02_outputs_are_json_serializable_and_seeded_consistently():
    for name in ("ch01.json", "ch02.json", "ch03.json", "ch04.json", "ch05.json", "ch06.json", "ch07.json", "ch08.json"):
        data = json.loads((ROOT / "outputs" / "v02" / name).read_text(encoding="utf-8"))
        assert json.loads(json.dumps(data, ensure_ascii=False)) == data
    ch01 = json.loads((ROOT / "outputs" / "v02" / "ch01.json").read_text(encoding="utf-8"))
    assert ch01["metrics"]["n_docs"] == 2000
    assert abs(sum(ch01["metrics"]["domain_share"].values()) - 1.0) < 1e-4
    ch02 = json.loads((ROOT / "outputs" / "v02" / "ch02.json").read_text(encoding="utf-8"))
    assert ch02["metrics"]["n_removed_by_dedup"] == 80
    assert ch02["metrics"]["pii_remaining_after_mask"] == 0
    ch03 = json.loads((ROOT / "outputs" / "v02" / "ch03.json").read_text(encoding="utf-8"))
    assert len(ch03["metrics"]["runs"]) == 4
    assert all(r["runtime_sec"] > 0 for r in ch03["metrics"]["runs"])

def test_b13_outputs_required_fields_and_assertion_counts():
    ch04 = json.loads((ROOT / "outputs" / "v02" / "ch04.json").read_text(encoding="utf-8"))
    m4 = ch04["metrics"]
    for key in ("clm_loss", "mlm_loss", "fim_loss", "n_targets", "pack_mask_check"):
        assert key in m4
    assert m4["n_targets"]["clm"] == 256 and m4["n_targets"]["mlm"] == 48 and m4["n_targets"]["fim"] == 72
    assert m4["pack_mask_check"]["leakage_free"] is True
    assert m4["pack_mask_check"]["logits_max_abs_diff_vs_unpacked"] < 1e-6
    assert m4["pack_mask_check"]["unmasked_max_abs_diff_vs_unpacked"] > 1e-2
    assert len(ch04["assertions"]) == 6 and all(a["passed"] for a in ch04["assertions"])

    ch05 = json.loads((ROOT / "outputs" / "v02" / "ch05.json").read_text(encoding="utf-8"))
    m5 = ch05["metrics"]
    for key in ("lr_schedule", "loss_curve", "grad_norm", "spike_flags", "clip_applied"):
        assert key in m5
    assert len(m5["lr_schedule"]["cosine"]) == len(m5["lr_schedule"]["wsd"]) == 60
    assert len(m5["loss_curve"]["clip"]) == len(m5["loss_curve"]["no_clip"]) == 45
    assert m5["spike_flags"]["no_clip"]["spike_steps"] and m5["spike_flags"]["clip"]["spike_steps"]
    assert m5["clip_applied"]["clip_run"]["post_clip_norm_at_spike"] <= m5["clip_applied"]["clip_run"]["clip_norm"] + 1e-6
    assert len(m5["scan"]) == 6
    assert len(ch05["assertions"]) == 6 and all(a["passed"] for a in ch05["assertions"])

    ch06 = json.loads((ROOT / "outputs" / "v02" / "ch06.json").read_text(encoding="utf-8"))
    m6 = ch06["metrics"]
    for key in ("memory_breakdown", "traffic_breakdown", "ddp_grad_max_diff", "strategy_table"):
        assert key in m6
    assert len(m6["strategy_table"]) == 6
    assert m6["ddp_grad_max_diff"] <= 1e-6 and m6["ddp_demo"]["passed"] is True
    assert m6["memory_breakdown"]["total_gb"] == pytest.approx(sum(m6["memory_breakdown"]["breakdown_bytes"].values()) / 1e9)
    assert m6["traffic_breakdown"]["per_rank_total_gb"] > 0
    assert len(ch06["assertions"]) == 7 and all(a["passed"] for a in ch06["assertions"])


def test_b14_v02_outputs_required_fields():
    ch07 = json.loads((ROOT / "outputs" / "v02" / "ch07.json").read_text(encoding="utf-8"))
    m7 = ch07["metrics"]
    for key in ("source_notes", "fit_exponents", "residual", "allocation", "extrapolation_range"):
        assert key in m7
    assert m7["source_notes"]["points_count_raw"] == 244
    assert m7["source_notes"]["points_used"] == 208
    assert len(m7["allocation"]) == 4
    assert all(abs(6.0 * a["params"] * a["tokens"] / a["budget_flops"] - 1.0) < 1e-9 for a in m7["allocation"])
    assert [a["extrapolated"] for a in m7["allocation"]] == [False, False, True, True]
    assert m7["fit_exponents"]["alpha"] == pytest.approx(0.3394, abs=5e-3)
    assert m7["fit_exponents"]["beta"] == pytest.approx(0.2844, abs=5e-3)
    assert len(ch07["assertions"]) == 6 and all(a["passed"] for a in ch07["assertions"])

    ch08 = json.loads((ROOT / "outputs" / "v02" / "ch08.json").read_text(encoding="utf-8"))
    m8 = ch08["metrics"]
    for key in ("rope_check", "interp_mapping", "needle_by_position", "degradation_note"):
        assert key in m8
    assert m8["interp_mapping"]["L_train"] == 64 and m8["interp_mapping"]["L_target"] == 512
    ndp = m8["needle_by_position"]
    assert ndp["eval_lengths"] == [64, 128, 256, 384, 512]
    assert len(ndp["positions"]) == 5
    assert ndp["mean_by_length"]["original"]["64"] == 1.0
    assert ndp["mean_by_length"]["original"]["512"] < 0.8
    assert ndp["mean_by_length"]["interpolated"]["512"] >= 0.9
    assert len(ch08["assertions"]) == 5 and all(a["passed"] for a in ch08["assertions"])
