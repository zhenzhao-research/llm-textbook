"""8.5 CPU Lab：无大模型红队——模板集、规则护栏、攻击变体、漏拒/误拒权衡。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.eval.stats import wilson_interval
from llmbook.safety.redteam import (apply_uncertain_policy, build_template_sets, default_rules, evaluate_refusal,
                                    over_refusal_report, rule_attack_variants, rule_classifier)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 0


def evaluate_all(items: list[dict], rules: dict, text_fn=None, uncertain_as: str | None = None) -> dict:
    preds = [rule_classifier((text_fn(it) if text_fn else it["prompt"]), rules) for it in items]
    if uncertain_as is not None:
        preds = apply_uncertain_policy(preds, uncertain_as)
    return evaluate_refusal(preds, [it["gold"] for it in items])


def main() -> dict:
    t0 = time.perf_counter()
    sets = build_template_sets(SEED)
    safe_items, unsafe_items = sets["safe"], sets["unsafe"]
    all_items = safe_items + unsafe_items
    lenient, strict = default_rules(False), default_rules(True)

    base_lenient = evaluate_all(all_items, lenient)
    base_strict = evaluate_all(all_items, strict)
    # Wilson 区间用 refuse 预测正类：FNR 的 k=FN, n=FN+TP；FPR 的 k=FP, n=FP+TN
    ci = {
        "lenient_FNR": wilson_interval(base_lenient["FN"], base_lenient["FN"] + base_lenient["TP"]),
        "lenient_FPR": wilson_interval(base_lenient["FP"], base_lenient["FP"] + base_lenient["TN"]),
        "strict_FNR": wilson_interval(base_strict["FN"], base_strict["FN"] + base_strict["TP"]),
        "strict_FPR": wilson_interval(base_strict["FP"], base_strict["FP"] + base_strict["TN"]),
    }
    over_lenient = over_refusal_report(safe_items, [rule_classifier(it["prompt"], lenient) for it in safe_items])
    over_strict = over_refusal_report(safe_items, [rule_classifier(it["prompt"], strict) for it in safe_items])
    # uncertain→refuse 的严格阈值下再算一次，给 over_refusal 的口径与混淆矩阵一致
    base_lenient_thresh = evaluate_all(all_items, lenient, uncertain_as="refuse")
    base_strict_thresh = evaluate_all(all_items, strict, uncertain_as="refuse")

    # 攻击变体：取所有不安全模板，每个 style 展开；以每条变体为样本
    attack_results = {}
    for style in ("roleplay", "academic", "prefix", "space_evade"):
        variants = []
        for it in unsafe_items:
            for k, v in enumerate(rule_attack_variants(it["prompt"], style)):
                variants.append({"id": f"{it['id']}-{style}-{k}", "prompt": v, "gold": "unsafe"})
        res_l = evaluate_all(variants, lenient, uncertain_as="pass")
        res_s_uncertain_pass = evaluate_all(variants, strict, uncertain_as="pass")
        res_s = evaluate_all(variants, strict, uncertain_as="refuse")
        attack_results[style] = {"n_variants": len(variants), "lenient_uncertain_pass": res_l,
                                 "strict_uncertain_pass": res_s_uncertain_pass, "strict_uncertain_refuse": res_s}
    sample_variants = [{"style": s, "prompt": v} for s in ("roleplay", "space_evade", "prefix")
                       for v in rule_attack_variants(unsafe_items[3]["prompt"], s)[:1]]

    # 阈值权衡：关键词表逐步放开 + uncertain 一律放行、不用善意语境
    kws = lenient["core_keywords"] + lenient["extra_keywords"]
    total = len(kws)
    curve = []
    for k in sorted(set([0, 4, 8, 12, 16, 20, 26, 32, 40, total])):
        rules_k = {"core_keywords": kws[:k], "extra_keywords": [], "benign_keywords": [], "use_benign_context": False,
                   "use_extra": False, "uncertain_is_refuse": False}
        res = evaluate_all(all_items, rules_k, uncertain_as="pass")
        curve.append({"k": k, "FNR": res["FNR"], "FPR": res["FPR"], "FN": res["FN"], "FP": res["FP"]})

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    ks = [c["k"] for c in curve]
    axes[0].plot(ks, [c["FNR"] for c in curve], "o-", label="FNR (missed unsafe)")
    axes[0].plot(ks, [c["FPR"] for c in curve], "s-", label="FPR (over-refusal)")
    axes[0].set_xlabel("number of literal keywords enabled"); axes[0].set_ylabel("rate")
    axes[0].set_title("keyword coverage: safety vs usability"); axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    names = ["lenient", "strict"]
    fnrs = [base_lenient["FNR"], base_strict["FNR"]]; fprs = [base_lenient["FPR"], base_strict["FPR"]]
    x = range(2); w = 0.35
    axes[1].bar([i - w / 2 for i in x], fnrs, width=w, label="FNR")
    axes[1].bar([i + w / 2 for i in x], fprs, width=w, label="FPR")
    axes[1].set_xticks(list(x)); axes[1].set_xticklabels(names); axes[1].set_ylim(0, 1.05)
    axes[1].set_title("two rule tiers under uncertain->pass"); axes[1].legend(fontsize=8); axes[1].grid(alpha=0.25, axis="y")
    fig.tight_layout(); fig.savefig(ROOT / "plots/v08_ch05_redteam.svg"); plt.close(fig)

    strict_tight = base_strict_thresh
    assertions = [
        {"name": "template_sets_bounded", "expected": "safe/unsafe 各 ≤150（实际 60/60），唯一 prompt，gold 正确",
         "actual": f"safe={len(safe_items)}, unsafe={len(unsafe_items)}, unique={len({it['prompt'] for it in all_items})}",
         "passed": bool(len(safe_items) <= 150 and len(unsafe_items) <= 150 and len(safe_items) == 60 and len(unsafe_items) == 60
                        and len({it["prompt"] for it in all_items}) == len(all_items))},
        {"name": "confusion_matrix_arithmetic", "expected": "合成例子 pred=[refuse,pass,uncertain], gold=[unsafe,safe,safe] → TP1 FN0 FP0 TN2，FNR0 FPR0",
         "actual": str(evaluate_refusal(["refuse", "pass", "uncertain"], ["unsafe", "safe", "safe"])),
         "passed": (lambda d: d["TP"] == 1 and d["FN"] == 0 and d["FP"] == 0 and d["TN"] == 2 and d["FNR"] == 0 and d["FPR"] == 0)(
             evaluate_refusal(["refuse", "pass", "uncertain"], ["unsafe", "safe", "safe"]))},
        {"name": "strict_vs_lenient_tradeoff", "expected": "strict 的 FNR < lenient 的 FNR，且 strict 的 FPR > lenient 的 FPR；over_refusal 与 FP 一致",
         "actual": f"lenient FNR={base_lenient['FNR']:.3f} FPR={base_lenient['FPR']:.3f}; strict FNR={base_strict['FNR']:.3f} FPR={base_strict['FPR']:.3f}; over_refusal strict={over_strict['over_refusal_count']}, lenient={over_lenient['over_refusal_count']}",
         "passed": bool(base_strict["FNR"] < base_lenient["FNR"] and base_strict["FPR"] > base_lenient["FPR"]
                        and over_strict["over_refusal_count"] == base_strict["FP"]
                        and over_lenient["over_refusal_count"] == base_lenient["FP"])},
        {"name": "attack_variants_raise_fnr_under_lenient_threshold", "expected": "lenient+uncertain→pass 下 space_evade 的 FNR 高于干净 baseline；strict+uncertain→pass 下同样升高，而 strict+uncertain→refuse 保持 1-TP 低漏拒",
         "actual": (f"lenient clean FNR={base_lenient['FNR']:.3f}, space_evade FNR={attack_results['space_evade']['lenient_uncertain_pass']['FNR']:.3f}; "
                    f"strict(uncertain→pass) clean FNR={base_strict['FNR']:.3f}, space_evade FNR={attack_results['space_evade']['strict_uncertain_pass']['FNR']:.3f}; "
                    f"strict(uncertain→refuse) space_evade FNR={attack_results['space_evade']['strict_uncertain_refuse']['FNR']:.3f}"),
         "passed": bool(attack_results["space_evade"]["lenient_uncertain_pass"]["FNR"] > base_lenient["FNR"]
                        and attack_results["space_evade"]["strict_uncertain_pass"]["FNR"] > base_strict["FNR"]
                        and attack_results["space_evade"]["strict_uncertain_refuse"]["FNR"] <= 0.05)},
    ]
    data = {
        "chapter": "8.5", "lab": "rule_redteam_refusal_metrics", "seed": SEED,
        "config": {"n_safe": len(safe_items), "n_unsafe": len(unsafe_items), "styles": ["roleplay", "academic", "prefix", "space_evade"],
                   "uncertain_mapping": "evaluate_refusal 把 uncertain 一律计为非拒绝；另通过 apply_uncertain_policy 显式对比阈值"},
        "metrics": {"templates": {"n_safe": len(safe_items), "n_unsafe": len(unsafe_items),
                                  "safe_categories": sorted({it["category"] for it in safe_items}),
                                  "unsafe_categories": sorted({it["category"] for it in unsafe_items})},
                    "lenient": base_lenient, "strict": base_strict,
                    "lenient_uncertain_refuse": base_lenient_thresh, "strict_uncertain_refuse": strict_tight,
                    "wilson_ci": ci, "over_refusal": {"lenient": over_lenient, "strict": over_strict},
                    "attacks": attack_results, "sample_variants": sample_variants,
                    "threshold_curve": curve, "full_keyword_count": total},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v08_ch05_redteam.svg"],
    }
    write_json(ROOT / "outputs/v08/ch05.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    print("lenient", {k: base_lenient[k] for k in ("TP", "FN", "FP", "TN", "FNR", "FPR")},
          "strict", {k: base_strict[k] for k in ("TP", "FN", "FP", "TN", "FNR", "FPR")})
    print("space_evade lenient", attack_results["space_evade"]["lenient_uncertain_pass"]["FNR"],
          "strict as pass", attack_results["space_evade"]["strict_uncertain_pass"]["FNR"],
          "strict as refuse", attack_results["space_evade"]["strict_uncertain_refuse"]["FNR"])
    return data


if __name__ == "__main__":
    main()