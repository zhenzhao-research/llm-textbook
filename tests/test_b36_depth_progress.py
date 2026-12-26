"""B36 深度扩写进度：六篇短章（1.6、1.7、2.1、2.2、2.3、3.1）达到 8000 中文字符，结构与 Lab 读数一致。"""
import json
import re
from pathlib import Path

from llmbook.data.dedup import jaccard, shingles

ROOT = Path(__file__).resolve().parents[1]

EXPANDED = [
    ("docs/volumes/v01/ch06.md", "outputs/v01/ch06.json", "labs.v01.ch06_train_gpt"),
    ("docs/volumes/v01/ch07.md", "outputs/v01/ch07.json", "labs.v01.ch07_decoding"),
    ("docs/volumes/v02/ch01.md", "outputs/v02/ch01.json", "labs.v02.ch01_profile"),
    ("docs/volumes/v02/ch02.md", "outputs/v02/ch02.json", "labs.v02.ch02_dedup"),
    ("docs/volumes/v02/ch03.md", "outputs/v02/ch03.json", "labs.v02.ch03_mix"),
    ("docs/volumes/v03/ch01.md", "outputs/v03/ch01.json", "labs.v03.ch01_moe"),
]

H2 = [
    "定位与先修", "学习目标", "知识点清单", "核心公式与推导", "Lab 规格",
    "常见误区", "习题", "论文地图（v2.3）", "章末验收", "衔接",
]


