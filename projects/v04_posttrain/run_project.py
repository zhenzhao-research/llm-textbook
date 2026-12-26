"""卷 4 综合项目：后训练端到端报告（SFT→RM/PPO→DPO→GRPO→PRM→防 hacking→LoRA→合并）。"""
from __future__ import annotations

import json
import time

from projects.common import ROOT, load_metrics, rubric, save_bar_svg, write_report

OUT = ROOT / "outputs/v04/project"


def main() -> int:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    m1, m2, m3 = load_metrics("v04", "01"), load_metrics("v04", "02"), load_metrics("v04", "03")
    mb, mrl = load_metrics("v04", "04_bandit"), load_metrics("v04", "04_rlvr")
    m5, m6, m7 = load_metrics("v04", "05"), load_metrics("v04", "06"), load_metrics("v04", "07")
    m8 = load_metrics("v04", "08")
    bd = mb["aggregate"]["G4_grad_second_moment"]
    merge = m4 = m8["merge_sweep"]
    lora_best = max(m7["lora_scan"], key=lambda x: x["valid_acc"])

    save_bar_svg(
        OUT / "overview.svg",
        ["base", "specialized A", "specialized B", "merged λ=0.25"],
        [("Task A", [m8["base_eval"]["A"], m8["task_a_specialized"]["A"], m8["task_b_specialized"]["A"],
                     next(x["A"] for x in merge if abs(x["lambda"] - 0.25) < 1e-9)]),
         ("Task B", [m8["base_eval"]["B"], m8["task_a_specialized"]["B"], m8["task_b_specialized"]["B"],
                     next(x["B"] for x in merge if abs(x["lambda"] - 0.25) < 1e-9)])],
        "Vol.4 post-training: task specialization vs weight merge", "accuracy",
    )

    checks = [
        {"id": "R1", "criterion": "SFT 只在回答区计损失优于全序列 mask，且验证指标真实提升",
         "passed": bool(m1["response_loss_end"] < m1["response_loss_start"]
                        and m1["response_only_valid"]["exact_match"] > m1["full_mask_valid"]["exact_match"]),
         "detail": f"response loss {m1['response_loss_start']:.3f}→{m1['response_loss_end']:.3f}；valid exact_match response-only {m1['response_only_valid']['exact_match']:.2f} vs full-mask {m1['full_mask_valid']['exact_match']:.2f}，NLL {m1['response_only_valid']['response_nll']:.3f} vs {m1['full_mask_valid']['response_nll']:.3f}。",
         "evidence": ["outputs/v04/ch01.json#metrics.response_only_valid"]},
        {"id": "R2", "criterion": "奖励模型有 holdout 准确率、长度偏差诊断与 PPO-KL 对照",
         "passed": bool(m2["rm_holdout_accuracy"] > 0.8 and m2["ppo_kl_on"]["mean_kl"] < m2["ppo_kl_off"]["mean_kl"]
                        and m2["ppo_kl_on"]["mean_length"] < m2["ppo_kl_off"]["mean_length"]),
         "detail": f"RM holdout acc {m2['rm_holdout_accuracy']:.3f}；等质量长度偏差相关 {m2['rm_length_bias_corr_equal_quality']:.2f}（说明奖励可能被长度劫持）；PPO 无 KL 约束 reward {m2['ppo_kl_off']['mean_reward']:.2f}/KL {m2['ppo_kl_off']['mean_kl']:.2f}/长度 {m2['ppo_kl_off']['mean_length']:.1f}，有 KL 约束 reward {m2['ppo_kl_on']['mean_reward']:.2f}/KL {m2['ppo_kl_on']['mean_kl']:.2f}/长度 {m2['ppo_kl_on']['mean_length']:.1f}。",
         "evidence": ["outputs/v04/ch02.json#metrics"]},
        {"id": "R3", "criterion": "DPO beta 扫描与 GRPO 训练曲线同时报告 OOD/熵/KL，不只看训练准确率",
         "passed": bool(m3["headline_train_accuracy"] >= 0.99 and m3["headline_ood_accuracy"] < 0.8
                        and mrl["pass_rate"] > mrl["pass_rate_initial"] and mrl["kl"] < 5.0),
         "detail": f"DPO headline beta={m3['headline_beta']}: train acc {m3['headline_train_accuracy']:.2f}, OOD acc {m3['headline_ood_accuracy']:.2f}, log-ratio {m3['headline_mean_log_ratio']:.1f}（过拟合/外推边界）；GRPO pass rate {mrl['pass_rate_initial']:.2f}→{mrl['pass_rate']:.2f}，KL {mrl['kl']:.3f}，熵 {mrl['entropy']:.3f}。",
         "evidence": ["outputs/v04/ch03.json#metrics", "outputs/v04/ch04_rlvr.json#metrics"]},
        {"id": "R4", "criterion": "基线对照证明优势估计降低梯度方差；reward hacking 有检测实验",
         "passed": bool(bd["grpo_mean"] < bd["none"] and m6["hacking_report"]["detected"]
                        and m6["proxy_only"]["mean_proxy"] > 0.9 and m6["proxy_only"]["mean_true"] < 0.1),
         "detail": f"梯度二阶矩 none {bd['none']:.4f}→grpo_mean {bd['grpo_mean']:.4f}→rloo {bd['rloo']:.4f}；proxy-only 优化使 proxy {m6['proxy_only']['mean_proxy']:.3f} 而 true {m6['proxy_only']['mean_true']:.3f}，hacking 检测 detected={m6['hacking_report']['detected']}（proxy gain {m6['hacking_report']['proxy_gain']:.3f}, true gain {m6['hacking_report']['true_gain']:.3f}）。",
         "evidence": ["outputs/v04/ch04_bandit.json#metrics.aggregate", "outputs/v04/ch06.json#metrics"]},
        {"id": "R5", "criterion": "LoRA 合并等价、权重合并缓解任务干扰且给出选参与局限",
         "passed": bool(lora_best["merged_model_equivalent"] and lora_best["merge_max_diff"] < 1e-3
                        and m8["task_a_specialized"]["A"] > m8["base_eval"]["A"] + 0.4
                        and m8["best_lambda"] == 0.25 and m5["prm_ranking_accuracy"] > 0.9),
         "detail": f"LoRA r={lora_best['r']} 可训练占比 {lora_best['params']['trainable_fraction']:.3f}、valid acc {lora_best['valid_acc']:.3f}、合并最大差 {lora_best['merge_max_diff']:.1e}；单任务专精后 merge λ={m8['best_lambda']} 达 A/B {next(x['A'] for x in merge if x['lambda'] == 0.25):.2f}/{next(x['B'] for x in merge if x['lambda'] == 0.25):.2f}（合并后仍低于各自专精度，干扰 A drop {m8['task_interference']['A_drop']:.2f}）；PRM 排序准确率 {m5['prm_ranking_accuracy']:.2f}。",
         "evidence": ["outputs/v04/ch07.json#metrics.lora_scan", "outputs/v04/ch08.json#metrics.merge_sweep", "outputs/v04/ch05.json#metrics.prm_ranking_accuracy"]},
    ]
    rub = rubric(checks)
    payload = {
        "volume": 4, "name": "后训练端到端项目", "seed": 42,
        "pipeline": {
            "sft_response_only_exact_match": m1["response_only_valid"]["exact_match"],
            "rm_holdout_accuracy": m2["rm_holdout_accuracy"],
            "dpo_train_accuracy": m3["headline_train_accuracy"], "dpo_ood_accuracy": m3["headline_ood_accuracy"],
            "grpo_pass_rate": [mrl["pass_rate_initial"], mrl["pass_rate"]],
            "grpo_kl": mrl["kl"], "bandit_grad_second_moment": bd,
            "hacking_detected": m6["hacking_report"]["detected"],
            "lora_best_r": lora_best["r"], "lora_valid_acc": lora_best["valid_acc"],
            "lora_merge_equiv": lora_best["merged_model_equivalent"],
            "merge_best_lambda": m8["best_lambda"],
        },
        "rubric": rub,
        "artifacts": ["outputs/v04/project/report.md", "outputs/v04/project/overview.svg"],
        "runtime_sec": round(time.time() - t0, 3),
    }
    (ROOT / "outputs/v04/project.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(
        OUT / "report.md", "卷 4 综合项目：后训练端到端报告",
        f"SFT → 奖励模型/PPO → DPO → GRPO → PRM → reward hacking → LoRA → 模型合并的整合验收；rubric {rub['n_passed']}/{rub['n_checks']}（score {rub['score']}）。",
        [("1. SFT 与奖励模型", f"response-only SFT 的 valid exact match {m1['response_only_valid']['exact_match']:.2f}（full-mask {m1['full_mask_valid']['exact_match']:.2f}）；RM holdout acc {m2['rm_holdout_accuracy']:.2f}，但长度偏差相关 {m2['rm_length_bias_corr_equal_quality']:.2f}，因此 PPO 必须加 KL 约束（无/有 KL 的长度 {m2['ppo_kl_off']['mean_length']:.1f} vs {m2['ppo_kl_on']['mean_length']:.1f}）。"),
         ("2. 偏好优化与 RLVR", f"DPO 在 beta={m3['headline_beta']} 训练准确率 {m3['headline_train_accuracy']:.2f} 但 OOD {m3['headline_ood_accuracy']:.2f}，说明高分不等于外推；GRPO pass rate {mrl['pass_rate_initial']:.2f}→{mrl['pass_rate']:.2f}，KL {mrl['kl']:.2f}；bandit 对照 GRPO 均值基线将梯度二阶矩从 {bd['none']:.4f} 降到 {bd['grpo_mean']:.4f}。"),
         ("3. 防 reward hacking 与过程监督", f"proxy-only 优化下 proxy {m6['proxy_only']['mean_proxy']:.3f}、true {m6['proxy_only']['mean_true']:.3f}，检测器标记 {m6['hacking_report']['detected']}；PRM 排序准确率 {m5['prm_ranking_accuracy']:.2f}，pass@8 由 pass@1 {m5['by_n']['1']['pass_at_n']:.2f} 升到 {m5['by_n']['8']['pass_at_n']:.2f}。"),
         ("4. LoRA 与模型合并", f"LoRA r={lora_best['r']} 仅训练 {lora_best['params']['trainable_fraction']*100:.1f}% 参数达到 valid acc {lora_best['valid_acc']:.2f}，合并差 {lora_best['merge_max_diff']:.1e}；两任务专精模型线性合并 λ={m8['best_lambda']} 时 A/B {next(x['A'] for x in merge if x['lambda'] == 0.25):.2f}/{next(x['B'] for x in merge if x['lambda'] == 0.25):.2f}，仍低于各自专精度，存在任务干扰。")],
        checks,
    )
    print(json.dumps({"rubric": f"{rub['n_passed']}/{rub['n_checks']}", "score": rub["score"]}, ensure_ascii=False))
    return 0 if rub["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())