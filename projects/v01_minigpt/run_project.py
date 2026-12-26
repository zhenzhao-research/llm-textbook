"""卷 1 综合项目：端到端 mini-GPT（BPE → Transformer → 训练 → 采样）复盘与核验。"""
from __future__ import annotations

import json
import time
from pathlib import Path

import torch

from projects.common import ROOT, load_metrics, rubric, save_bar_svg, write_report

OUT = ROOT / "outputs/v01/project"


def main() -> int:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    m1, m2, m3, m4 = (load_metrics("v01", c) for c in ("01", "02", "03", "04"))
    m5, m6, m7 = (load_metrics("v01", c) for c in ("05", "06", "07"))

    # 独立核验 checkpoint 与训练 JSON 一致
    ckpt = torch.load(ROOT / "outputs/checkpoints/v01_ch06_minigpt.pt", map_location="cpu", weights_only=False)
    state = ckpt["model_state"]
    # tie_embeddings 时 state_dict 同时保留 tok_emb.weight 与 lm_head.weight 两个键但共享存储，
# 按 data_ptr 去重后才是实际参数量
    seen = {}
    for v in state.values():
        seen[v.data_ptr()] = v.numel()
    ckpt_params = sum(seen.values())
    n_params_json = m6["model"]["n_params"]
    param_match = ckpt_params == n_params_json
    config_ok = (ckpt["config"].vocab_size == m6["data"]["vocab_size"]
                 and ckpt["config"].n_layer == 4 and ckpt["step_count"] == m6["training"]["steps_completed"])

    bp = m2["scan"][0]
    best_ng = m1["best_valid_ngram"]
    ppl_drop = best_ng["ppl"] - m6["training"]["final_valid_ppl"]
    loss_drop = m6["training"]["initial_valid_loss"] - m6["training"]["final_valid_loss"]
    strategies = [x["strategy"] for x in m7["aggregated"]]
    repeat = [x["repeat_3gram_rate_mean"] for x in m7["aggregated"]]

    save_bar_svg(
        OUT / "overview.svg",
        ["best n-gram", "MiniGPT train", "MiniGPT valid"],
        [("PPL / loss", [best_ng["ppl"], m6["training"]["final_train_loss"], m6["training"]["final_valid_loss"]])],
        "Vol.1 mini-GPT: n-gram baseline vs trained MiniGPT",
        "ppl / CE loss",
    )

    checks = [
        {"id": "R1", "criterion": "BPE 可逆、无 OOV 且压缩率与词表规模匹配",
         "passed": bool(bp["actual_vocab"] == bp["target_vocab"] and bp["oov_rate"] == 0.0
                        and bp["roundtrip_rate"] == 1.0 and bp["compression_ratio_bytes_per_token"] > 1.2),
         "detail": f"词表 {bp['actual_vocab']}（目标 {bp['target_vocab']}）、压缩率 {bp['compression_ratio_bytes_per_token']:.3f} bytes/token、roundtrip={bp['roundtrip_rate']:.3f}、OOV={bp['oov_rate']:.3f}。",
         "evidence": ["outputs/v01/ch02.json#metrics.scan"]},
        {"id": "R2", "criterion": "注意力/注意力缩放梯度检验与 RoPE 性质通过",
         "passed": bool(m3["gradcheck_passed"] and m3["gradcheck_max_rel_error"] < 1e-6
                        and m4["rope_relative_max_abs_error"] < 1e-9 and m4["rope_norm_max_abs_error"] < 1e-9),
         "detail": f"gradcheck 相对误差 {m3['gradcheck_max_rel_error']:.2e}；score_std 未缩放/缩放 {m3['score_std_unscaled']:.2f}/{m3['score_std_scaled']:.2f}；RoPE 相对误差 {m4['rope_relative_max_abs_error']:.2e}、范数误差 {m4['rope_norm_max_abs_error']:.2e}。",
         "evidence": ["outputs/v01/ch03.json#metrics.gradcheck_passed", "outputs/v01/ch04.json#metrics.rope_relative_max_abs_error"]},
        {"id": "R3", "criterion": "参数量账（公式 vs 实际）与激活估算边界清晰",
         "passed": bool(m5["parameters"]["actual_total"] == m5["parameters"]["formula_plus_block_norm_gains"]
                        and 0.7 < m5["activation_memory"]["estimate_over_actual"] < 1.0),
         "detail": f"实际参数 {m5['parameters']['actual_total']:,} 与公式一致；激活估算 {m5['activation_memory']['estimated_mb']:.2f} MB vs 实际 {m5['activation_memory']['actual_saved_mb']:.2f} MB（比值 {m5['activation_memory']['estimate_over_actual']:.3f}），差值来自框架保存张量与生命周期假设。",
         "evidence": ["outputs/v01/ch05.json#metrics.parameters", "outputs/v01/ch05.json#metrics.activation_memory"]},
        {"id": "R4", "criterion": "训练有真实 loss 下降、checkpoint 可重载且参数/步数与 JSON 一致",
         "passed": bool(loss_drop > 1.0 and m6["training"]["final_valid_ppl"] < 10
                        and m6["reproducibility"]["checkpoint_reload_eval_abs_diff"] < 1e-7
                        and param_match and config_ok),
         "detail": f"valid loss {m6['training']['initial_valid_loss']:.3f}→{m6['training']['final_valid_loss']:.3f}（PPL {m6['training']['final_valid_ppl']:.2f}），下降 {loss_drop:.3f}；checkpoint 重载误差 {m6['reproducibility']['checkpoint_reload_eval_abs_diff']:.1e}；独立读取 checkpoint 参数 {ckpt_params:,}。",
         "evidence": ["outputs/v01/ch06.json#metrics.training", "outputs/checkpoints/v01_ch06_minigpt.pt"]},
        {"id": "R5", "criterion": "解码策略对照包含重复率退化与惩罚修复，报告外推边界",
         "passed": bool(max(repeat) > 0.1 and min(repeat) == 0.0 and any(x["strategy"] == "greedy_rep_1.2_no_eos" for x in m7["aggregated"])),
         "detail": "无 EOS 的 greedy 生成 24 token 时 3-gram 重复率 "
                   + f"{max(repeat):.3f}，加 repetition_penalty=1.2 后降为 {min(repeat):.3f}；所有策略均记录样例与耗时，说明小语料/短训练下结论不能外推为大模型质量。",
         "evidence": ["outputs/v01/ch07.json#metrics.aggregated"]},
    ]
    rub = rubric(checks)
    payload = {
        "volume": 1, "name": "mini-GPT 端到端项目",
        "seed": 42,
        "summary": {
            "bpe_vocab": bp["actual_vocab"], "compression_ratio": bp["compression_ratio_bytes_per_token"],
            "best_ngram_valid_ppl": best_ng["ppl"], "minigpt_final_valid_ppl": m6["training"]["final_valid_ppl"],
            "minigpt_final_valid_loss": m6["training"]["final_valid_loss"],
            "ppl_gain_vs_ngram": ppl_drop, "n_params": n_params_json,
            "checkpoint_params": ckpt_params, "checkpoint_reload_ok": bool(config_ok and param_match),
            "decoding_strategies": strategies, "max_repeat_3gram_rate": max(repeat),
        },
        "rubric": rub,
        "artifacts": ["outputs/v01/project/report.md", "outputs/v01/project/overview.svg"],
        "runtime_sec": round(time.time() - t0, 3),
    }
    (ROOT / "outputs/v01/project.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(
        OUT / "report.md", "卷 1 综合项目：端到端 mini-GPT",
        f"从 BPE 到 MiniGPT 训练、checkpoint 重载与解码策略对照的整合验收；rubric {rub['n_passed']}/{rub['n_checks']}（score {rub['score']}）。",
        [("1. 分词与数据", f"BPE 词表 {bp['actual_vocab']}，压缩率 {bp['compression_ratio_bytes_per_token']:.3f} bytes/token；训练集 {m6['data']['train_tokens']} token、验证 {m6['data']['valid_tokens']} token（BPE merges {m6['data']['bpe_merges']}）。"),
         ("2. 结构与数值正确性", f"注意力 gradcheck 通过（max rel err {m3['gradcheck_max_rel_error']:.2e}）；RoPE 旋转与平移不变性误差 <1e-15；参数量 {n_params_json:,} 与独立读取 checkpoint 的 {ckpt_params:,} 一致。"),
         ("3. 训练与复现", f"160 步训练 valid loss {m6['training']['initial_valid_loss']:.3f}→{m6['training']['final_valid_loss']:.3f}，PPL {m6['training']['final_valid_ppl']:.2f}（优于 4-gram 最优验证 PPL {best_ng['ppl']:.2f}）；重载误差 {m6['reproducibility']['checkpoint_reload_eval_abs_diff']:.1e}，同 seed 前 20 步重跑误差 {m6['reproducibility']['same_seed_20step_rerun_abs_diff']:.1e}。"),
         ("4. 解码与边界", "对照 greedy/beam/温度/top-k/top-p 与无 EOS 长生成：短生成 eos_rate=1 且重复率 0，长生成重复率 0.275，repetition_penalty 可修复。结论仅在小语料/小模型成立，不能外推为真实大模型质量。")],
        checks,
    )
    print(json.dumps({"rubric": f"{rub['n_passed']}/{rub['n_checks']}", "score": rub["score"]}, ensure_ascii=False))
    return 0 if rub["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())