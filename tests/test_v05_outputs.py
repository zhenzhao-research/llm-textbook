"""卷 5 推理与服务 CPU Lab 输出契约与组件测试（B9/B12）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("ch", ["ch01", "ch02", "ch03", "ch04", "ch05", "ch06"])
def test_v05_lab_contract(ch):
    p = ROOT / "outputs/v05" / f"{ch}.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    assert data["chapter"].startswith("5.")
    assert data["seed"] == 42 and 0 < data["runtime_sec"] < 480
    assert data["assertions"] and all(a["passed"] for a in data["assertions"])
    assert data["figures"]
    for rel in data["figures"]:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 1000
    assert json.loads(json.dumps(data, ensure_ascii=False)) == data


def test_v05_metrics_speculative_and_scheduler():
    m2 = json.loads((ROOT / "outputs/v05/ch02.json").read_text(encoding="utf-8"))["metrics"]
    assert m2["best"]["m"] == 8 and m2["best"]["simulated_speedup"] > 3.0
    assert m2["distribution_tv_distance"] < 0.05
    # 乐观上界必须不低于实际模拟加速比
    assert m2["best"]["theoretical_speedup"] + 1e-6 >= m2["best"]["simulated_speedup"]
    m3 = json.loads((ROOT / "outputs/v05/ch03.json").read_text(encoding="utf-8"))["metrics"]
    c, s = m3["high_load"]["continuous"], m3["high_load"]["static"]
    assert c["ttft_p99"] < s["ttft_p99"] and c["utilization"] > s["utilization"]
    assert c["tokens_per_s"] > s["tokens_per_s"]
    assert 0.0 < c["utilization"] <= 1.0 and 0.0 < s["utilization"] <= 1.0


def test_v05_metrics_distributed_cost_edge():
    m4 = json.loads((ROOT / "outputs/v05/ch04.json").read_text(encoding="utf-8"))["metrics"]
    assert m4["tp_comm_world8"]["comm_bytes_per_step"] > 0
    assert m4["kv_transfer_world8"]["kv_bytes_transferred"] > 0
    assert len(m4["runs"]) >= 2
    m5 = json.loads((ROOT / "outputs/v05/ch05.json").read_text(encoding="utf-8"))["metrics"]
    row = {r["name"]: r for r in m5["cost_rows"]}
    assert row["int8_batch16"]["cost_per_1k_tokens"] < row["fp16_batch8"]["cost_per_1k_tokens"]
    assert row["compiled_batch32"]["cost_per_1k_tokens"] < row["int8_batch16"]["cost_per_1k_tokens"]
    assert all(r["slo_met"] for r in m5["capacity_rows"])
    assert m5["capacity_rows"][-1]["replicas"] == 15
    m6 = json.loads((ROOT / "outputs/v05/ch06.json").read_text(encoding="utf-8"))["metrics"]
    rows = m6["rows"]
    assert rows[-1]["kv_mb"] == pytest.approx(rows[0]["kv_mb"] * 16)
    cfgs = {(c["params_b"], c["bits"]): c for c in m6["model_configs"]}
    assert cfgs[(7.0, 4)]["fits_8gb"] and not cfgs[(7.0, 16)]["fits_8gb"]
    assert len(m6["private_deployment_checklist"]) >= 3


def test_v05_components():
    from llmbook.inference.cost import capacity_plan, unit_cost
    from llmbook.inference.edge import kv_cache_bytes, memory_budget
    from llmbook.inference.speculative import expected_speedup
    assert kv_cache_bytes(2, 8, 4, 1, 2, n_kv_heads=2, n_heads=2) == 2 * 1 * 4 * 2 * 2 * 4 * 2
    b = memory_budget(8, weight_bits=4, runtime_bytes=1)
    assert b["total_bytes"] == pytest.approx(4 + 1) and b["fits"] is None
    assert callable(unit_cost) and callable(capacity_plan) and callable(expected_speedup)