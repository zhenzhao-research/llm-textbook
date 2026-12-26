"""卷 3 CPU Lab 输出契约测试（B1.4 覆盖 3.1；B1.5/B1.6 扩展到 3.2–3.6 与卷 3 项目）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_v03_lab_output_contract():
    path = ROOT / "outputs" / "v03" / "ch01.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["chapter"] == "3.1" and data["lab"] == "moe"
    assert data["seed"] == 42
    assert data["runtime_sec"] > 0 and data["runtime_sec"] < 480
    assert data["assertions"] and all(a["passed"] for a in data["assertions"])
    assert data["figures"]
    for rel in data["figures"]:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 1000
    assert json.loads(json.dumps(data, ensure_ascii=False)) == data


def test_b14_v03_outputs_required_fields():
    data = json.loads((ROOT / "outputs" / "v03" / "ch01.json").read_text(encoding="utf-8"))
    m = data["metrics"]
    for key in ("experts_used", "entropy", "capacity_overflow", "active_params", "total_params", "scan", "balanced_vs_unbalanced"):
        assert key in m
    assert len(m["scan"]) == 4
    assert len(m["experts_used"]) == len(m["entropy"]) == len(m["capacity_overflow"]) == 4
    assert all(all(k in row for k in ("experts_used", "entropy", "capacity_overflow", "active_params", "total_params")) for row in m["scan"])
    assert m["total_params"] == [393728, 393728, 787456, 787456]
    assert m["active_params"] == [98816, 197120, 99328, 197632]
    assert all(r["kept_assignments"] + r["capacity_overflow"] == 8 * 32 * r["top_k"] for r in m["scan"])
    c = m["balanced_vs_unbalanced"]
    assert c["balanced"]["mean_entropy"] > c["unbalanced"]["mean_entropy"] + 0.02
    assert c["balanced"]["mean_utilization_std"] < c["unbalanced"]["mean_utilization_std"]
    assert len(data["assertions"]) == 6 and all(a["passed"] for a in data["assertions"])


# ---------------- B1.5 / B1.6：3.2–3.6 合约 ----------------
@pytest.mark.parametrize("ch", ["ch01", "ch02", "ch03", "ch04", "ch05", "ch06"])
def test_v03_all_lab_outputs_contract(ch):
    data = json.loads((ROOT / "outputs" / "v03" / f"{ch}.json").read_text(encoding="utf-8"))
    assert data["chapter"] == f"3.{int(ch[2:])}" and isinstance(data["lab"], str) and data["lab"]
    assert data["seed"] == 42
    assert 0 < data["runtime_sec"] < 480
    assert data["assertions"] and all(a["passed"] for a in data["assertions"])
    assert data["figures"]
    for rel in data["figures"]:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 1000
    assert json.loads(json.dumps(data, ensure_ascii=False)) == data


def test_b15_32_attention_variants_metrics():
    data = json.loads((ROOT / "outputs" / "v03" / "ch02.json").read_text(encoding="utf-8"))
    m = data["metrics"]
    assert m["headline_scheme"] == "MLA-r64"
    assert m["mha_kv_bytes"] == 262144
    assert m["kv_compression_ratio"] == pytest.approx(0.25)
    assert m["gqa_kv_bytes"] == {"GQA-g4": 131072, "GQA-g2": 65536, "MQA": 32768}
    assert m["gqa_kv_compression_ratio"] == pytest.approx({"GQA-g4": 0.5, "GQA-g2": 0.25, "MQA": 0.125})
    assert m["gqa_cosine_to_mha"]["GQA-g4"] > m["gqa_cosine_to_mha"]["GQA-g2"] > m["gqa_cosine_to_mha"]["MQA"]
    assert all(v < 0.6 for v in m["gqa_cosine_to_mha"].values())  # 未训练分组平均，不能期待高余弦
    scan = m["mla_rank_scan"]
    assert [r["kv_rank"] for r in scan] == [8, 16, 32, 64, 128]
    assert [r["kv_bytes"] for r in scan] == [8192, 16384, 32768, 65536, 131072]
    assert all(scan[i]["kv_bytes"] < scan[i + 1]["kv_bytes"] for i in range(4))
    assert scan[-1]["cosine_to_mha"] == pytest.approx(1.0, abs=1e-5)
    assert scan[0]["cosine_to_mha"] < scan[2]["cosine_to_mha"] < scan[3]["cosine_to_mha"]
    assert m["kv_bytes"] == 65536 and m["cosine_to_mha"] == pytest.approx(0.8435965776)
    assert all(r["cosine_to_mha"] <= 1.0 + 1e-6 for r in scan)


def test_b15_33_flash_attention_io_metrics():
    data = json.loads((ROOT / "outputs" / "v03" / "ch03.json").read_text(encoding="utf-8"))
    m = data["metrics"]
    assert m["headline_tile"] == 16
    assert m["max_abs_err"] < 1e-5 and m["cosine"] == pytest.approx(1.0, abs=1e-5)
    assert m["online_vs_two_pass_max_abs_diff"] < 1e-5
    assert m["global_reference"]["attn_row_sum_max_abs_dev"] < 1e-5
    assert m["io_bytes_naive"] == 655360 and m["io_bytes_tiled"] == 327680
    assert m["io_reduction_ratio"] == pytest.approx(2.0)
    scan = m["tile_scan"]
    assert [r["tile"] for r in scan] == [4, 8, 16, 32, 64]
    assert all(scan[i]["io_bytes_tiled"] > scan[i + 1]["io_bytes_tiled"] for i in range(4))
    assert scan[0]["io_reduction_ratio"] < 1.0  # tile=4 时 K/V 重读反超朴素 score 往返
    assert scan[2]["io_bytes_tiled"] == m["io_bytes_tiled"]
    assert all(r["online"]["finite"] and r["two_pass"]["finite"] for r in scan)
    assert all(r["online"]["max_abs_err"] < 1e-5 for r in scan)
    # 每个 tile 的 tiled IO 都必须符合 count_io 闭式
    for r in scan:
        q = 64 * 8 * 16 * 4
        assert r["io_bytes_tiled"] == q + r["n_tiles"] * (2 * q) + q
        assert r["io_bytes_naive"] == 4 * q + 4 * 8 * 64 * 64 * 4


def test_b15_34_quantization_and_gptq_metrics():
    data = json.loads((ROOT / "outputs" / "v03" / "ch04.json").read_text(encoding="utf-8"))
    m = data["metrics"]
    assert m["bits"] == 4 and m["group_size"] == 64 and m["bytes_ratio"] == pytest.approx(0.25)
    assert m["mse"] == pytest.approx(0.0116183506, rel=1e-4)
    assert m["cosine"] == pytest.approx(0.99429816, rel=1e-4)
    assert m["gptq_residual_mse"] == pytest.approx(1.583015919, rel=1e-5)
    assert m["naive_residual_mse"] == pytest.approx(44.82523346, rel=1e-5)
    assert m["gptq_residual_cosine"] == pytest.approx(0.99979317, rel=1e-5)
    # 顶层 weight MSE 与 structured calibration 对齐（B1.6 修正后的口径）
    g = m["gptq"]
    assert m["gptq_weight_mse"] == pytest.approx(g["structured_calibration"]["gptq_weight_mse"])
    assert m["naive_weight_mse"] == pytest.approx(g["structured_calibration"]["naive_weight_mse"])
    assert m["gptq_weight_mse"] == pytest.approx(0.0170913860, rel=1e-4)
    assert g["calibration_definition"]["random"].endswith("[256,256], seed=42")
    assert g["structured_calibration"]["gptq_output_mse"] < g["random_calibration"]["gptq_output_mse"]
    assert g["structured_calibration"]["gptq_output_mse"] < g["structured_calibration"]["naive_output_mse"]
    assert m["int8"]["bytes_ratio"] == pytest.approx(0.5)
    assert m["int8"]["mse"] < m["mse"] and m["int8"]["cosine"] > m["cosine"]
    assert len(m["scan"]) == 10
    expected_scan = {(8, 256, True), (8, 256, False)} | {
        (4, gs, s) for gs in (32, 64, 128, 256) for s in (True, False)
    }
    assert {(r["bits"], r["group_size"], r["sym"]) for r in m["scan"]} == expected_scan


def test_b16_35_distill_prune_metrics():
    data = json.loads((ROOT / "outputs" / "v03" / "ch05.json").read_text(encoding="utf-8"))
    m = data["metrics"]
    assert m["teacher_loss"] < m["student_loss"]
    assert m["distill_loss"] < m["student_loss"]
    assert m["distill_loss"] < m["teacher_loss"] + 0.002  # 未蒸馏学生为 0.1358；蒸馏学生 0.1142
    assert m["loss_before_prune"] == pytest.approx(m["distill_loss"])
    assert m["loss_after_prune"] > m["loss_before_prune"]
    assert m["loss_after_prune"] > m["recovered_loss"] > m["loss_before_prune"] - 1e-9
    assert m["params_before"] == 11360 and m["params_after"] == 8800
    assert m["pruned_ratio"] == pytest.approx(1.0 - 8800 / 11360)
    assert m["teacher_params"] == 84288 and m["student_params"] == 11360
    assert m["head_prune"]["heads_before"] == 4 and m["head_prune"]["heads_after"] == 3
    assert m["head_prune"]["layers"][0]["kept_heads"] == [1, 2, 3]
    assert m["ffn_prune"]["channels_before"] == 64 and m["ffn_prune"]["channels_after"] == 48
    assert len(m["ffn_prune"]["layers"][0]["kept_channels"]) == 48
    for key in ("teacher", "supervised_student", "distilled_student", "recovered_student"):
        assert len(m["curves"][key]) >= 3
        assert all("step" in r and "val_ce" in r for r in m["curves"][key])
    assert m["curves"]["teacher"][-1]["val_ce"] == pytest.approx(m["teacher_loss"], rel=1e-5)
    assert m["curves"]["distilled_student"][-1]["val_ce"] == pytest.approx(m["distill_loss"], rel=1e-5)


def test_b16_36_roofline_metrics_and_consistency():
    data = json.loads((ROOT / "outputs" / "v03" / "ch06.json").read_text(encoding="utf-8"))
    m, hw = data["metrics"], data["hardware"]
    assert hw["peak_flops"] == pytest.approx(hw["peak_tflops"] * 1e12)
    assert hw["bw_bytes_per_s"] == pytest.approx(hw["bw_gbps_peak"] * 1e9)
    assert hw["peak_flops"] / hw["bw_bytes_per_s"] == pytest.approx(m["ridge_point"])
    assert hw["measured_matmul_mfu_median_over_peak"] == pytest.approx(hw["median_tflops"] / hw["peak_tflops"])
    assert 0.0 < hw["median_tflops"] < hw["peak_tflops"]
    assert m["headline_train"] == {"batch": 8, "seq_len": 512}
    assert m["ai"] == pytest.approx(1338.33863, rel=1e-4)
    assert m["bound"] == "compute" and m["mfu"] == pytest.approx(1.0)
    # 训练时间由当前冻结标定决定（重跑会随共享主机噪声变化），按同次 JSON 的 peak/BW 重算
    assert m["est_time_s"] == pytest.approx(max(3619065692160.0 / hw["peak_flops"], 2704147968.0 / hw["bw_bytes_per_s"]), rel=1e-6)
    assert m["mem_weights"] == 275645952 and m["mem_activations"] == 2428502016
    tr = m["training_configs"]
    assert [(r["batch"], r["seq_len"]) for r in tr] == [(1, 128), (1, 1024), (8, 512), (32, 1024), (64, 1024)]
    assert all(r["bound"] == "compute" and r["ai"] > m["ridge_point"] for r in tr)
    assert all(r["ai"] == pytest.approx(r["train_flops"] / r["bytes_moved"]) for r in tr)
    assert all(r["est_time_s"] == pytest.approx(max(r["compute_time_s"], r["memory_time_s"])) for r in tr)
    assert all(r["mem_weights_bytes"] == m["mem_weights"] for r in tr)
    headline = next(r for r in tr if (r["batch"], r["seq_len"]) == (8, 512))
    assert headline["train_flops"] == pytest.approx(3619065692160.0)
    assert headline["est_time_s"] == pytest.approx(m["est_time_s"])
    ds = m["decode_sweep"]
    assert [r["batch"] for r in ds] == [1, 2, 4, 8, 16, 32, 64, 128]
    assert all(r["context_len"] == 64 for r in ds)
    assert all(r["ai"] == pytest.approx(r["decode_flops"] / r["bytes_moved"]) for r in ds)
    assert all(ds[i]["ai"] < ds[i + 1]["ai"] for i in range(len(ds) - 1))
    # decode 穿越点由共享主机标定的 ridge 决定；按同一份 JSON 动态核对两侧，不硬编码批次
    expected_bounds = ["memory" if r["ai"] < m["ridge_point"] else "compute" for r in ds]
    assert [r["bound"] for r in ds] == expected_bounds
    compute_batches = [r["batch"] for r in ds if r["bound"] == "compute"]
    assert compute_batches and compute_batches[-1] == 128
    memory_rows = [r for r in ds if r["bound"] == "memory"]
    compute_rows = [r for r in ds if r["bound"] == "compute"]
    assert memory_rows and compute_rows
    for r in memory_rows:
        assert r["mfu"] == pytest.approx(r["ai"] / m["ridge_point"], rel=1e-6)
    for r in compute_rows:
        assert r["mfu"] == pytest.approx(1.0)
    # 本次冻结标定下穿越落在 B4→B8；若标定变化，正文与报告需同步
    assert compute_batches[0] == 8
    assert ds[0]["mem_kv_bytes"] == 2359296 and ds[-1]["mem_kv_bytes"] == 301989888
    for r in ds:
        assert r["mem_weights_bytes"] == m["mem_weights"]
        assert r["bytes_moved"] == r["mem_weights_bytes"] + r["mem_kv_bytes"]
        assert r["decode_flops"] == pytest.approx(2 * data["config"]["params"] * r["batch"])
