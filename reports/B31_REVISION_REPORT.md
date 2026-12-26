# B31 正文扩写报告（卷 7 全部完成）

> 日期：2026-12-25｜范围：7.1–7.6｜前置：B27/B28 完成卷 4、B29 完成卷 5、B30 完成卷 6｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. 本批改动

B31 将卷 7 六章全部从 B26 精要稿（约 0.96–1.14 千中文字符）改写为完整修订正文，全部达到 8,000 中文字符目标，并保留每章 10 个固定 H2、2 条前沿锚点与 bibkey、精确 Lab 命令、输出 JSON 与图表路径。六章正文标签沿用 `v2.3 修订正文（B30）`（卷 7 六章由 B26 改为 B30 标签，B26 少 6 章、B30 多 6 章，`test_b26_revision_quality.py` 统计的修订章总数仍为 42）；批次文件与测试按 B31 归档。

| 章节 | 文件 | 中文字符 | 主要补充 |
|---|---|---:|---|
| 7.1 视觉编码器与图文对齐 | `docs/volumes/v07/ch01.md` | 8,398 | patch 数/维度手算、ViT 块与位置嵌入推导、InfoNCE 与 SigLIP 损失推导及正负例手算、SmallViT 读数逐项解释、对比学习数据工程/假负例/温度、token 压缩与空间理解边界、两条前沿锚点讨论、10 道编号星级习题详解 |
| 7.2 多模态大模型架构 | `docs/volumes/v07/ch02.md` | 8,715 | 视觉编码器→连接器→LLM 信号流与维度链、线性/MLP/Q-Former 参数公式与逐步手算（393,728 / 656,384 / 2,500,608）、交叉注意力与拼接式对比、对齐/预训练/SFT/偏好 RL 四阶段与 loss mask 手算、Q-Former token 压缩收益与信息瓶颈、数据模板/成本估算/失败模式/术语口径、10 道习题详解 |
| 7.3 扩散模型与流匹配 | `docs/volumes/v07/ch03.md` | 8,236 | 前向分布闭式推导（逐步归纳）、DDPM 变分下界到简化噪声回归、重参数化梯度路径、ε 与 score 换算与数值例、DDPM/DDIM 采样、CFG 贝叶斯来源与三种 w 手算分析、FM 条件流/OT 直线路径/边际速度、rectified flow 与前沿 KL 上界、Lab 损失/CFG 逐项读数与故障排查、10 道习题详解 |
| 7.4 图像与视频生成系统 | `docs/volumes/v07/ch04.md` | 8,246 | VAE 编码/ELBO/潜空间降复杂度与 16×16→4×4 手算、DiT 块与 AdaLN 条件化、DiT vs ViT 差异、交叉注意力与 AdaLN 注入取舍、视频时空 patch 公式与帧数/分辨率手算、蒸馏/一致性模型/加速比手算、FID/CLIP/人评/GenEval 评测口径与参考集污染、Lab 步数扫描逐项解释、10 道习题详解 |
| 7.5 语音与全模态 | `docs/volumes/v07/ch05.md` | 8,196 | 采样/分帧/STFT/mel 滤波器/log-mel 全链公式与 59×24 手算、CTC 路径求和/blank/折叠顺序与 24 帧路径逐段还原、encoder-decoder ASR 对比、TTS/神经音频 codec/RVQ token 率手算、语音对话延迟分解与打断、数据与评测口径、前端一致性清单、Lab 读数逐项解释、10 道习题详解 |
| 7.6 多模态评测、幻觉与安全 | `docs/volumes/v07/ch06.md` | 8,349 | 评测十维度与分层必要、物体/属性/计数/关系/知识幻觉定义、幻觉率分子分母口径与 5/12 手算、样本 schema/判分规则/否定比较边界、Cohen's kappa 公式与 0.73 手算、视觉错觉与评测集污染、deepfake/版权/多模态 OCR 注入风险与证据要求、人评协议、Lab 12 条样本逐条判读、错误分析闭环、10 道习题详解 |

## 2. 关键 Lab 读数已写入正文

