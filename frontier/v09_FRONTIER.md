# 卷 9 前沿快照（v2.3）— 行业与前沿：风控、对抗、代码、科学、开放问题与可复现方法

## 版头

- 截至日期：2026-12-25
- 负责人：卷 9 责任人（B25 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-02-15（FAST 章，90 天内）
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 9.1 交易风控与人机路由：2 条锚点（B 级 `cortes2026deferral` 2026-04-30、`kothandaraman2026paar` 2026-12-12）。Cortes 等把专家不平衡下的两阶段 learning-to-defer 建成输入-专家域上的代价敏感学习并给出 MILD 算法，覆盖图像分类与 LLM 路由；Kothandaraman 在 100 万/175 万级合成欺诈回放中发现原始 AP 触发在标签延迟下失效、按验证集 prevalence 标准化后信号才显现，PAAR 在保留 95%–99% AP 的同时减少更新，但作者限定结论不外推。
- 9.2 反爬与对抗智能：2 条锚点（`shportko2026paraphrase` 2026-05-14、`koike2025detectormia` 2025-10-22）。前者比较 RoBERTa、Binoculars、文本特征及集成在改写攻击下的表现，发现含 Binoculars 的集成原始最强却损失最大，存在性能-鲁棒性两难；后者理论证明机器文本检测与成员推断共享最优指标并显示跨任务强相关（ρ≈0.7），发布 15 种方法的 MINT 套件。
- 9.3 代码智能与沙箱评测：2 条锚点（`barakat2026passk` 2026-02-24、`zhao2026cgmia` 2026-09-09）。前者从 prompt 间梯度冲突解释直接优化 pass@k 为何会降低 pass@1，并给出何时降级的刻画；后者提出代码基准泄漏检测 CGMIA，组合 CodeBLEU、编辑距离、单元测试通过率与 CodeBERT 特征，在 8 个基准多数情形优于 8 种成员推断方法。
- 9.4 科学与数学：2 条锚点（`xu2025patternaware` 2025-09-27、`hsiang2026leandojov2` 2026-11-06）。前者区分 calculator 与 algorithmic 两种工具使用模式，指出只学“何时调工具”不够；后者把 Lean 仓库抽取、微调、证明搜索与补全统一为 LeanDojo-v2 库，降低形式化证明实验门槛。
- 9.5 前沿开放问题：2 条锚点（`velasco2026ttcgames` 2026-01-29、`chen2026worldmodelroadmap` 2026-07-07）。前者指出按 test-time compute 计费的服务市场中提供商有过度推理的经济激励，并提出反向二价拍卖；后者是 58 页世界模型技术报告，明确指出世界模型在定义、预测目标与构建方式上尚无共识。
- 9.6 研究方法与论文写作：2 条锚点（`xu2026scalingrepro` 2026-02-17、`coakley2026openairepro` 2026-06-15）。前者用 AI 辅助工作流复制 384 篇政治学论文，报告期刊核验与数据归档要求让完全/基本可复现比例从 20.8% 升至 82.5%；后者分析 5 个 AI 会议 10 年 56,800 篇论文，代码与数据同时共享的比例由 11% 升至 64%，但改进早于复现清单，作者据文档实践推断可复现比例而非直接测试。

## 3 个争议

1. **标签延迟与分布偏移下该用什么信号触发重训/路由**：9.1 Lab 用先验校正与成本阈值说明朴素阈值会被采样率和延迟扭曲，`kothandaraman2026paar` 显示原始 AP 触发失效而 prevalence 标准化后有效；但该结论仅限其月度重放与合成数据，固定早重训在部分设定并不更差，尚不能写成通用最优控制器。
2. **高 AUROC 的机器文本检测器是否可靠**：`shportko2026paraphrase` 报告最强集成在改写攻击下损失最大，9.2 Lab 中同义词替换使 F1@0.5 从 0.997 跌到 0.000、AUROC 下降 0.118，噪声档 AUROC 仅 0.562；而 `koike2025detectormia` 说明检测与成员推断共享信号、可互相迁移。检测器只能作为证据之一，不能当稳定内容审核裁决。
3. **pass@k 优化与复现清单是否真的改进质量**：`barakat2026passk` 指出直接优化 pass@k 可能以 pass@1 下降为代价，9.3 Lab 也显示同一模型配置下 pass@1=0.545 而 pass@10=0.950；`coakley2026openairepro` 则显示 AI 会议的文档实践改善早于复现清单，清单与指标改善不能直接等同于真实可复现或能力提升。

