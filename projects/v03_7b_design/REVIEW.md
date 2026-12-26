# 卷 3 项目自检与复核记录

**说明**：本记录由同一执行者在项目完成后做自检式复核，不是独立第三方评审；按规划 E.3 rubric（正确性 35 / 复现性 20 / 完整性 20 / 解读与边界 25）打分。

| 维度 | 得分 | 判据与证据 |
|---|---:|---|
| 正确性 | 33/35 | 复用 `llmbook` 的 `param_count`/`training_step_estimate`/`decode_step_estimate`/`roofline_bound`/`gqa_kv_bytes`/`mha_kv_bytes`/`activation_bytes`，无核心逻辑复制；9/9 断言通过（7B 参数、训练 compute-bound、单卡显存超 80GB、8 路 FSDP 可容纳、GQA 精确 1/8、GQA-64 可放而 MHA-64 放不下、8K decode 全 memory-bound、GQA 快于 MHA、MLA KV 最小）。扣 2 分：decode 主口径省略 attention FLOPs（另列 attention-aware 值），MLA 为简化 latent 口径。 |
| 复现性 | 20/20 | 无硬件标定依赖、固定 seed=42、纯解析计算 deterministic；`python -m projects.v03_7b_design.run_project` 生成 `results.json` 与 `figure.svg`；数值约束全部在代码中可追溯。 |
| 完整性 | 18/20 | 交付代码、JSON、SVG、≤2 页报告、复核记录；覆盖训练 FLOPs/AI/时间、显存与 FSDP、GQA/MLA/MHA KV、容量、decode roofline 与上下文扫描。扣 2 分：未做真实训练/质量评测/通信建模，属方案设计范围，已在报告第 3 节声明。 |
| 解读与边界 | 24/25 | 明确参考硬件是假设、时间非 benchmark、MFU 是假设、激活公式保守、decode 2PB 省略项、参数差异未回收、MLA 未含框架开销；指出 8K decode 在 80GB 内始终 memory-bound，不把 GQA/MLA 收益说成跨脊点。扣 1 分：未给出真实集群故障/通信/数据加载的经验余量分布。 |
| **合计** | **95/100** | **结论：自检通过，可用于卷 3 教学与方案讨论；进入真实预训练/上线前必须以目标集群实测和独立质量评测重新 gate。** |

**返工记录**：初稿曾把 8K KV 布局容量写成“所有布局都能放入 B=64”，核对后发现 MHA B=64 需 289.10 GB、远超 80 GB（max_batch=14），已改为表中标注“放不下”，并加断言 `gqa64_fits_80gb_but_mha_does_not`；初稿报告中“T=512 渐近 AI 14.60”只用于说明对照，未混入 7B 项目数值。**遗留边界**：参考加速器参数未标注具体 SKU 的稀疏/频率条件，仅作 A100-80GB 级数量级锚点；真实选型需按厂商 datasheet 与实测更新。
