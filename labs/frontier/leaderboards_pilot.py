"""CODS 榜单预测效度试点 前沿锚点 Lab：6.6 `patel2026leaderboards` 的排行榜预测效度 CPU 机制试点。

运行：python -m labs.frontier.leaderboards_pilot
输出：outputs/vApp/leaderboards_pilot.json

数据：`data/open/cods2025_leaderboard/`——从 CODS 2025 AssetOpsBench Challenge 回顾论文
（arXiv:2605.08518，CC BY 4.0）Table 3/4/13 与 Appendix F.4 摘录的 11 队终榜、两轨汇总与
评分口径表，以及 IBM/AssetOpsBench 仓库（commit 2d66c753…，Apache-2.0）
`benchmark/experiments/generate_leaderboard.py` 中的两轨 top-8 匿名公开/隐藏分数；
`submission_log_summary.csv` 是 300 行提交日志的无用户名汇总（源日志不入库）。

机制（全部只读本地 CSV，不联网、不需要 LLM）：
1. 用 `F=0.4*C_plan+0.6*C_exec` 复算 11 队终榜，检查前二差值、第三/第四差值，以及等权与
   execution 权重 α∈[0,1] 扫描下的 top-1 身份与 Kendall τ；
2. 对两轨 top-8 匿名公开/隐藏分算 Spearman/Kendall，并用 2,000 次并列内随机打破模拟看
   并列对相关系数的影响；
3. 对论文 Table 3 / F.4 报告的汇总 ρ 与 n 做 Fisher-z 95% 置信区间和按 n 的置换 p 值审计，
   记录论文内部不一致（Planning ρ 0.69 vs 0.62、最大位移 8 vs 6；Execution 9 vs 8）；
4. 复算提交日志的无用户名汇总计数。

边界：这是排行榜统计机制试点，不是比赛全量原始数据复算，没有每队完整公开/隐藏分数对；
top-8 是图示脚本的匿名选择性切片（两轨各 8，公开分各仅 4 个不同值），不能据此断言论文
全样本算错，也不能外推为 LLM Agent 能力评测。
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs/vApp/leaderboards_pilot.json"
DATA_DIR = ROOT / "data/open/cods2025_leaderboard"
SEED = 48
N_BOOT_TIE = 2000
N_PERM = 50000

SOURCE_COMMIT = "2d66c7537feccae5a4f6b05ee7112336cde1a196"
GENERATE_LEADERBOARD_SHA256 = "c185ec107dfbab1b5cd6debd296bd08be8a49eb1e997c874c54c5bd8dfae5ec5"

LOCAL_DATA_SHA256 = {
    "final_teams.csv": "f3227cd205cfd888ef5f58a181adfb28e2b65bc571d3ce2ea522b8b3843e9985",
    "top8_public_hidden.csv": "9f2be60f1ce4a9af1f8914bfcc84c414f0097c488ce3109a2210604a82ac5359",
    "reported_aggregates.csv": "e1779d0dfb22c4abb85e47371e17075989fcdacee4c826beb8cb7cf8e991918e",
    "scoring_variants.csv": "a4714c01a4e40f917e941aec651adde029476f5a6e01264818c7552e4786e574",
    "submission_log_summary.csv": "55e1f915982ebce77b201b9e836c8ca51a7588bcf663201cc6378d8142393292",
}


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


def _r(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _fisher_ci(r: float, n: int, z: float = 1.959963984540054) -> dict[str, float]:
    """Fisher-z 95% CI；r 是论文报告的样本 Spearman（此处按 Pearson-on-ranks 近似）。"""
    zr = math.atanh(r)
    se = 1.0 / math.sqrt(n - 3)
    return {
        "r": _r(r, 4), "n": int(n), "fisher_z": _r(zr, 4), "se": _r(se, 4),
        "ci_low": _r(math.tanh(zr - z * se), 4), "ci_high": _r(math.tanh(zr + z * se), 4),
    }


def _perm_pvalue(r: float, n: int, rng: np.random.Generator, n_perm: int = N_PERM) -> float:
    """按样本量 n 的秩置换零分布估双侧 p 值（无原始配对，故只依赖 n 与 |rho|）。"""
    observed = abs(float(r))
    x = np.arange(1, n + 1, dtype=float)
    xc = x - x.mean()
    sx = math.sqrt(float((xc ** 2).sum()))
    # 每行是 1..n 的一个随机排列；行内已中心化，sx 相同
    perms = np.empty((n_perm, n), dtype=float)
    for i in range(n_perm):
        perms[i] = rng.permutation(x)
    pc = perms - perms.mean(axis=1, keepdims=True)
    rhos = (pc @ xc) / (sx * np.sqrt((pc ** 2).sum(axis=1)))
    return float(np.mean(np.abs(rhos) >= observed - 1e-12))


def _tie_break_rho(
    public: np.ndarray, hidden: np.ndarray, rng: np.random.Generator, n_boot: int = N_BOOT_TIE
) -> dict[str, float]:
    """并列内随机打破（公开分与隐藏分独立）后的 Spearman 分布。"""
    vals: list[float] = []
    for _ in range(n_boot):
        pub_ranks = _rank_with_random_tie_break(public, rng)
        hid_ranks = _rank_with_random_tie_break(hidden, rng)
        vals.append(float(spearmanr(pub_ranks, hid_ranks).statistic))
    arr = np.asarray(vals)
    return {
        "mean": _r(arr.mean(), 4),
        "p05": _r(np.percentile(arr, 5), 4),
        "p95": _r(np.percentile(arr, 95), 4),
        "share_le_zero": _r(np.mean(arr <= 0), 4),
        "n_boot": n_boot,
    }


def _rank_with_random_tie_break(x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """按降序给 1..n 名；同分组内随机分配名次。"""
    ranks = np.empty(len(x), dtype=float)
    start = 0
    for v in np.unique(x)[::-1]:
        idx = np.where(x == v)[0]
        perm = rng.permutation(idx)
        ranks[perm] = np.arange(start + 1, start + len(idx) + 1, dtype=float)
        start += len(idx)
    return ranks


def _accuracy_profile(public: np.ndarray, hidden: np.ndarray) -> dict[str, Any]:
    rho = spearmanr(public, hidden)
    tau = kendalltau(public, hidden)
    return {
        "n": int(len(public)),
        "unique_public_scores": int(len(set(public.tolist()))),
        "unique_hidden_scores": int(len(set(hidden.tolist()))),
        "top_public_ties": int(np.sum(public == public.max())),
        "mean_public": _r(public.mean(), 4),
        "mean_hidden": _r(hidden.mean(), 4),
        "mean_delta_hidden_minus_public": _r(hidden.mean() - public.mean(), 4),
        "spearman_rho": _r(rho.statistic, 6),
        "spearman_p": _r(rho.pvalue, 6),
        "kendall_tau": _r(tau.statistic, 6),
        "kendall_p": _r(tau.pvalue, 6),
    }


def probe_patel2026leaderboards() -> dict[str, Any]:
    rng = np.random.default_rng(SEED)

    final = pd.read_csv(DATA_DIR / "final_teams.csv")
    top8 = pd.read_csv(DATA_DIR / "top8_public_hidden.csv")
    reported = pd.read_csv(DATA_DIR / "reported_aggregates.csv")
    variants = pd.read_csv(DATA_DIR / "scoring_variants.csv")
    sub = pd.read_csv(DATA_DIR / "submission_log_summary.csv")

    # ---------- 1. 终榜复算与 α 权重扫描 ----------
    final = final.sort_values("rank").reset_index(drop=True)
    calc_f = 0.4 * final["c_plan"].to_numpy() + 0.6 * final["c_exec"].to_numpy()
    abs_err = np.abs(calc_f - final["final_f"].to_numpy())
    order_by_rank = final["team"].tolist()
    order_by_calc = final.assign(calc_f=calc_f).sort_values("calc_f", ascending=False)["team"].tolist()
    top1 = final.loc[final["final_f"].idxmax(), "team"]
    top2 = final.sort_values("final_f", ascending=False).iloc[1]["team"]
    margin_top = float(final["final_f"].nlargest(1).iloc[0] - final["final_f"].nlargest(2).iloc[1])
    gap_34 = float(final.loc[final["rank"] == 3, "final_f"].iloc[0] - final.loc[final["rank"] == 4, "final_f"].iloc[0])

    plan = final["c_plan"].to_numpy()
    exe = final["c_exec"].to_numpy()
    official_f = final["final_f"].to_numpy()
    equal_scores = 0.5 * plan + 0.5 * exe
    equal_order = final.assign(score=equal_scores).sort_values("score", ascending=False)
    equal_top1 = equal_order.iloc[0]["team"]
    equal_top2 = equal_order.iloc[1]["team"]
    equal_margin = float(equal_order.iloc[0]["score"] - equal_order.iloc[1]["score"])
    official_variant = variants.set_index("setting").loc["official_release"]
    equal_variant = variants.set_index("setting").loc["equal_track_weights"]

    alphas = np.round(np.linspace(0.0, 1.0, 1001), 3)
    top_counts: dict[str, int] = {}
    tie_count = 0
    taus: list[float] = []
    smart_alphas: list[float] = []
    for alpha in alphas:
        s = (1.0 - alpha) * plan + alpha * exe
        best = float(s.max())
        winners = [order_by_rank[i] for i in range(len(s)) if abs(s[i] - best) <= 1e-12]
        if len(winners) > 1:
            tie_count += 1
        for w in winners:
            top_counts[w] = top_counts.get(w, 0) + 1
        if winners == [top1]:
            smart_alphas.append(float(alpha))
        taus.append(float(kendalltau(s, official_f).statistic))
    smart_share = len(smart_alphas) / len(alphas)
    # 并列时 top_counts 会把所有并列者都计 1，因此用“唯一 top-1 为官方第一”的网格数作为份额
    top_identity_share = {
        team: round(count / len(alphas), 4) for team, count in sorted(top_counts.items(), key=lambda kv: -kv[1])
    }
    weight_sensitivity = {
        "official_weights": {"planning": 0.4, "execution": 0.6},
        "official_top1": top1,
        "official_top2": top2,
        "official_margin": _r(margin_top, 4),
        "table4_official_margin": _r(float(official_variant["margin"]), 4),
        "equal_weights_top1": equal_top1,
        "equal_weights_top2": equal_top2,
        "equal_weights_margin": _r(equal_margin, 4),
        "table4_equal_weights_top1_label": str(equal_variant["top1_label"]),
        "table4_equal_weights_margin": _r(float(equal_variant["margin"]), 4),
        "alpha_grid": {"min": 0.0, "max": 1.0, "step": 0.001, "n": int(len(alphas))},
        "alpha_definition": "alpha = execution track weight; planning weight = 1 - alpha",
        "official_top1_unique_top_share": _r(smart_share, 4),
        "official_top1_alpha_min": _r(min(smart_alphas), 4) if smart_alphas else None,
        "official_top1_alpha_max": _r(max(smart_alphas), 4) if smart_alphas else None,
        "top1_identity_share": top_identity_share,
        "n_alpha_grid_with_top_tie": int(tie_count),
        "planning_only_top1_is_tie": bool(abs(plan.max() - np.sort(plan)[-2]) < 1e-9),
        "execution_only_top1": order_by_rank[int(np.argmax(exe))],
        "mean_kendall_tau_vs_official_ranking": _r(float(np.mean(taus)), 4),
        "sd_kendall_tau_vs_official_ranking": _r(float(np.std(taus)), 4),
        "note": "只扫描执行权重 α，不重算 t-match 缩放 s；与论文 F.2 的 (α,s) 全扫描不可直接比对。",
    }
    final_ranking = {
        "n_teams": int(len(final)),
        "formula": "F = 0.4*C_plan + 0.6*C_exec",
        "max_abs_final_error_vs_reported": _r(float(abs_err.max()), 6),
        "order_matches_reported_rank": order_by_rank == order_by_calc,
        "top1": top1,
        "top2": top2,
        "top1_minus_top2": _r(margin_top, 4),
        "rank3_minus_rank4": _r(gap_34, 4),
        "planning_only_top1": order_by_rank[int(np.argmax(plan))],
        "execution_only_top1": order_by_rank[int(np.argmax(exe))],
        "spearman_plan_vs_final": _r(spearmanr(plan, official_f).statistic, 4),
        "spearman_exec_vs_final": _r(spearmanr(exe, official_f).statistic, 4),
    }

    # ---------- 2. top-8 公开/隐藏分片 ----------
    top8_metrics: dict[str, Any] = {}
    for track in ("planning", "execution"):
        part = top8[top8["track"] == track].sort_values("slot")
        pub = part["public_score"].to_numpy(dtype=float)
        hid = part["hidden_score"].to_numpy(dtype=float)
        prof = _accuracy_profile(pub, hid)
        prof["tie_break_sensitivity"] = _tie_break_rho(pub, hid, rng)
        top8_metrics[track] = prof

    # ---------- 3. 论文汇总值的统计审计 ----------
    rep: dict[str, Any] = {}
    for _, row in reported.iterrows():
        track = str(row["track"])
        n = int(row["n"])
        r_t3 = float(row["rho_pub_priv_table3"])
        r_f4 = float(row["rho_pub_priv_f4"])
        rep[track] = {
            "n": n,
            "unique_public_scores": int(row["unique_public_scores"]),
            "unique_public_ratio": _r(int(row["unique_public_scores"]) / n, 4),
            "top_public_ties": int(row["top_public_ties"]),
            "top_public_tie_share": _r(int(row["top_public_ties"]) / n, 4),
            "mean_public": float(row["mean_public"]),
            "mean_private": float(row["mean_private"]),
            "mean_delta": float(row["mean_delta"]),
            "table3_rho_pub_priv": r_t3,
            "table3_rho_pub_tmatch": float(row["rho_pub_tmatch_table3"]),
            "table3_max_rank_shift": int(row["max_rank_shift_table3"]),
            "f4_rho": r_f4,
            "f4_p": float(row["p_value_f4"]),
            "f4_max_rank_shift": int(row["max_rank_shift_f4"]),
            "table3_vs_f4_rho_abs_diff": _r(abs(r_t3 - r_f4), 4),
            "table3_vs_f4_max_shift_abs_diff": int(abs(int(row["max_rank_shift_table3"]) - int(row["max_rank_shift_f4"]))),
            "table3_fisher_ci": _fisher_ci(r_t3, n),
            "f4_fisher_ci": _fisher_ci(r_f4, n),
            "table3_perm_p_two_sided": _r(_perm_pvalue(r_t3, n, rng), 6),
            "f4_perm_p_two_sided": _r(_perm_pvalue(r_f4, n, rng), 6),
            "f4_reported_p": float(row["p_value_f4"]),
        }
    reported_audit = {
        "tracks": rep,
        "paper_internal_inconsistency": {
            "planning_rho_table3_0_69_vs_f4_0_62": True,
            "planning_max_shift_table3_8_vs_f4_6": True,
            "execution_max_shift_table3_9_vs_f4_8": True,
            "policy": "两处数值均照录，不擅自合并；需要原始每队分数对才能裁决。",
        },
        "permutation_method": "按 n 生成 1..n 随机排列的 Spearman 零分布，双侧 p≈P(|rho|≥|rho_obs|)，50,000 次，seed=48；非原始配对重算。",
    }

    # ---------- 4. 提交日志汇总复算 ----------
    sub_map = dict(zip(sub["metric"], sub["value"].astype(int)))
    submission_log = {k: int(v) for k, v in sub_map.items()}
    submission_log["status_sum_equals_total"] = int(
        sub_map["status_Finished"] + sub_map["status_Failed"] + sub_map["status_Cancelled"] + sub_map["status_Submitting"]
    ) == int(sub_map["total_rows"])
    submission_log["track_sum_equals_total"] = int(
        sub_map["track_Task_Planning"] + sub_map["track_Task_Execution"] + sub_map["track_missing"]
    ) == int(sub_map["total_rows"])

    # ---------- 5. 本地数据哈希与数据卡关键词 ----------
    file_hashes = {name: _sha256(DATA_DIR / name) for name in LOCAL_DATA_SHA256}
    card_text = (DATA_DIR / "DATA_CARD.md").read_text(encoding="utf-8")
    card_keywords = [
        "arXiv:2605.08518", "CC BY 4.0", "Apache-2.0", SOURCE_COMMIT,
        GENERATE_LEADERBOARD_SHA256, "不是比赛全量原始结果", "0.69", "0.62", "不能按 slot 跨 track",
    ]
    card_checks = {
        "hashes_match": file_hashes == LOCAL_DATA_SHA256,
        "card_keywords_present": {k: (k in card_text) for k in card_keywords},
    }

    assertions = [
        _ok(
            "final_score_reconstruction_and_margin",
            float(abs_err.max()) <= 0.0005 and order_by_rank == order_by_calc
            and top1 == "Smart Maint. Crew" and top2 == "WaterLevel"
            and abs(margin_top - 0.227) < 5e-4 and abs(gap_34 - 0.001) < 5e-4,
            {"max_abs_error": _r(float(abs_err.max()), 6), "top1": top1, "top2": top2,
             "margin": _r(margin_top, 4), "gap_rank3_rank4": _r(gap_34, 4)},
        ),
        _ok(
            "track_weight_sensitivity_flips_top1",
            equal_top1 == "WaterLevel" and equal_top2 == "Smart Maint. Crew"
            and abs(equal_margin - 0.398) < 5e-4 and abs(equal_margin - float(equal_variant["margin"])) < 5e-4
            and abs(margin_top - float(official_variant["margin"])) < 5e-4
            and 0.35 <= smart_share <= 0.50
            and 0.65 <= float(np.mean(taus)) <= 0.82,
            {"equal_top1": equal_top1, "equal_margin": _r(equal_margin, 4),
             "official_top1_unique_top_share": _r(smart_share, 4),
             "official_top1_alpha_range": [weight_sensitivity["official_top1_alpha_min"],
                                           weight_sensitivity["official_top1_alpha_max"]],
             "mean_kendall_tau": _r(float(np.mean(taus)), 4)},
        ),
        _ok(
            "top8_planning_alignment_is_null_and_tie_sensitive",
            -0.20 <= top8_metrics["planning"]["spearman_rho"] <= 0.0
            and top8_metrics["planning"]["spearman_p"] > 0.50
            and top8_metrics["planning"]["unique_public_scores"] == 4
            and top8_metrics["planning"]["mean_delta_hidden_minus_public"] < -10.0
            and top8_metrics["planning"]["tie_break_sensitivity"]["p05"] < 0.0
            < top8_metrics["planning"]["tie_break_sensitivity"]["p95"],
            {k: top8_metrics["planning"][k] for k in
             ("spearman_rho", "spearman_p", "unique_public_scores",
              "mean_delta_hidden_minus_public", "tie_break_sensitivity")},
        ),
        _ok(
            "top8_execution_alignment_is_negative_in_this_slice",
            top8_metrics["execution"]["spearman_rho"] < -0.60
            and top8_metrics["execution"]["spearman_p"] < 0.05
            and top8_metrics["execution"]["unique_public_scores"] == 4
            and abs(top8_metrics["execution"]["mean_delta_hidden_minus_public"]) < 0.10
            and top8_metrics["execution"]["tie_break_sensitivity"]["p95"] < 0.0,
            {k: top8_metrics["execution"][k] for k in
             ("spearman_rho", "spearman_p", "unique_public_scores",
              "mean_delta_hidden_minus_public", "tie_break_sensitivity")},
        ),
        _ok(
            "reported_full_sample_and_top8_slice_disagree",
            rep["planning"]["table3_rho_pub_priv"] == 0.69
            and abs(rep["planning"]["f4_rho"] - 0.62) < 1e-9
            and rep["planning"]["table3_rho_pub_priv"] > 0 > top8_metrics["planning"]["spearman_rho"]
            and rep["execution"]["table3_rho_pub_priv"] == -0.13
            and rep["execution"]["table3_rho_pub_priv"] > top8_metrics["execution"]["spearman_rho"]
            and rep["execution"]["table3_fisher_ci"]["ci_low"] < 0 < rep["execution"]["table3_fisher_ci"]["ci_high"]
            and rep["planning"]["table3_fisher_ci"]["ci_high"] < 0.90
            and rep["planning"]["table3_perm_p_two_sided"] < 0.01
            and rep["execution"]["table3_perm_p_two_sided"] > 0.50,
            {"planning": {"table3_rho": rep["planning"]["table3_rho_pub_priv"],
                          "f4_rho": rep["planning"]["f4_rho"],
                          "top8_rho": top8_metrics["planning"]["spearman_rho"],
                          "table3_fisher_ci": rep["planning"]["table3_fisher_ci"]},
             "execution": {"table3_rho": rep["execution"]["table3_rho_pub_priv"],
                           "top8_rho": top8_metrics["execution"]["spearman_rho"],
                           "table3_fisher_ci": rep["execution"]["table3_fisher_ci"]}},
        ),
        _ok(
            "submission_log_aggregates_reconcile",
            sub_map["total_rows"] == 300 and sub_map["status_Finished"] == 234
            and sub_map["track_Task_Planning"] == 140 and sub_map["track_Task_Execution"] == 85
            and sub_map["track_missing"] == 75 and sub_map["unique_owners"] == 41
            and sub_map["named_teams"] == 26 and sub_map["anonymous_rows"] == 4
            and submission_log["status_sum_equals_total"] and submission_log["track_sum_equals_total"]
            and sub_map["finished_planning_unique_scores"] == 11
            and sub_map["finished_execution_unique_scores"] == 7,
            {k: int(v) for k, v in sub_map.items() if k in
             ("total_rows", "status_Finished", "track_Task_Planning", "track_Task_Execution", "track_missing",
              "unique_owners", "named_teams", "anonymous_rows", "finished_planning_unique_scores",
              "finished_execution_unique_scores")},
        ),
        _ok(
            "data_provenance_hashes_and_card",
            card_checks["hashes_match"] and all(card_checks["card_keywords_present"].values()),
            {"hashes_match": card_checks["hashes_match"],
             "missing_keywords": [k for k, v in card_checks["card_keywords_present"].items() if not v]},
        ),
    ]

    metrics = {
        "datasets": {
            "cods2025_leaderboard": {
                "path": "data/open/cods2025_leaderboard",
                "paper": "arXiv:2605.08518", "paper_license": "CC BY 4.0",
                "repo": "https://github.com/IBM/AssetOpsBench/tree/neurips_2026_codabench",
                "repo_commit": SOURCE_COMMIT, "repo_license": "Apache-2.0",
                "generate_leaderboard_sha256": GENERATE_LEADERBOARD_SHA256,
                "local_file_sha256": LOCAL_DATA_SHA256,
            }
        },
        "final_ranking": final_ranking,
        "weight_sensitivity": weight_sensitivity,
        "top8_alignment": top8_metrics,
        "reported_aggregates": reported_audit,
        "submission_log": submission_log,
        "data_card_checks": card_checks,
    }
    boundary = (
        "公开榜单切片：CODS 2025 回顾论文（arXiv:2605.08518，CC BY 4.0）Table 3/4/13 与 Appendix F.4"
        " + IBM/AssetOpsBench 仓库（commit 2d66c753…，Apache-2.0）top-8 图示数组；11 队终榜可复算，"
        "但**没有每队完整公开/隐藏分数对**，不能重算全样本 ρ 或裁决论文内部 0.69 vs 0.62 的口径冲突；"
        "top-8 是匿名、选择性截断切片（每轨公开分仅 4 个不同值），并列随机打破下 Planning ρ 的 90% 区间跨 0，"
        "说明样本名单/并列处理会改变效度读数，不等于证明论文全样本算错；本试点不是 LLM Agent 执行或能力评测。"
    )
    return {"kind": "public-domain-data-pilot", "data": ["cods2025_leaderboard"],
            "metrics": metrics, "assertions": assertions, "boundary": boundary}


PROBES = {
    "patel2026leaderboards": ("6.6", "CODS 2025 leaderboard predictive validity", probe_patel2026leaderboards),
}


def main() -> dict[str, Any]:
    import time

    t0 = time.perf_counter()
    results: dict[str, Any] = {}
    part_runtime: dict[str, float] = {}
    for anchor_id, (chapter, short, fn) in PROBES.items():
        t1 = time.perf_counter()
        res = fn()
        res["anchor_id"] = anchor_id
        res["chapter"] = chapter
        res["short"] = short
        res["runtime_sec"] = round(time.perf_counter() - t1, 4)
        results[anchor_id] = res
        part_runtime[anchor_id] = res["runtime_sec"]
    all_assertions = [a for r in results.values() for a in r["assertions"]]
    result = {
        "lab": "leaderboards_pilot", "seed": SEED, "n_anchors": len(results),
        "chapters": sorted({v["chapter"] for v in results.values()}),
        "probes": results,
        "assertions_total": len(all_assertions),
        "assertions_passed": sum(int(a["passed"]) for a in all_assertions),
        "part_runtime_sec": part_runtime,
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "boundary_note": (
            "CODS 榜单预测效度试点 用 CODS 2025 公开榜单切片对 6.6 patel2026leaderboards 做 CPU 统计机制试点；"
            "只验证终榜复算、权重/并列敏感性、汇总报告口径的可复算性与局限性，不是比赛全量复算或 LLM Agent 能力评测；"
            "数据卡见 data/open/cods2025_leaderboard/DATA_CARD.md。"
        ),
    }
    write_json(OUT_PATH, result)
    return result


if __name__ == "__main__":
    r = main()
    print(f"anchors={r['n_anchors']} assertions={r['assertions_passed']}/{r['assertions_total']} "
          f"runtime={r['runtime_sec']:.2f}s")
    for aid, p in r["probes"].items():
        passed = sum(int(a["passed"]) for a in p["assertions"])
        print(f"  {p['chapter']} {aid}: {passed}/{len(p['assertions'])} ({p['runtime_sec']}s)")
        for a in p["assertions"]:
            print(f"    [{'PASS' if a['passed'] else 'FAIL'}] {a['name']}: {a.get('detail')}")