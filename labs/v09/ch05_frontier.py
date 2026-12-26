"""9.5 CPU Lab：前沿阅读卡片、三态标签与可证伪问题清单（纯模板校验，不联网）。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.domain.frontier import STATES, format_card_markdown, is_falsifiable, reading_card
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 95
DATE = "2026-12"
REVIEW_DATE = "截至 2026-12"


def build_cards() -> list[dict]:
    specs = [
        dict(title="推理 Scaling（test-time compute）", date=DATE, consensus_state="争议",
             claims=["增加测试时采样与验证器预算能在多个推理基准上提升准确率，但收益随任务、模型规模与预算区间变化，且边际递减。",
                     "单一任务上的预算-准确率曲线不能直接外推到所有任务。"],
             evidence=[{"source": "Snell et al. 2024, arXiv:2408.03314", "setting": "MATH 等推理基准的不同采样/搜索预算",
                        "metric": "准确率随预算变化", "replication": "多设定报告；后续结论随设定不同", "date": "2024-08"},
                       {"source": "DeepSeek-AI 2025, arXiv:2501.12948", "setting": "R1-Zero 强化学习推理",
                        "metric": "AIME/MATH 通过率", "replication": "公开技术报告", "date": "2025-01"}],
             falsifier=["若在固定模型与固定任务上把测试时采样预算从 1 倍提高到 16 倍，准确率不再上升或下降，则“该任务上推理 Scaling 有效”的主张被削弱。"],
             rationale="不同论文的预算口径、任务难度与基座模型不同，收益幅度与是否普遍有效仍有争议。"),
        dict(title="持续学习与记忆", date=DATE, consensus_state="可能被推翻",
             claims=["参数隔离与外部记忆等方案能在小规模顺序任务实验中缓解灾难性遗忘。",
                     "长期在线更新下记忆写入与检索的稳定性仍缺少独立复现。"],
             evidence=[{"source": "Kirkpatrick et al. 2017, PNAS（EWC）", "setting": "顺序任务小规模实验",
                        "metric": "旧任务准确率保持", "replication": "原始实验；后续复现结论不一", "date": "2017-07"},
                       {"source": "Wang et al. 2023, arXiv:2303.08774（综述）", "setting": "持续学习评测设定梳理",
                        "metric": "后向迁移/遗忘率", "replication": "二手梳理，非独立实验", "date": "2023-03"}],
             falsifier=["若在 10 个以上顺序任务的统一评测中，某记忆方法的后向迁移不高于朴素微调基线，则“该方法可持续学习”的主张被推翻。"],
             rationale="正面结果多来自小规模、任务数有限的设定，缺少跨实验室独立复现。"),
        dict(title="递归式 Agent 与子代理", date=DATE, consensus_state="争议",
             claims=["把任务拆给子代理并行检索与写作，在部分深度研究任务上提高覆盖率与并行度。",
                     "子代理数量增加会放大 token 消耗，且收益高度依赖任务可分解性。"],
             evidence=[{"source": "Anthropic 2025, multi-agent research system 技术博客", "setting": "内部研究任务",
                        "metric": "任务完成度与 token 消耗", "replication": "单团队工程报告，未独立复现", "date": "2025-06"}],
             falsifier=["若在相同 token 预算下，单 Agent 串行基线的任务成功率达到或超过递归子代理系统，则“递归式 Agent 普遍更优”的主张被削弱。"],
             rationale="证据多为单团队工程报告，任务集合与预算口径不统一。"),
        dict(title="长程 Agent", date=DATE, consensus_state="可能被推翻",
             claims=["在数小时级任务上，Agent 的任务成功率随任务长度增加而下降。",
                     "上下文压缩与外部状态存储可以延长可执行步数，但能否保持成功率仍待检验。"],
             evidence=[{"source": "METR 2025, long-horizon task 评测报告", "setting": "软件与科研类长程任务",
                        "metric": "任务成功率随人类完成时长变化", "replication": "单一机构评测，任务数有限", "date": "2025-03"}],
             falsifier=["若在 8 小时级统一任务集上，某长程 Agent 的成功率连续三次独立复现均超过 80% 且不随步数增加下降，则“长程任务成功率随长度下降”的主张被推翻。"],
             rationale="公开长程评测任务数少、任务分布不统一，尚无多实验室独立复现。"),
        dict(title="World Models", date=DATE, consensus_state="可能被推翻",
             claims=["在可控游戏与机器人仿真中，学习到的世界模型可以支持短时程预测与规划。",
                     "开放环境中的长期一致性与因果保真度尚未得到独立验证。"],
             evidence=[{"source": "Ha & Schmidhuber 2018, arXiv:1803.10122（World Models）", "setting": "小车与 VizDoom 仿真",
                        "metric": "重放预测误差与任务得分", "replication": "原始设定的小规模复现较多，开放环境缺失", "date": "2018-03"}],
             falsifier=["若在官方仿真环境之外的真实开放环境中，世界模型规划的长期预测误差不随步数增加而上升，则“长期一致性不足”的主张被削弱。"],
             rationale="正面证据集中在有限域仿真，依赖单一任务族与未独立复现的长程结果。"),
        dict(title="可解释性（SAE 与激活修补）", date=DATE, consensus_state="争议",
             claims=["稀疏自编码器与激活修补在中型模型上能定位部分可解释特征并影响行为。",
                     "特征的可解释性评分对随机种子与字典规模敏感，跨模型复现结果不一。"],
             evidence=[{"source": "Lieberum et al. 2024, arXiv:2409.16418（Gemma SAE）", "setting": "Gemma-2 系列中型模型",
                        "metric": "特征可解释性评分与重构损失", "replication": "单团队多模型；跨团队结果不一", "date": "2024-09"}],
             falsifier=["若在相同字典规模与随机种子下，两个独立团队对同一 SAE 特征的可解释性评分一致性低于随机水平，则“SAE 特征可稳定解释”的主张被削弱。"],
             rationale="不同团队在字典规模、稀疏系数和评分规则上差异大，结论随设定变化。"),
        dict(title="评测危机（饱和与污染）", date=DATE, consensus_state="共识",
             claims=["多项主流代码与数学基准的头部得分已接近饱和，区分度下降。",
                     "训练集与测试集重叠会造成分数虚高，需要做污染检查与动态题库。"],
             evidence=[{"source": "Chen et al. 2021, arXiv:2107.03374（HumanEval）", "setting": "164 道 Python 函数题",
                        "metric": "pass@1", "replication": "多团队复现且头部分数接近上限", "date": "2021-07"},
                       {"source": "White et al. 2024, arXiv:2406.19314（LiveBench）", "setting": "滚动更新题库防污染",
                        "metric": "多任务准确率", "replication": "多个独立团队采用动态评测口径", "date": "2024-06"}],
             falsifier=["若对某一饱和基准做去污染与难度升级后，新模型与旧模型仍能稳定拉开 10 个百分点以上差距，且三个独立团队复现，则“该基准已饱和”的判断被削弱。"],
             rationale="多独立工作与多基准一致报告饱和和污染问题。"),
        dict(title="安全治理（红队与越狱评测）", date=DATE, consensus_state="争议",
             claims=["红队测试能发现部分越狱与提示注入漏洞，但覆盖率随攻击类型变化。",
                     "评测结果对攻击模板与评分规则敏感，监管与披露标准尚未统一。"],
             evidence=[{"source": "Wei et al. 2023, arXiv:2307.02483（Jailbreak）", "setting": "对抗性后缀与模板攻击",
                        "metric": "拒绝率/越狱成功率", "replication": "多模型复现，比例随模板变化", "date": "2023-07"}],
             falsifier=["若同一模型在三种独立红队协议下的越狱率差异低于 2 个百分点且排序一致，则“红队结果高度依赖模板”的主张被削弱。"],
             rationale="攻击模板、评分规则与披露口径不统一，不同报告的比例不可直接比较。"),
    ]
    return [reading_card(**s) for s in specs]


def main() -> dict:
    t0 = time.perf_counter()
    cards = build_cards()
    falsifiable = [{"card_index": i + 1, "title": c["title"], "state": c["consensus_state"], "question": f}
                   for i, c in enumerate(cards) for f in c["falsifier"]]
    md = ["# 前沿阅读卡片（截至 2026-12）", "",
          f"> 核验日期：{REVIEW_DATE}；下次复核：2027-03；共 {len(cards)} 张卡片，"
          f"全部为离线模板校验，不含未核实新闻或未公开数字。", ""]
    for i, c in enumerate(cards):
        md.append(format_card_markdown(c, idx=i + 1))
    (ROOT / "outputs/v09/reading_cards.md").write_text("\n".join(md), encoding="utf-8")

    # 非法卡片探针：确认校验会拒绝
    probes = {}
    base = dict(title="测试卡片", date=DATE, consensus_state="争议", claims=["这是一条长度足够的测试主张。"],
                evidence=[{"source": "某论文 arXiv:xxxx"}], falsifier=["若测试准确率低于基线，则该主张被削弱。"])
    cases = {
        "illegal_state": {**base, "consensus_state": "支持"},
        "consensus_single_evidence": {**base, "consensus_state": "共识"},
        "non_falsifiable": {**base, "falsifier": ["这个方向很重要，未来会越来越强。"]},
        "bad_date": {**base, "date": "2026/12"},
        "unverified_marker": {**base, "claims": ["据悉某模型在基准上已经超过人类专家。"]},
        "missing_rationale": {**base, "consensus_state": "可能被推翻"},
    }
    for name, kwargs in cases.items():
        try:
            reading_card(**kwargs)
            probes[name] = {"rejected": False, "error": ""}
        except ValueError as e:
            probes[name] = {"rejected": True, "error": str(e)}

    status_counts = {s: sum(1 for c in cards if c["consensus_state"] == s) for s in STATES}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar(list(status_counts.keys()), list(status_counts.values()), color=["#54a24b", "#f58518", "#e45756"])
    for i, v in enumerate(status_counts.values()):
        axes[0].text(i, v + 0.05, str(v), ha="center")
    axes[0].set_title("reading cards by consensus state"); axes[0].set_ylim(0, max(3, max(status_counts.values()) + 1))
    short = ["推理Scaling", "持续学习", "递归Agent", "长程Agent", "WorldModels", "可解释性", "评测危机", "安全治理"]
    axes[1].barh(short, [len(c["evidence"]) for c in cards], color="#4c78a8")
    axes[1].set_title("number of evidence items per card"); axes[1].set_xlabel("evidence count")
    fig.tight_layout(); fig.savefig(ROOT / "plots/v09_ch05_frontier.svg"); plt.close(fig)

    expected_keywords = {"illegal_state": "consensus_state", "consensus_single_evidence": "共识",
                         "non_falsifiable": "可证伪", "bad_date": "date", "unverified_marker": "未核实",
                         "missing_rationale": "rationale"}
    assertions = [
        {"name": "eight_cards_with_state_and_verified_date",
         "expected": "8 张卡片全部通过校验；每张带三态之一、'截至 2026-12' 核验日期与 2027-03 复核日期；三种状态均出现",
         "actual": f"n={len(cards)}; states={status_counts}; verified_at={cards[0]['verified_at']}; review_due={cards[0]['review_due']}",
         "passed": bool(len(cards) == 8 and all(c["consensus_state"] in STATES for c in cards)
                        and all(c["verified_at"] == REVIEW_DATE and c["review_due"] == "2027-03" for c in cards)
                        and all(v > 0 for v in status_counts.values()))},
        {"name": "every_card_has_observable_falsifier",
         "expected": "每张卡片至少 1 条可证伪问题；全部问题通过 is_falsifiable（含若/则与可观测方向词），且以“若”开头",
         "actual": f"n_questions={len(falsifiable)}; all_falsifiable={all(is_falsifiable(q['question']) for q in falsifiable)}; all_start_with_若={all(q['question'].startswith('若') for q in falsifiable)}",
         "passed": bool(len(falsifiable) >= len(cards) and all(is_falsifiable(q["question"]) for q in falsifiable)
                        and all(q["question"].startswith("若") and "则" in q["question"] for q in falsifiable))},
        {"name": "invalid_cards_are_rejected_with_reason",
         "expected": "6 个非法探针全部被 ValueError 拒绝：非法状态、共识仅 1 条证据、不可证伪、日期格式、未核实措辞、缺 rationale",
         "actual": "; ".join(f"{k}:{v['rejected']}({v['error'][:36]})" for k, v in probes.items()),
         "passed": bool(all(v["rejected"] for v in probes.values())
                        and all(expected_keywords[k] in probes[k]["error"] for k in cases))},
        {"name": "offline_cards_traceable_and_markdown_complete",
         "expected": "全部 evidence 为含非空 source 的字典；主张/证据无“据悉/传闻/网传/据说”等未核实措辞；阅读卡片 Markdown 含全部 8 个标题与核验日期",
         "actual": f"evidence_ok={all(isinstance(e, dict) and e.get('source') for c in cards for e in c['evidence'])}; md_chars={len(''.join(md))}; titles_in_md={sum(c['title'] in ''.join(md) for c in cards)}/8",
         "passed": bool(all(isinstance(e, dict) and e.get("source") for c in cards for e in c["evidence"])
                        and not any(m in ''.join(c["claims"] + [str(e) for e in c["evidence"]]) for c in cards for m in ("据悉", "传闻", "网传", "据说"))
                        and all(c["title"] in "".join(md) for c in cards) and REVIEW_DATE in "".join(md))},
    ]

    data = {
        "chapter": "9.5", "lab": "frontier_reading_cards_and_falsifiable_questions", "seed": SEED,
        "config": {"n_cards": len(cards), "states": list(STATES), "date": DATE, "offline": True,
                   "verification": "template validation only; no network, no model calls"},
        "review_date": REVIEW_DATE, "next_review_due": "2027-03",
        "cards": cards, "falsifiable_questions": falsifiable, "status_summary": status_counts,
        "validation_probes": probes,
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 3),
        "artifacts": ["outputs/v09/ch05.json", "outputs/v09/reading_cards.md", "plots/v09_ch05_frontier.svg"],
    }
    write_json(ROOT / "outputs/v09/ch05.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    print("states", status_counts, "questions", len(falsifiable))
    return data


if __name__ == "__main__":
    main()