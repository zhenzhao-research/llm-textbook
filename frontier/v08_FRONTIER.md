# 卷 8 前沿快照（v2.3）— 评测、可解释性、安全与隐私

## 版头

- 截至日期：2026-12-25
- 负责人：卷 8 责任人（B16 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-02-15（FAST 章，90 天内）
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 8.1 评测科学：3 条锚点（B 级 `lbath2026trace` 2026-12-08、`schaeffer2026contamination` 2026-01-07；C 级 `aiindex2026` 2026-04-13）。主题是污染审计从 n-gram 重叠走向随机化反事实验证、生成式评测污染效应量化，以及官方报告承认基准可靠性缺口。
- 8.2 统计与实验设计：新增 `anglin2026nestedci`（2026-06-24，模拟显示 Wald/基本 percentile bootstrap 覆盖不足，Wilson、Clopper-Pearson 与伪计数正则 bootstrap 更可靠，嵌套数据需有效 N 与层次 bootstrap）与 `perezgonzalez2026severity`（2026-12-07，严重检验 + 置信/功效区间）。
- 8.3 评测工程：新增 `zhang2026ratercentral`（2026-05-11，多模态 LLM 评审在临床有序量表上出现中部压缩偏差，few-shot 与去术语均不能消除）与 `sargent2026pprank`（2026-11-09，judge 预测 + 自适应人工反馈的预测驱动排序，强调 judge 偏差与自适应依赖下的有效推断）。
- 8.4 可解释性：新增 `ma2026planpatching`（2026-05-08，探针信号随规模增强但只有 Gemma-3-27B 的换行编码有因果作用，path patching 定位 5 个头）与 `jorgensen2026saesteer`（2026-05-29，有监督特征选择下 SAE steering 可接近 LoRA 参考，高稀疏未必关键）。
- 8.5 安全与红队：新增 `deng2026personateaming`（2026-05-07，persona 驱动红队提升攻击率与多样性）与 `yuan2026agenticred`（2026-01-20，进化式自动红队系统在 HarmBench/专有模型上报告高 ASR）。
- 8.6 隐私与遗忘：新增 `sajith2026dfmu`（2026-06-24，单次前后向重要性分数的数据节约型遗忘，13% 数据下保留准确率提升 40%、遗忘类别快 88%）与 `gaucher2026robustmia`（2026-10-27，噪声统计下的鲁棒成员推断）。
- 8.7 幻觉与不确定性：新增 `iyer2025semanticgrading`（2025-08-06，语义熵与人工评分分歧相关）与 `lin2026fase`（2026-06-08，基于差异图最小生成树的快速语义熵，避免 LLM 等价判定并报告约 0.3% 运行开销）。

## 3 个争议

1. **暴露是否等于污染增益**：`TRACE` 类反事实框架质疑“检测到 n-gram 重叠/成员信号 ⇒ 分数被抬高”，而 8.1 的污染审计仍以重叠率作为主要线索；当前只能把重叠当筛查证据。
2. **LLM judge 能否作为低成本评估证据**：`PP-Rank` 显示 judge 预测配合少量人工反馈可在有效推断下降低评测成本，而 `zhang2026ratercentral` 显示 judge 存在体系性中部压缩偏差且 few-shot 无法消除；8.3 因此把 judge 定位为需校准的辅助证据。
3. **SAE 特征是否可解释、可操控**：`jorgensen2026saesteer` 认为配合有监督选择后 SAE 可接近 LoRA steering 且低 L0 未必关键，与“高稀疏=好特征”的早期叙事冲突；8.4 的 toy SAE 不对此下结论。

## 2 个可能被推翻的判断

1. 判断：**Wilson/配对检验等 i.i.d. 区间方法足以覆盖本卷评测 Lab 的需求。**｜依据：8.2 Lab 的标准 i.i.d. 二项比例与配对样本。｜推翻信号：当样本按用户/文档嵌套或由自适应采样收集时，普通 bootstrap/区间覆盖不足（`anglin2026nestedci`、`sargent2026pprank`）。｜若推翻修改：8.2 增加“有效 N/层次 bootstrap”小节与嵌套数据 Lab，8.3 的 judge 选型改用预测驱动/自适应推断口径。
2. 判断：**toy Transformer 上“单头 induction score 高 + 注意力热图清晰”即可认定该头负责检索。**｜依据：8.4 Lab 的归纳头排名与 patching。｜推翻信号：8.4 Lab 自己的结果是源位置+末 query 一起修补才恢复到 1.0，单个头最高只恢复约 0.51；而 `ma2026planpatching` 也显示探针信号存在但因果作用因模型而异。｜若推翻修改：8.4 与 9.6 强制“探针/注意力=相关、patching/消融=因果”的双证据门槛，并把 toy 结论标注为不可外推。

## 观察项（未核验）

- 8.1 已有的 `Benchleaking Is Accelerating`（arXiv:2611.21315）、`The Reliability Gap in Benchmark Auditing`（arXiv:2606.03305），以及 8.4 检索中出现的 `Fine-Grained Analysis of Shared Syntactic Mechanisms`（arXiv:2604.22166）与 `CE-Bench`（arXiv:2509.00691）：仅见摘要，未复核全文与数字，作为下次复核候选。
- 8.5 的 `AgenticRed` 报告的 100% ASR 与 8.6 的 `DFMU` 保留准确率数字均来自论文摘要，本卷未复现，不应写进正文当既有事实。

## 豁免说明

本卷无豁免章：8.1–8.7 均为 required 且为 B 类（8.1 另含 C 级官方报告锚点）。8.1 的 3 条锚点、8.2–8.7 每章 2 条 B 级锚点（均含 ≥1 条 2025-12-25 之后的近作；extension≤2、debate≤1）已通过 `tools/lint_frontier.py` 30/30 检查。

## 本卷学生延伸阅读 3–5 条

1. Raji & Buolamwini (2019), *Actionable Auditing: Investigating the Impact of Publicly Naming Biased Performance Results of Commercial AI Products*.
2. Elhage et al. (2021), *A Mathematical Framework for Transformer Circuits*.
3. Guo et al. (2017), *On Calibration of Modern Neural Networks*.
4. Carlini et al. (2019), *The Secret Sharer: Evaluating and Testing Unintended Memorization in Neural Networks*.
5. `ma2026planpatching` 与 `anglin2026nestedci`（本卷 B 级前沿锚点，分别对应 8.4 因果定位与 8.2 区间估计）。