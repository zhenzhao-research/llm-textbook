"""B34 深度扩写进度：卷 0 六章（含样章 0.1）达到 8000 中文字符，结构、实测读数与前沿锚点保留。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = "docs/samples/v00_ch01_linear_algebra_frontier_gate.md"
VOLUME = [f"docs/volumes/v00/ch0{i}.md" for i in range(2, 7)]
EXPANDED = [SAMPLE] + VOLUME
LABS = [
    "labs.v00.ch01_lowrank",
    "labs.v00.ch02_prob",
    "labs.v00.ch03_optim",
    "labs.v00.ch04_numerics",
    "labs.v00.ch05_ml_basics",
    "labs.v00.ch06_mlp",
]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_volume0_expanded_chapters_are_deep_enough():
    for i, rel in enumerate(EXPANDED, start=1):
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert "## 核心公式与推导" in t and "## 习题" in t
        assert "**输出文件**：" in t and "**图表**：" in t
        assert re.search(rf"`outputs/v00/ch0{i}[^`]*\.json`", t), rel
        assert f"python -m {LABS[i - 1]}" in t, rel
        assert t.count("\n## ") == 10, (rel, t.count("\n## "))
        assert re.search(r"^1\. ★", t, re.M), rel
        assert re.search(r"^10\. ★", t, re.M), rel
        assert t.count("**详解**：") == 10, rel
        if i == 1:
            assert "v2.3 正文样章（B1.0 补 Lab；B34 扩写）" in t, rel
            assert "**前沿锚点**：0 条。本卷无强近作章：0.1" in t, rel
            assert "### 前沿锚点（2 条" not in t, rel
        else:
            assert "v2.3 修订正文（B30）" in t, rel
            assert "### 实测读数与断言" in t, rel
            assert "### 前沿锚点（2 条" in t, rel


def test_v00_outputs_and_specific_metrics_match_handwritten_claims():
    ch01 = json.loads((ROOT / "outputs/v00/ch01.json").read_text(encoding="utf-8"))
    assert ch01["metrics"]["ranks"] == [1, 4, 16, 32]
    assert ch01["metrics"]["relative_errors"][0] == 0.9162178390070913
    assert ch01["metrics"]["relative_errors"][2] == 0.07470151395507403
    assert ch01["metrics"]["noise_floor_median"] == 0.04449538463877557

    ch02 = json.loads((ROOT / "outputs/v00/ch02.json").read_text(encoding="utf-8"))
    assert abs(ch02["metrics"]["ce_pq"] - (ch02["metrics"]["entropy_p"] + ch02["metrics"]["kl_pq"])) < 1e-9
    assert abs(ch02["metrics"]["kl_pq"] - ch02["metrics"]["kl_qp"]) > 0.05
    assert ch02["metrics"]["hand_3d"]["kl"] == 0.4054651081071644

    ch03 = json.loads((ROOT / "outputs/v00/ch03.json").read_text(encoding="utf-8"))
    assert ch03["metrics"]["runs"]["SGD"]["final_loss"] == 4.390601946124014e-06
    assert ch03["metrics"]["runs"]["AdamW"]["final_loss"] == 5.52270538223663e-09
    assert ch03["metrics"]["n_steps"] == 200

    ch04 = json.loads((ROOT / "outputs/v00/ch04.json").read_text(encoding="utf-8"))
    m4 = ch04["metrics"]
    assert m4["naive_overflow"] is True
    assert m4["param_count"] == 1060372
    assert m4["flops"] == 271056896.0
    assert abs(m4["arithmetic_intensity"] - m4["flops"] / m4["bytes_moved_estimate"]) < 1e-9
    assert m4["total_training_bytes"] == 18014528.0

    ch05 = json.loads((ROOT / "outputs/v00/ch05.json").read_text(encoding="utf-8"))
    m5 = ch05["metrics"]
    assert m5["degree"] == 1e-05 and m5["ridge_lambda"] == 1e-05
    assert m5["n_train"]["degree"] == 15 and m5["n_train"]["ridge"] == 0.001
    assert m5["bias2_squared_term"] == m5["bias"] == m5["bias_variance"]["bias2"]
    assert m5["bias_variance"]["decomp_gap"] < 1e-15

    ch06 = json.loads((ROOT / "outputs/v00/ch06.json").read_text(encoding="utf-8"))
    m6 = ch06["metrics"]
    assert m6["sizes"] == [2, 32, 32, 3] and m6["n_params"] == 1251
    assert m6["n_steps"] == 300 and m6["train_acc"] == 1.0 and m6["test_acc"] == 1.0
    assert m6["max_grad_diff"] < 1e-15 and m6["max_loss_diff"] < 1e-15
    assert all(v == m6["max_grad_diff"] for v in m6["per_layer_grad_diff"].values())
    assert len(m6["losses"]) == 20 and len(m6["acc_curve"]) == 20
    assert m6["acc_curve"][0] == 0.6666666666666666 and m6["acc_curve"][-1] == 1.0

    for i, rel in enumerate(EXPANDED, start=1):
        data = json.loads((ROOT / f"outputs/v00/ch0{i}.json").read_text(encoding="utf-8"))
        assert len(data["assertions"]) >= 4 and all(a["passed"] for a in data["assertions"]), i
        body = (ROOT / rel).read_text(encoding="utf-8")
        assert f"`{data['runtime_sec']}` 秒" in body or f"`{data['runtime_sec']:.3f}` 秒" in body, (rel, data["runtime_sec"])