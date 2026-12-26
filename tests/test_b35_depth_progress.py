"""B35 深度扩写进度：六篇短章（8.1、1.3 样章与 1.1/1.2/1.4/1.5）达到 8000 中文字符，结构、读数与锚点保留。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = [
    ("docs/samples/v08_ch01_eval_validity_frontier_gate.md", "outputs/v08/ch01.json", "labs.v08.ch01_audit", 3),
    ("docs/samples/v01_ch03_attention.md", "outputs/v01/ch03.json", "labs.v01.ch03_attention", 2),
    ("docs/volumes/v01/ch01.md", "outputs/v01/ch01.json", "labs.v01.ch01_ngram", 2),
    ("docs/volumes/v01/ch02.md", "outputs/v01/ch02.json", "labs.v01.ch02_bpe", 2),
    ("docs/volumes/v01/ch04.md", "outputs/v01/ch04.json", "labs.v01.ch04_rope", 2),
    ("docs/volumes/v01/ch05.md", "outputs/v01/ch05.json", "labs.v01.ch05_block", 2),
]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def test_b35_six_chapters_are_deep_enough():
    for rel, out, lab, n_anchors in EXPANDED:
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert t.count("\n## ") == 10, (rel, t.count("\n## "))
        assert "## 核心公式与推导" in t and "## 习题" in t
        assert "**输出文件**：" in t and "**图表**：" in t
        assert f"`{out}`" in t, (rel, out)
        assert f"python -m {lab}" in t, (rel, lab)
        assert "### 实测读数与断言" in t, rel
        assert "### 前沿锚点（" in t, rel
        assert f"\n{n_anchors}. **`" in t, (rel, n_anchors)
        assert re.search(r"^1\. ★", t, re.M), rel
        assert re.search(r"^10\. ★", t, re.M), rel
        assert t.count("**详解**：") == 10, rel
        assert "v2.3 正式正文" in t or "v2.3 修订正文" in t or "v2.3 正文样章" in t, rel


def test_b35_outputs_and_specific_metrics_match_handwritten_claims():
    out = json.loads((ROOT / "outputs/v08/ch01.json").read_text(encoding="utf-8"))
    assert abs(out["metrics"]["mean_overlap_8"] - 0.0782051282051282) < 1e-12
    assert abs(out["metrics"]["mean_overlap_13"] - 0.06666666666666667) < 1e-12
    assert out["metrics"]["flagged_count_by_n"]["n=8"] == 8
    assert out["metrics"]["flagged_count_by_n"]["n=13"] == 8
    assert out["metrics"]["group_means"]["clean"]["mean_overlap_8"] == 0.0

    ch03 = json.loads((ROOT / "outputs/v01/ch03.json").read_text(encoding="utf-8"))
    assert ch03["metrics"]["gradcheck_passed"] is True
    assert ch03["metrics"]["causal_upper_weights_max"] == 0.0
    assert abs(ch03["metrics"]["weights_row_sum_max_error"]) < 1e-5

    ch01 = json.loads((ROOT / "outputs/v01/ch01.json").read_text(encoding="utf-8"))
    m1 = ch01["metrics"]
    assert m1["corpus"]["n_train_chars"] == 9798 and m1["corpus"]["n_valid_chars"] == 2415
    assert abs(m1["ngram"]["4"]["valid_ppl_additive"] - 1.9479757099093813) < 1e-12
    assert m1["neural_lm"]["params"] == 5161
    assert abs(m1["size_curve"]["valid_ppl_additive"]["3"][-1] - 2.1307883243270203) < 1e-12

    ch02 = json.loads((ROOT / "outputs/v01/ch02.json").read_text(encoding="utf-8"))
    scan = ch02["metrics"]["scan"]
    assert [s["actual_vocab"] for s in scan] == [300, 500, 607, 607]
    assert [s["valid_token_count"] for s in scan] == [675, 160, 103, 103]
    assert scan[-1]["embedding_params_d128"] == 77696
    assert ch02["metrics"]["char_baseline"]["rare_oov_rate"] == 0.5555555555555556

    ch04 = json.loads((ROOT / "outputs/v01/ch04.json").read_text(encoding="utf-8"))
    m4 = ch04["metrics"]
    assert m4["rope_relative_max_abs_error"] < 1e-10
    assert m4["rope_norm_max_abs_error"] == 0.0
    assert m4["extrapolation"]["learned"]["beyond_train"]["accuracy"] == 0.0
    assert m4["extrapolation"]["rope"]["beyond_train"]["accuracy"] == 1.0

    ch05 = json.loads((ROOT / "outputs/v01/ch05.json").read_text(encoding="utf-8"))
    m5 = ch05["metrics"]
    assert m5["parameters"]["actual_total"] == 1177728
    assert m5["parameters"]["formula_param_count"] == 1176704
    assert m5["activation_memory"]["actual_saved_bytes"] == 8136192
    assert m5["activation_memory"]["unique_saved_tensors"] == 94
    assert abs(m5["activation_memory"]["estimate_over_actual"] - 0.8538166257630105) < 1e-12
    assert m5["pre_post_ln"]["gradient_norm_ratio_pre_over_post"] > 1e7
    assert all(abs(v - 1.0) < 0.1 for v in m5["pre_post_ln"]["post_ln_layer_output_std"])

    for rel, out_rel, _, _ in EXPANDED:
        data = json.loads((ROOT / out_rel).read_text(encoding="utf-8"))
        assert len(data["assertions"]) >= 5 and all(a["passed"] for a in data["assertions"]), out_rel
        body = (ROOT / rel).read_text(encoding="utf-8")
        assert f"`{data['runtime_sec']:.3f}` 秒" in body, (rel, data["runtime_sec"])