def cjk(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_b36_six_chapters_are_deep_enough_and_well_formed():
    for rel, out, lab in EXPANDED:
        t = (ROOT / rel).read_text(encoding="utf-8")
        assert cjk(t) >= 8000, (rel, cjk(t))
        assert t.count("\n## ") == 10, (rel, t.count("\n## "))
        for h in H2:
            assert f"\n## {h}\n" in t, (rel, h)
        assert "v2.3 正式正文" in t, rel
        assert "**输出文件**：" in t and "**图表**：" in t
        assert f"`{out}`" in t, (rel, out)
        assert f"python -m {lab}" in t, (rel, lab)
        assert "### 实测读数与断言" in t, rel
        assert "前沿锚点（2 条，2026-12-25 核验）" in t, rel
        assert "\n  1. **`" in t and "\n  2. **`" in t, rel
        assert re.search(r"^1\. ★", t, re.M), rel
        assert re.search(r"^10\. ★", t, re.M), rel
        assert t.count("**详解**：") == 10, (rel, t.count("**详解**："))
        data = load(out)
        assert len(data["assertions"]) >= 5 and all(a["passed"] for a in data["assertions"]), out
        assert f"runtime_sec={data['runtime_sec']:.3f}" in t, (rel, data["runtime_sec"])


def test_b36_ch06_and_ch07_readings_match_current_json():
    ch06 = load("outputs/v01/ch06.json")["metrics"]
    assert ch06["model"]["n_params"] == 1149440
    assert ch06["model"]["param_count_formula"] == 1148416
    assert sum(ch06["model"]["param_breakdown"].values()) == 1149440
    tr = ch06["training"]
    assert tr["tokens_seen"] == 163840
    assert tr["final_train_loss"] == 1.2256126344203948
    assert tr["final_valid_loss"] == 1.682435671488444
    assert tr["final_valid_ppl"] == 5.378640631318652
    assert tr["monitor"][4]["step"] == 80 and tr["monitor"][4]["valid_loss"] == 1.5989923477172852
    assert tr["tokens_per_sec"] == 9281.406815587869
    assert ch06["reproducibility"]["checkpoint_reload_eval_abs_diff"] == 0.0
    assert ch06["reproducibility"]["same_seed_20step_rerun_abs_diff"] == 0.0
    body06 = (ROOT / "docs/volumes/v01/ch06.md").read_text(encoding="utf-8")
    assert "1.6824" in body06 and "1.2256" in body06 and "5.3786" in body06 and "9,281.41" in body06

    ch07 = load("outputs/v01/ch07.json")["metrics"]
    agg = {a["strategy"]: a for a in ch07["aggregated"]}
    assert agg["greedy"]["avg_new_tokens"] == 3.0
    assert agg["beam"]["avg_new_tokens"] == 3.0 and agg["beam"]["avg_forward_calls"] == 9.0
    assert agg["greedy"]["avg_forward_calls"] == 3.0
    assert abs(agg["greedy"]["mean_logprob_mean"] + 0.2671645798206252) < 1e-12
    assert agg["temperature_1.3"]["unique_continuations"] == 5
    assert abs(agg["temperature_1.3"]["cross_sample_distinct_2"] - 0.2711864406779661) < 1e-12
    assert agg["top_k_8"]["avg_new_tokens"] == 2.9
    assert abs(agg["top_k_8"]["mean_logprob_mean"] + 0.43646217395192555) < 1e-12
    assert abs(agg["top_p_0.9"]["cross_sample_distinct_2"] - 0.25862068965517243) < 1e-12
    assert abs(agg["greedy_no_eos"]["repeat_3gram_rate_mean"] - 0.48391812865497075) < 1e-12
    assert agg["greedy_no_eos"]["distinct_1_mean"] == 0.41547619047619044
    assert agg["greedy_no_eos"]["distinct_2_mean"] == 0.4631578947368421
    assert agg["greedy_no_eos"]["eos_rate"] == 0.5
    assert agg["greedy_rep_1.2_no_eos"]["repeat_3gram_rate_mean"] == 0.0
    assert agg["greedy_rep_1.2_no_eos"]["distinct_1_mean"] == 0.8571428571428571
    assert agg["greedy_rep_1.2_no_eos"]["distinct_2_mean"] == 0.95
    assert abs(agg["greedy_rep_1.2_no_eos"]["mean_logprob_mean"] + 1.0230352192799423) < 1e-12
    assert ch07["repetition_penalty_probe"]["repeat_3gram_penalty_1.2"] == 0.0
    body07 = (ROOT / "docs/volumes/v01/ch07.md").read_text(encoding="utf-8")
    assert "-0.267165" in body07 and "0.483918" in body07 and "9.0" in body07


def test_b36_v02_readings_and_funnel_claim_match_json():
    ch01 = load("outputs/v02/ch01.json")["metrics"]
    assert ch01["n_docs"] == 2000 and ch01["token_total"] == 124454
    assert (ch01["len_min"], ch01["len_p25"], ch01["len_p50"], ch01["len_p75"], ch01["len_max"]) == (54, 57.0, 60.0, 68.0, 106)
    assert ch01["domain_doc_counts"] == {"story": 800, "code": 500, "dialogue": 400, "encyclopedia": 300}
    assert ch01["domain_token_counts"] == {"story": 45417, "code": 29629, "dialogue": 29130, "encyclopedia": 20278}
    assert ch01["lang_share"]["zh"] == 0.056125 and ch01["lang_doc_share"]["zh"] == 0.0455
    assert ch01["data_card"]["name"] == "llmbook synthetic 4-domain corpus v1"

    ch02 = load("outputs/v02/ch02.json")["metrics"]
    assert ch02["removed_rules"] == {"high_symbol_ratio": 20, "too_short": 20, "repeated_lines": 20}
    assert (ch02["n_after_heuristic"], ch02["n_after_dedup"], ch02["n_removed_by_dedup"], ch02["dup_groups"]) == (1400, 1320, 80, 76)
    assert ch02["near_dup_jaccard"]["min"] == 0.951048951048951
    assert ch02["near_dup_jaccard"]["max"] == 0.9796511627906976
    assert ch02["pii_hits"] == {"email": 30, "phone": 30, "id": 30}
    assert ch02["contam_flags"]["bench_items_covered"] == 20 and ch02["contam_flags"]["injected_flagged"] == 20
    assert (ch02["token_before"], ch02["token_after_pii_mask"], ch02["token_after_heuristic"], ch02["token_after_dedup"]) == (90405, 90465, 87825, 82881)
    a, b = "the quiet harbor", "the quiet harbor market"
    assert len(a) == 16 and len(b) == 23
    assert len(shingles(a)) == 12 and len(shingles(b)) == 19
    assert len(shingles(a) & shingles(b)) == 12 and len(shingles(a) | shingles(b)) == 19
    assert abs(jaccard(a, b) - 12 / 19) < 1e-15
    body02 = (ROOT / "docs/volumes/v02/ch02.md").read_text(encoding="utf-8")
    assert "12/19" in body02 and "0.6315789" in body02

    ch03 = load("outputs/v02/ch03.json")
    runs = {r["name"]: r for r in ch03["metrics"]["runs"]}
    assert set(runs) == {"uniform", "story_heavy", "code_heavy", "dialogue_heavy"}
    u = runs["uniform"]
    assert u["allocated_docs"] == {"story": 150, "code": 150, "dialogue": 150, "encyclopedia": 150}
    assert u["stream_tokens"] == 113133
    assert abs(u["actual_token_share"]["encyclopedia"] - 0.32213412532152425) < 1e-12
    assert abs(u["val_loss"] - 4.087795412438547) < 1e-4
    assert abs(u["per_domain_loss"]["code"] - 3.8695580366427307) < 1e-4
    assert round(runs["dialogue_heavy"]["val_loss"], 4) == 3.9286
    assert round(runs["code_heavy"]["per_domain_loss"]["code"], 4) == 3.4467
    assert round(ch03["metrics"]["validation_total_drop"]["dialogue_heavy"], 4) == 2.1025
    assert len(ch03["assertions"]) == 6 and all(a["passed"] for a in ch03["assertions"])


def test_b36_v03_moe_scan_and_balance_readings_match_json():
    m = load("outputs/v03/ch01.json")["metrics"]
    scan = {(s["num_experts"], s["top_k"]): s for s in m["scan"]}
    assert set(scan) == {(4, 1), (4, 2), (8, 1), (8, 2)}
    assert (scan[(8, 2)]["experts_used"], scan[(8, 2)]["capacity_overflow"], scan[(8, 2)]["overflow_tokens"]) == (4, 256, 128)
    assert abs(scan[(8, 2)]["entropy"] - 0.6666666685) < 1e-6
    assert abs(scan[(8, 2)]["router_entropy_normalized"] - 0.9562747) < 1e-6
    assert (scan[(4, 2)]["active_params"], scan[(4, 2)]["total_params"]) == (197120, 393728)
    assert (scan[(8, 2)]["active_params"], scan[(8, 2)]["total_params"]) == (197632, 787456)
    assert scan[(4, 2)]["capacity"] == 128 and scan[(8, 2)]["capacity"] == 64
    bvu = m["balanced_vs_unbalanced"]
    unb = bvu["unbalanced"]
    bal = bvu["balanced"]
    assert abs(unb["mean_utilization_std"] - 0.0804021923348108) < 1e-12
    assert abs(bal["mean_utilization_std"] - 0.002489755621871477) < 1e-12
    assert abs(bal["reconstruction_mse"] - 0.00024194862635340542) < 1e-6
    assert abs(unb["reconstruction_mse"] - 6.189360283315182e-05) < 1e-8
    cc = m["component_checks"]
    assert abs(cc["route_weight_row_sum_max_abs_dev"] - 1.1920928955078125e-07) < 1e-15
    assert cc["route_matches_softmax_over_selected_topk_max_abs_diff"] == 0.0
    assert abs(cc["route_vs_full_softmax_max_abs_diff"] - 0.1262379139661789) < 1e-12
    assert cc["capacity_mask_total_accepted"] == cc["capacity_mask_expected_total"] == 12
    assert cc["uniform_load_balance_loss"] == 1.0 and cc["collapsed_load_balance_loss"] == 4.0
    assert len(load("outputs/v03/ch01.json")["assertions"]) == 6