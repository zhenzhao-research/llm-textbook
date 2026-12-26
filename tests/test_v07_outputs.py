"""卷 7 多模态 Lab 输出契约与组件测试（B14）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("ch", ["ch01", "ch02", "ch03", "ch04", "ch05", "ch06"])
def test_v07_lab_contract(ch):
    data = json.loads((ROOT / "outputs/v07" / f"{ch}.json").read_text(encoding="utf-8"))
    assert data["chapter"].startswith("7.")
    assert data["seed"] == 42 and 0 < data["runtime_sec"] < 480
    assert data["assertions"] and all(a["passed"] for a in data["assertions"])
    for rel in data["figures"]:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 1000
    assert json.loads(json.dumps(data, ensure_ascii=False)) == data


def test_v07_vision_projector_metrics():
    m1 = json.loads((ROOT / "outputs/v07/ch01.json").read_text(encoding="utf-8"))["metrics"]
    assert m1["test_accuracy"] == 1.0
    assert m1["n_patches"] == 16 and m1["patch_dim"] == 16
    m2 = json.loads((ROOT / "outputs/v07/ch02.json").read_text(encoding="utf-8"))["metrics"]
    assert m2["params"]["linear"] == 393728
    assert m2["params"]["mlp"] == 656384
    assert m2["params"]["qformer_lite"] == 2500608


def test_v07_diffusion_generation_metrics():
    m3 = json.loads((ROOT / "outputs/v07/ch03.json").read_text(encoding="utf-8"))["metrics"]
    assert m3["ddpm_loss_end"] < 0.7 * m3["ddpm_loss_start"]
    assert m3["fm_loss_end"] < 0.7 * m3["fm_loss_start"]
    rows = m3["cfg_sweep"]
    assert rows[0]["mode_purity"] < rows[1]["mode_purity"] <= rows[2]["mode_purity"]
    assert rows[-1]["spread_to_requested_mode"] < rows[0]["spread_to_requested_mode"]
    m4 = json.loads((ROOT / "outputs/v07/ch04.json").read_text(encoding="utf-8"))["metrics"]
    sweep = m4["step_sweep"]
    assert sweep[-1]["toy_energy_distance"] < 0.8 * sweep[0]["toy_energy_distance"]
    assert sweep[-1]["toy_energy_distance"] <= sweep[2]["toy_energy_distance"]
    assert m4["latent"]["tokens"] == 16


def test_v07_audio_eval_metrics():
    m5 = json.loads((ROOT / "outputs/v07/ch05.json").read_text(encoding="utf-8"))["metrics"]
    assert m5["feature_dim"] == [59, 24]
    assert m5["decoded_ids"] == [1, 1, 2, 3, 4, 4, 2, 1]
    assert m5["path_length"] == 24
    m6 = json.loads((ROOT / "outputs/v07/ch06.json").read_text(encoding="utf-8"))["metrics"]
    assert m6["overall"]["hits"] == 5 and m6["overall"]["n"] == 12
    assert m6["by_category"]["counting"]["rate"] == 0.25
    proto = ROOT / "outputs/v07/eval_protocol.md"
    assert proto.is_file() and "分母口径" in proto.read_text(encoding="utf-8")


def test_v07_components():
    import numpy as np
    import torch
    from llmbook.multimodal.audio import collapse_blank_repeats, ctc_greedy_decode
    from llmbook.multimodal.diffusion import ForwardSchedule, cfg_combine, flow_path, score_from_eps
    from llmbook.multimodal.eval_protocol import check_counting_hallucination, Sample
    from llmbook.multimodal.generation import DiTLite, LatentDummy, text_condition_embed
    from llmbook.multimodal.projector import LinearProjector, MLPProjector, QFormerLite
    sched = ForwardSchedule(T=10)
    assert sched.alpha_bar.shape == (10,) and (sched.alpha_bar[1:] < sched.alpha_bar[:-1]).all()
    eps = torch.tensor([[1.0, -1.0]])
    sc = score_from_eps(eps, sched.alpha_bar[0])
    assert sc.shape == (1, 2) and torch.all(torch.isfinite(sc)) and torch.sign(sc[0, 0]) == -1
    a, b = torch.zeros(1, 2), torch.ones(1, 2)
    assert torch.allclose(cfg_combine(a, b, 0.0), a)
    xt, u = flow_path(a, b, torch.tensor([0.5]))
    assert torch.allclose(xt, torch.full((1, 2), 0.5)) and torch.allclose(u, b - a)
    assert collapse_blank_repeats([0, 1, 1, 0, 2, 2, 0], 0) == [1, 2]
    assert ctc_greedy_decode(np.eye(6)[[1, 0, 1, 5]], blank_id=0) == [1, 1, 5]
    s = Sample("x", "img", "count?", "3", "counting", reference_count=3)
    assert check_counting_hallucination(s, "There are 4.")["hit"]
    assert not check_counting_hallucination(s, "There are 3.")["hit"]
    assert LatentDummy(4)(torch.zeros(1, 1, 16, 16)).shape == (1, 1, 4, 4)
    p_lin = LinearProjector(16, 8)
    p_mlp = MLPProjector(16, 8)
    q = QFormerLite(num_queries=4, d=8, n_heads=2, d_in=16)
    x = torch.randn(2, 5, 16); c = torch.randn(2, 3, 16)
    assert p_lin(x).shape == (2, 5, 8) and p_mlp(x).shape == (2, 5, 8) and q(x).shape == (2, 4, 8)
    m = DiTLite(d=8, depth=1, n_heads=2, in_dim=2)
    assert m(torch.randn(2, 1, 2), torch.tensor([0.2, 0.8]), torch.tensor([1, 2])).shape == (2, 1, 2)
    assert text_condition_embed(torch.tensor([1, 2]), 8).shape == (2, 8)
