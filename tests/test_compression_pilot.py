"""SmolLM2-135M 压缩交互试点：3.5 nema2026compression 的 SmolLM2-135M CPU 压缩因子消融、数据卡、台账与附录 J.6。"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest
import torch
import yaml

from labs.frontier import compression_pilot as compression_pilot

ROOT = Path(__file__).resolve().parents[1]
COMPRESSION_ANCHOR = "nema2026compression"
MODEL_CACHE = Path.home() / "models" / "smollm2-135m"


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_pilot_structure_and_key_metrics():
    d = load("outputs/vApp/compression_pilot.json")
    assert d["lab"] == "compression_pilot" and d["seed"] == 49
    assert d["n_anchors"] == 1 and d["chapters"] == ["3.5"]
    assert d["assertions_total"] == 7 and d["assertions_passed"] == 7
    assert set(d["probes"]) == {COMPRESSION_ANCHOR}
    p = d["probes"][COMPRESSION_ANCHOR]
    assert p["anchor_id"] == COMPRESSION_ANCHOR and p["chapter"] == "3.5"
    assert len(p["assertions"]) == 7 and all(a["passed"] for a in p["assertions"])
    assert {a["name"] for a in p["assertions"]} == {
        "model_and_data_provenance",
        "baseline_ppl_sanity",
        "int8_per_channel_near_lossless_relative_to_nf4_and_prune",
        "nf4_plus_prune_materially_worse_and_order_sensitive",
        "int8_plus_prune_stays_close_to_prune_alone",
        "lora_only_is_a_modest_control",
        "lora_recovery_improves_compressed_but_residual_gap_persists",
    }
    assert "不是" in p["boundary"] and "2,048" in p["boundary"] and "fake" in p["boundary"]

    prov = p["provenance"]
    assert prov["model_id"] == "HuggingFaceTB/SmolLM2-135M"
    assert prov["model_revision"] == "93efa2f097d58c2a74874c7e644dbc9b0cee75a2"
    assert prov["model_license"] == "Apache-2.0"
    assert prov["model_params"] == 134_515_008
    assert prov["model_files_sha256"]["model.safetensors"] == (
        "80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1"
    )
    assert prov["linear_stats"]["linear_weight_numel"] == 106_168_320
    assert prov["linear_stats"]["linear_zero_fraction"] == 0.0
    assert prov["nominal_weight_mb"]["bf16_linear_weights_mb"] == 212.337
    assert prov["nominal_weight_mb"]["int8_per_channel_linear_weights_mb"] == 106.79
    assert prov["nominal_weight_mb"]["nf4_b64_linear_weights_mb"] == 59.72

    data = prov["data"]
    assert data["sha256"] == "4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b"
    assert data["lines_kept"] == 3_777 and data["train_lines"] == 3_021 and data["test_lines"] == 756
    assert data["train_tokens"] == 430_156 and data["test_tokens"] == 105_258
    assert data["train_tokens_used"] == 3_072 and data["eval_tokens_used"] == 2_048

    c = p["configs"]
    assert len(c) == 14
    assert c["baseline_fp32"]["ppl"] == pytest.approx(24.071732, abs=1e-6)
    assert c["int8_per_channel"]["ppl"] == pytest.approx(24.531915, abs=1e-6)
    assert c["int8_per_channel"]["delta_pct_vs_base"] == 1.912
    assert c["int8_dynamic_cpu"]["ppl"] == pytest.approx(74.935214, abs=1e-6)
    assert c["nf4_b64"]["ppl"] == pytest.approx(32.415054, abs=1e-6)
    assert c["prune25_l1"]["ppl"] == pytest.approx(40.443347, abs=1e-6)
    assert c["nf4_then_prune25"]["ppl"] == pytest.approx(54.253751, abs=1e-6)
    assert c["prune25_then_nf4"]["ppl"] == pytest.approx(55.537993, abs=1e-6)
    assert c["int8_channel_then_prune25"]["ppl"] == pytest.approx(40.541544, abs=1e-6)
    assert c["prune25_then_int8_channel"]["ppl"] == pytest.approx(40.389251, abs=1e-6)
    assert c["lora_only_fp32"]["ppl"] == pytest.approx(23.285013, abs=1e-6)
    assert c["nf4_then_prune25_then_lora"]["ppl"] == pytest.approx(46.21618, abs=1e-6)
    assert c["prune25_then_nf4_then_lora"]["ppl"] == pytest.approx(47.164757, abs=1e-6)
    assert c["lora_only_fp32"]["lora"]["trainable_params"] == 2_442_240
    assert c["nf4_b64"]["lora"] is None
    assert c["nf4_then_prune25_then_lora"]["lora"]["steps"] == 6
    assert c["nf4_b64"]["zero_fraction"] == pytest.approx(0.096055, abs=1e-6)
    assert c["nf4_then_prune25"]["zero_fraction"] == pytest.approx(0.250614, abs=1e-6)
    assert c["int8_dynamic_cpu"]["zero_fraction"] is None
    assert c["nf4_then_prune25"]["delta_pct_vs_base"] == 125.384

    der = p["derived"]
    assert der["order_nf4_prune"]["abs_diff"] == 1.284242
    assert der["order_nf4_prune"]["rel_diff_pct"] == 2.312
    assert der["order_int8_prune"]["abs_diff"] == 0.152293
    assert der["lora_only_gain_pct"] == 3.268
    lc = der["lora_controls"]
    assert set(lc) == {
        "prune25_then_lora",
        "nf4_then_lora",
        "nf4_then_prune25_then_lora",
        "prune25_then_nf4_then_lora",
    }
    assert all(v["still_above_fp32_baseline"] for v in lc.values())
    assert all(v["gap_vs_lora_only_ppl"] > 0 for v in lc.values())


def test_compression_helpers_are_deterministic():
    torch.manual_seed(49)

    class Tiny(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.proj = torch.nn.Linear(8, 8)

    m = Tiny()
    w0 = m.proj.weight.detach().clone()

    m_int8 = copy.deepcopy(m)
    compression_pilot.apply_int8_per_channel(m_int8)
    w8 = m_int8.proj.weight.detach()
    row_scale = w0.abs().amax(dim=1, keepdim=True).clamp_min(1e-8) / 127.0
    assert torch.allclose(w8, torch.round(w0 / row_scale).clamp(-127, 127) * row_scale, atol=1e-6)
    assert torch.all(w8.abs() <= w0.abs().amax(dim=1, keepdim=True) + 1e-6)

    m_nf4 = copy.deepcopy(m)
    compression_pilot.apply_nf4(m_nf4)
    w4 = m_nf4.proj.weight.detach().reshape(-1)
    assert w4.numel() == 64
    amax = w0.reshape(-1).abs().amax()
    assert torch.all(w4.abs() <= amax + 1e-6)
    # 每个反量化值应落在 NF4 码本 × absmax 的集合里（block=64，此张量恰为 1 块）。
    assert torch.unique(w4).numel() <= 16
    assert torch.any(w4 == 0)
    m_nf4_b = copy.deepcopy(m)
    compression_pilot.apply_nf4(m_nf4_b)
    assert torch.equal(m_nf4_b.proj.weight, m_nf4.proj.weight)

    m_prune = copy.deepcopy(m)
    compression_pilot.apply_prune25(m_prune)
    zf = float((m_prune.proj.weight == 0).float().mean())
    assert 0.24 <= zf <= 0.26

    m_a = copy.deepcopy(m)
    compression_pilot.apply_nf4(m_a)
    compression_pilot.apply_prune25(m_a)
    m_b = copy.deepcopy(m)
    compression_pilot.apply_nf4(m_b)
    compression_pilot.apply_prune25(m_b)
    assert torch.equal(m_a.proj.weight, m_b.proj.weight)

    stats = {
        "linear_weight_numel": 1_000_000,
        "linear_out_channels": 10_000,
        "nf4_block_count": 16_000,
    }
    assert compression_pilot.nominal_weight_mb([], stats)["nominal_linear_weights_mb"] == 2.0
    assert compression_pilot.nominal_weight_mb(["int8_channel"], stats)["nominal_linear_weights_mb"] == 1.04
    assert compression_pilot.nominal_weight_mb(["nf4_b64"], stats)["nominal_linear_weights_mb"] == 0.564


def test_data_model_card_and_registry():
    card = (ROOT / "data/open/smollm2_135m/DATA_CARD.md").read_text(encoding="utf-8")
    for needle in (
        "HuggingFaceTB/SmolLM2-135M",
        "93efa2f097d58c2a74874c7e644dbc9b0cee75a2",
        "Apache License 2.0",
        "134,515,008",
        "80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1",
        "4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b",
        "不进入 Git 仓库 / 交付 zip",
        "不是论文全量复现",
        "fake quant",
        "稠密张量",
    ):
        assert needle in card, needle
    readme = (ROOT / "data/open/README.md").read_text(encoding="utf-8")
    for needle in ("smollm2_135m", "SmolLM2-135M", "Apache-2.0", "270 MB"):
        assert needle in readme, needle
    d = load("outputs/vApp/compression_pilot.json")
    sf = MODEL_CACHE / "model.safetensors"
    if sf.exists():
        h = hashlib.sha256()
        with sf.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        assert h.hexdigest() == d["probes"][COMPRESSION_ANCHOR]["provenance"]["model_files_sha256"]["model.safetensors"]


def test_ledger_updated():
    tri = yaml.safe_load((ROOT / "frontier/domain_data_triage.yaml").read_text(encoding="utf-8"))
    assert tri["counts_expected"] == {
        "public_small_probe": 0, "needs_open_model": 18, "needs_private_or_large": 12,
    }
    assert len(tri["anchors"]) == 30 and COMPRESSION_ANCHOR not in tri["anchors"]
    counts = {k: sum(1 for v in tri["anchors"].values() if v["tier"] == k) for k in tri["counts_expected"]}
    assert counts == tri["counts_expected"]

    d = load("outputs/vApp/anchor_verification_levels.json")
    assert d["n_anchors"] == 134 and d["n_probed"] == 84 and d["n_probed_unique"] == 83 and d["n_probes"] == 83
    assert d["levels"] == {
        "cpu_mechanism_probe": 82, "analytic_probe_no_hardware": 2, "literature_anchor_not_in_lab": 50,
    }
    assert d["triage_counts"] == {
        "cpu_probe_candidate": 0, "needs_domain_data": 30,
        "needs_hardware_or_cluster": 15, "survey_or_position": 5,
    }
    assert d["triage_rows"] == 50 and d["triage_unique_anchors"] == 50
    assert d["domain_data_triage_counts"] == {
        "public_small_probe": 0, "needs_open_model": 18, "needs_private_or_large": 12,
    }
    assert d["probe_sources"][-1] == "outputs/vApp/paraphrase_robustness.json"
    rows = [r for r in d["anchors"] if r["anchor_id"] == COMPRESSION_ANCHOR]
    assert len(rows) == 1 and rows[0]["level"] == "cpu_mechanism_probe"
    assert rows[0]["probe_json"] == "outputs/vApp/compression_pilot.json#probes.nema2026compression"
    lit = [r for r in d["anchors"] if r["level"] == "literature_anchor_not_in_lab"]
    assert len(lit) == 50 and COMPRESSION_ANCHOR not in {r["anchor_id"] for r in lit}

    at = yaml.safe_load((ROOT / "frontier/anchor_triage.yaml").read_text(encoding="utf-8"))
    assert at["anchors"][COMPRESSION_ANCHOR]["resolved_in"] == "已进 Lab"
    md = (ROOT / "frontier/ANCHOR_LEVELS.md").read_text(encoding="utf-8")
    assert "已进 CPU Lab 84 行" in md and "83 个唯一锚点" in md and "50 条为文献锚点" in md
    triage_md = (ROOT / "frontier/ANCHOR_TRIAGE.md").read_text(encoding="utf-8")
    assert triage_md.count("| `") >= 50 and COMPRESSION_ANCHOR not in triage_md
    dom_md = (ROOT / "frontier/DOMAIN_DATA_TRIAGE.md").read_text(encoding="utf-8")
    assert "合计 30 条" in dom_md and f"| `{COMPRESSION_ANCHOR}` |" not in dom_md
    prio = (ROOT / "frontier/ANCHOR_PRIORITY.md").read_text(encoding="utf-8")
    assert "50 条文献锚点" in prio and "30 领域数据" in prio


def test_appendix_j6_and_chapter_link():
    j = (ROOT / "docs/appendices/J_lab_boundary_questions.md").read_text(encoding="utf-8")
    for needle in (
        "J.6", "SmolLM2-135M 压缩交互试点输出", "24.07", "24.53", "32.42", "40.44",
        "54.25", "55.54", "46.22", "47.16", "3.27", "98.5", "102.6", "尚无外部试做数据",
    ):
        assert needle in j, needle
    ch = (ROOT / "docs/volumes/v03/ch05.md").read_text(encoding="utf-8")
    for needle in ("SmolLM2-135M 压缩交互试点输出", "J.6", "SmolLM2-135M", "不是全量复现", "2,048 token"):
        assert needle in ch, needle