## 2 个可能被推翻的判断

1. 判断：**用静态统计特征加线性分类器做机器文本检测，报告高 AUROC 即可用于业务审核。**｜依据：9.2 Lab 同分布测试 AUROC=1.000、F1=0.997。｜推翻信号：仅做同义词替换，F1@0.5 即跌到 0.000、机器召回从 0.993 降到 0.000；改写重排与噪声使 AUROC 依次降到 0.861、0.562。`shportko2026paraphrase` 的同设定实验同向。｜若推翻修改：9.2 与卷 9 项目必须同时报告改写后 AUROC、F1 与鲁棒性差 G，并叠加行为序列信号（本 Lab 序列检测 AUROC=1.000）作为独立证据，不得只报原始 AUROC。
2. 判断：**论文给出复现清单、共享代码与数据，就说明结果可复现。**｜依据：9.6 Lab 把 9.3 的 pass@1=0.545/pass@10=0.950 在相同种子与命令下逐题复跑，逐题通过数与 200 条状态全部一致、差值 0。｜推翻信号：`coakley2026openairepro` 明言复现比例是从文档实践推断而非直接测试；`xu2026scalingrepro` 显示有无强制归档时完全/基本可复现比例从 20.8% 变到 82.5%，说明制度与材料可得性主导结果。｜若推翻修改：9.6 与附录 B 的复现判定必须以“独立重跑 + 区间 + 单变量消融”为准，文档清单只作准备度检查；本项目把独立重跑指标与区间写进 `outputs/v09/repro/metrics.json`。

## 观察项（未核验）

- 9.1：`kothandaraman2026paar` 的具体 AP 保留百分比（98.94%/98.03%/95.52%/95.55%）与 PAAR 在 20 个成本网格中仅 1 次排第一，均来自摘要，未复核全文表格。
- 9.2：检索中出现的 `Cast a Wider Net: Coordinated Pass@K Policy Optimization for Code Reasoning`（arXiv:2605.27000）、`Mixture of Detectors`（arXiv:2509.22147）、`Identifying Bias in Machine-generated Text Detection`（arXiv:2512.09292）仅见摘要，未列入本卷锚点，作为下次复核候选。
- 9.3：`Life After Benchmark Saturation: A Case Study of CORE-Bench`（arXiv:2606.26158）与 `Prompt Specificity on LLM Code Generation`（arXiv:2508.03678）未复核全文与数字，作为代码评测饱和/提示敏感性的待读材料。
- 9.4：`Seed-Prover 1.5`（arXiv:2512.17260）、`OProver`（arXiv:2605.17283）与 `StepFun-Prover Preview`（arXiv:2507.20199）仅见摘要，未核验其基准分数与正式发表状态。
- 9.5：`Understanding the limits of latent world models`（arXiv:2610.37588）、`Locating Hidden Failures Makes Long-Horizon Agents More Reliable`（arXiv:2609.17930）仅见摘要，世界模型与长程 Agent 的状态判断仍按争议/可能被推翻处理。
- 9.6：`ARA: Agentic Reproducibility Assessment`（arXiv:2605.02651）、`PRIMAD-LID`（arXiv:2601.02349）未复核实验，不将其效果写进正文。

## 豁免说明

本卷无豁免章：9.1–9.6 全部为 required 且为 B 类。每章 2 条 B 级锚点共 12 条（每章均含至少 1 条 2025-12-25 之后的近作；extension≤2、debate≤1），均已通过 `tools/lint_frontier.py` 30/30 检查；9.5 的阅读卡片与可证伪清单为离线模板校验，不联网下载论文原文，卡片结论仅回溯到公开论文元数据与摘要。

## 本卷学生延伸阅读 3–5 条

1. Snell et al. (2024), *Scaling LLM Test-Time Compute Optimally Can Scale Reasoning*（arXiv:2408.03314）.
2. Chen et al. (2021), *Evaluating Large Language Models Trained on Code*（arXiv:2107.03374）.
3. Jumper et al. (2021), *Highly Accurate Protein Structure Prediction with AlphaFold*（Nature）.
4. Ioannidis (2005), *Why Most Published Research Findings Are False*（PLOS Medicine）.
5. Peng (2011), *Reproducible Research in Computational Science*（Science）.