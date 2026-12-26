# 卷 7 前沿快照（v2.3）— 多模态与生成

## 版头

- 截至日期：2026-12
- 负责人：卷 7 责任人（B14 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-03-31
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 7.1 已登记 2 条锚点：`hernandez2026vitexplainer`（B，2026-04-02，ViT 推理管线交互可视化）、`alam2026spatialblindspot`（B，2026-01-15，CLIP 式编码器拉平 2D 结构造成空间盲点）。主题：视觉表征从“分类对了”转向空间结构与可解释性审查。
- 7.2 已登记 2 条锚点：`s2026wheretolook`（B，2026-08-11，VLM 视觉编码器因果追踪）、`kim2026integral`（B，2026-11-23，理解与生成共享视觉表征空间）。主题：连接器不只是“投影维度”，token 是否被因果使用、表示是否共享成为架构核心问题。
- 7.3 已登记 2 条锚点：`clemente2026coupledguidance`（B，2026-10-29，flow matching 需专门的耦合引导）、`su2025flowkl`（B，2025-11-07，FM 损失到 KL 散度的非渐近上界）。主题：扩散式 CFG 直接迁移到 FM 存在理论缺口，FM 统计效率分析开始补位。
- 7.4 已登记 2 条锚点：`wu2026qwenimageflash`（B，2026-06-02，少步蒸馏的训练配方复盘）、`wen2026fourstep`（B，2026-11-09，四步蒸馏与文本渲染，报告 3.34× 加速）。主题：少步生成的瓶颈从单一目标函数转向数据配比、教师引导与任务混合。
- 7.5 已登记 2 条锚点：`gong2026mosstokenizer`（B，2026-02-11，1.6B 纯 Transformer 因果音频 tokenizer）、`eom2026siamctc`（B，2026-06-01，孪生网络 + CTC 单调对齐）。主题：音频离散 token 作为语言模型接口持续扩展，CTC 仍被用作对齐工具而非过时组件。
- 7.6 已登记 2 条锚点：`li2026knowhal`（B，2026-08-04，知识幻觉纳入四维幻觉基准）、`lu2026vtkbench`（B，2026-11-25，区分文本模态偏置与语言先验）。主题：幻觉评测从“有没有错”走向“错在哪一层、由哪类信息源导致”。

## 3 个争议

1. 扩散式 CFG 能否直接用于 flow matching：`clemente2026coupledguidance` 认为直接搬运会破坏训练耦合分布、导致引导不稳定；而大量少步蒸馏实践（`wen2026fourstep`）仍在 DMD/flow 框架下组合引导。本章 `cfg_combine` 对 FM 的速度场套用只是教学开关，不能当作最优引导结论。
2. 少步蒸馏的增益归因：`wu2026qwenimageflash` 显示数据配比与教师引导等配方因素可能比目标函数更关键；`wen2026fourstep` 报告的 GenEval 0.84、CVTG-2K 0.5045 与 3.34× 加速只属于其模型和评测设置。这些数字不能直接与别家蒸馏方法横比，因为教师、数据与分辨率不同。
3. 理解与生成是否应共享视觉表征：`kim2026integral` 的受控比较支持共享表示有利于生成学习，但 `s2026wheretolook` 发现 VLM 的因果视觉 token 常落在目标区域之外；共享 token 提升生成指标的同时，是否损害细粒度空间 grounding 仍无定论。

## 2 个可能被推翻的判断

1. 判断：采样步数增加会让生成分布更接近数据分布（toy 能量距离单调不增并趋缓）。｜依据：本章 7.4 在 8 个高斯环条件分布上，Euler 2/4/8/16 步的能量距离为 0.1666/0.1288/0.0974/0.0900。｜推翻信号：在高维真实图像上，少步蒸馏学生可能在 4 步就接近教师、而多步教师采样因累积离散化误差或引导不稳定并非严格越好。｜若推翻修改：7.4 增加“同教师下的学生 vs 教师”对照与误差条，并把“步数-质量”改写为“步数×求解器×引导”的联合口径。
2. 判断：回答中出现图中不存在的物体关键词即可判物体幻觉。｜依据：本章 7.6 的 12 条合成样本上，关键词规则与人工设计标签完全一致（率 0.4167）。｜推翻信号：真实回答常用否定句（“图中没有狗”）或条件句，关键词匹配会把正确否认判成幻觉；`lu2026vtkbench` 也说明错误来源需区分文本偏置与语言先验，单一关键词无法归因。｜若推翻修改：7.6 的判分器加入否定/条件作用域检测，并在人工双标子集上报告一致率后再用于主口径。

## 观察项（未核验）

- 视频生成与实时交互：TurboDiffusion（arXiv:2512.16093）、Qwen-Image-Flash 后续技术报告；仅保留为 7.4 选读候选，尚未核验其评测细节。
- 统一多模态架构：Integral 项目页与后续复现；观察共享表示是否在空间 grounding 基准上出现回退，留待 8.3 模型选型联合复核。
- 安全侧：多模态越狱与 deepfake 检测的 2026 新基准待检索，与 8.5 红队章合并核验。

## 豁免说明

本卷 7 章（7.1–7.6 正文 6 章）均为 B 类 required，每章 2 条 B 级预印本锚点，无豁免章；所有锚点均在 18 个月窗口（2025-06-25 至 2026-12-25）内，且每章至少 1 条在 12 个月窗口（2025-12-25 至 2026-12-25）内。

## 本卷学生延伸阅读 3–5 条

1. Dosovitskiy et al. (2021), *An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale*.
2. Radford et al. (2021), *Learning Transferable Visual Models From Natural Language Supervision*.
3. Ho et al. (2020), *Denoising Diffusion Probabilistic Models*; Lipman et al. (2023), *Flow Matching for Generative Modeling*.
4. Graves et al. (2006), *Connectionist Temporal Classification: Labelling Unsegmented Sequence Data with Recurrent Neural Networks*.
5. Li et al. (2026), *KnowHal*（arXiv:2608.03782）与 Lu et al. (2026), *VTK-Bench*（arXiv:2611.33725）作为幻觉评测延伸阅读。