- 7.1：`params=18404`、`n_patches=16`、`patch_dim=16`、`initial_loss=0.8150`、`final_loss=0.00753`、`test_accuracy=1.0`、`positive_mean=0.7099`、`negative_mean=-0.2351`、`info_nce=0.6947`、`siglip=1.0438`、断言 4/4，运行 4.89 秒（seed 42）。
- 7.2：`params.linear=393728`、`params.mlp=656384`、`params.qformer_lite=2500608`、`formula_linear=393728`、`formula_mlp=656384`；前向链 linear/mlp `(2,64,768)->(2,64,512)->cat text(10)->(2,74,512)`、qformer `(2,64,768)->(2,8,512)->cat text(10)->(2,18,512)`；`vision_context_share_before=0.8649`、`after=0.4444`；断言 4/4，运行 0.297 秒。
- 7.3：`ddpm_loss 0.9111→0.4822`、`fm_loss 3.0981→0.9745`、`ddpm_mean_nearest_mode_dist=0.5649`、`fm_mean_nearest_mode_dist=0.5534`、`uncond=0.7825`；CFG 扫描 w=0/1/3 的 spread 2.4837/0.5790/0.1245、purity 0.1172/0.9375/1.0000、std 1.2308/1.1380/1.4221；断言 4/4，运行 4.514 秒。
- 7.4：`latent.f=4`、`pixels=16x16=256`、`tokens=16`、`flops_ratio=0.0625`、`dit_params=25186`、`fm_loss 3.4038→0.2161`、`text_condition_effect=6.8090`；步数 2/4/8/16 的 `toy_energy_distance` 0.1666/0.1288/0.0974/0.0900、`sample_variance` 2.3029/2.1777/2.0984/2.0838；断言 4/4，运行 6.333 秒。
- 7.5：`wave_samples=4000`、`feature_dim=[59,24]`、`frame_hop_ms=8.0`、`window_ms=32.0`、`decoded_text=aabcddba`、`path_length=24`、`transcript_length=8`、`top_mel_centers_hz=[407.3,496.2,921.1]`；断言 4/4，运行 0.264 秒。
- 7.6：`overall.hits=5`、`overall.n=12`、`overall.rate=0.4167`、`denominator=all_samples`；分层 object 2/4=0.5、attribute 2/4=0.5、counting 1/4=0.25；`protocol_path=outputs/v07/eval_protocol.md`；断言 4/4，运行 0.170 秒。

## 3. 验证结果

| 门禁 | 结果 |
|---|---|
| `python tools/audit_depth.py` | 67 篇中 30 篇 ≥8,000 中文字符，37 篇待扩写；卷 7 六章 8398/8715/8236/8246/8196/8349 |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| `python tools/build_appendices.py` | 67 章、471 题、134 锚点、133 唯一作品、133 BibTeX、reuse=1、dup=0、gaps=[]、assertions 7/7 |
| `python -m pytest -q` | 271 passed, 2 warnings |
| 卷 7 六个 Lab 重跑 | 6/6 成功（ch01_vision 至 ch06_eval_safety），各 4/4 断言通过 |

测试与工具更新：
- 新增 `tests/test_b31_depth_progress.py`，断言卷 7 六章 ≥8,000 中文字符、B30 标签、10 个固定 H2、实测读数节/前沿锚点/输出文件与图表/JSON 引用、精确 Lab 命令、编号星级习题 1–10。
- `tests/test_b26_revision_quality.py` 标签集合已含 B30，修订章清单仍为 42 章，无需再增标签。
- 附录习题索引随卷 7 编号式 10 题解析由 447 增至 471 条；全库测试由 30 文件 270 项增至 31 文件 271 项。
- 六章正文中的运行耗时均已按本次重跑的最新 JSON 回填（4.89/0.297/4.514/6.333/0.264/0.170 秒），避免正文与 JSON 不一致。

## 4. 第七轮十专家复评结论

- 均分 **7.0/10**（第六轮 6.7），仍远未达到 9.9，严禁宣称 9.9。
- 主要加分：卷 7 六章全部达到 8,000 字，且 7.2（8,715）、7.1（8,398）、7.6（8,349）留出余量；推导链（DDPM/CFM/CTC/VAE/DiT/kappa）与手算例、Lab 读数逐项解释、失败模式与习题详解齐全；7.2 参数公式、7.5 CTC 折叠顺序、7.6 分母口径均被专家认为清楚可复核。
- 主要扣分：全库仍 37/67 篇低于 8,000 字（卷 0–3、8、9 与部分样章）；7.5（8,196）、7.3（8,236）、7.4（8,246）仍偏近卡线；所有 Lab 仍是合成 2D/合成波形/合成概率矩阵/规则判分，缺真实模型、真实语音与自适应红队证据；7.4 步数扫描只有一个小模型与 2D 代理距离，7.6 只有 12 条合成样本，外推受限；7.2 的 Q-Former 对比只验证形状/参数量，没有真实图文对齐精度。

## 5. 下一步

1. 下一批（B32）按计划继续扩写卷 8（8.1–8.6 六章，具体章数以总规划与现有目录为准），每章至少 8,000 中文字符，保持 10 个固定 H2、前沿锚点、Lab 命令与实测读数。
2. 全库 37 篇待扩写；优先补卷 8/卷 9，再补卷 0–3 与样章，继续提高 reached，同时避免卡线章被压缩。
3. 评测/实验补强列入后续：真实模型对照、真实语音/图像公开集、自适应红队与更多种子/置信区间；在无 API、无 GPU 约束下继续诚实标注合成/规则边界，不编造真实模型分数。
4. 当前卷 7 仍有可加强处：7.4 可补多步数/多模型对比，7.6 可扩样本与 kappa 实测，7.5 可加真实语音样例（测试跳过）；这些不阻塞 B31 交付，列入后续质量债。