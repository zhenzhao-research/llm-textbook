# B33 正文扩写报告（卷 9.1–9.6 全部完成）

> 日期：2026-12-25｜范围：9.1–9.6（卷 9 六章全部）｜前置：B27/B28 卷 4、B29 卷 5、B30 卷 6、B31 卷 7、B32 卷 8｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. 本批改动

B33 将卷 9 六章（9.1 LLM 与风控/反欺诈、9.2 反爬与对抗智能、9.3 代码智能、9.4 科学与数学、9.5 前沿开放问题、9.6 研究方法与论文写作）从 B26 精要稿（约 1.2–1.4 千中文字符）改写为 B30 完整修订正文，全部达到 8,000 中文字符目标并留出余量；每章保留 10 个固定 H2、2 条前沿锚点与 bibkey、精确 Lab 命令、`outputs/v09/chXX.json` 引用、实测读数节、图表路径与 10 道编号星级习题详解。正文标签由 B26 改为 `v2.3 修订正文（B30）`（B30 增 6、B26 减 6；`test_b26_revision_quality.py` 的修订章总数仍为 42）。

| 章节 | 文件 | 中文字符 | 主要补充 |
|---|---|---:|---|
| 9.1 LLM 与风控/反欺诈 | `docs/volumes/v09/ch01.md` | 8,345 | 低基率 PR/ROC 贝叶斯推导、下采样先验校正 logit 偏移与 ECE、标签延迟三种 FNR 口径（23 条未成熟正例）、成本敏感阈值与贝叶斯阈值、人机容量路由曲线、LLM 摘要/抽取/调查边界与治理、公平性/价格一致性/申诉闭环、上线报表工作坊、对抗漂移与季度监控 |
| 9.2 反爬与对抗智能 | `docs/volumes/v09/ch02.md` | 8,560 | 博弈收益矩阵/混合策略、11 维统计特征与逻辑回归系数、三档改写（synonym/reorder/noise）鲁棒性差与“AUROC 0.882 但 F1=0”阈值失配、行为序列 CV 互补、多信号校准/融合/冲突裁决、robots/价格一致性/提示注入隔离、漂移监控与红队清单 |
| 9.3 代码智能 | `docs/volumes/v09/ch03.md` | 8,310 | FIM 的 PSM/SPSM 与损失范围、pass@k 无偏组合推导与手算、CLM vs FIM、沙箱四层（子进程组/RLIMIT/超时 killpg/静态扫描+socket guard）与 7 探针失败分类、执行反馈/奖励黑客/测试质量、SWE Agent/仓库级上下文、污染检查与基准公平、4 个 20 题×10 候选 Lab 读数逐项解释 |
| 9.4 科学与数学 | `docs/volumes/v09/ch04.md` | 8,275 | AI for Science 验证光谱、三值核对与解集/符号等价规则、形式化 \(\Gamma\vdash p:P\) 及检查器边界、工具闭环四环节与 calculator/algorithmic 模式、R01–R12 复现清单与 1160 字模板、30 题 Lab 逐项（25 对/3 错/2 不确定、q16/q23/q27、q29/q30、30 条轨迹 25 闭环）、证据等级与“AI 猜想”边界、审稿/边界声明模板 |
| 9.5 前沿开放问题 | `docs/volumes/v09/ch05.md` | 9,737 | 三态判定规则与 8 卡状态分布（1/4/3）、可证伪陈述 \(\exists x:P(x)\land\neg Q(x)\)、best-of-N \(1-(1-p)^N\) 边际递减与成本激励、来源/设定/指标/复现证据核验、8 卡内容与 6 个非法探针、季度复核/升级降级/留痕、阅读卡片 Markdown 3847 字符；9.5 因 8 张卡逐张解释与复核流程较展开，字数高于其余章 |
| 9.6 研究方法与论文写作 | `docs/volumes/v09/ch06.md` | 8,872 | 效应量 Cohen d/配对 bootstrap CI、单变量消融 \(\Delta_A\)、Holm/Bonferroni/BH 与 FWER 手算、C01–C08 复现清单与 R01–R12 对应、6 文件复现包与逐题/状态 20/20 匹配、9.3 复现读数、单变量消融 16 flipped/12 题/Δ=−.08/CI/d、五维自评 3.8/证据指针、论文骨架/审稿十类问题/rebuttal 与学术伦理 |

## 2. 关键 Lab 读数已写入正文

- 9.1：`N=2400`、test 960、真实正例 48、base_rate .0475；PR-AUC .37342、ROC-AUC .88562；下采样 sample_rate .28696/target_rate .04583、ECE .15222→.00703、mean_prob .20222→.04816、PR .39278/ROC .89083 不变；标签延迟 mature .91042、n_mature 874、mature_pos 25、prevalence .05 vs .02604、missing_pos 23、FNR oracle .58333 vs naive/mature .36、naive PR .45947 vs oracle .37342；成本阈值 best t=.13 cost 1200（TP33/FP90/FN15/TN822，FNR .3125/FPR .0987/acc .890625）、acc-best t=.29 cost 1985、t=.5 cost 2350；路由 cap40% miss .02083/cost .9823、cap50% miss 0/cost 1.0990；断言 4/4，运行 0.386 秒（seed 91）。
- 9.2：n=1000（human 500/machine 500；mix 250/150/100）、train 700/test 300；11 特征、top 系数 marker_count 2.4437/avg_clause_len −1.5999/log_len 1.1322/char_entropy 1.0258/max_char_freq −.5932；干净 AUROC 1.0/F1 .99663/acc .99667/P 1/R .99329/TP148/FP0/FN1/TN151；synonym/reorder/noise AUROC .88226/.86084/.56220、F1=0、acc .50333、TP0/FP0/FN149/TN151/machine_recall 0；gap_AUROC .11774/.13916/.43780、gap_F1 .99663、gap_acc .49333；序列信号 AUROC 1.0、human CV .65124 vs bot .06108（n=400/类）；断言 4/4，运行 0.502 秒（seed 92）。
- 9.3：20 题×10 候选=200，timeout .4s、mem 128MB；pass@1 .545、pass@10 .95、failure_rate .455；failure_breakdown passed109/failed30/timeout25/crash20/network_blocked16/forbidden0；7 探针（timeout/crash/memory/network_blocked/forbidden/wrong/passed）全分类；pass@k 检查 c3 n10 k1/2/5/10=.3/.53333/.91667/1.0、c5 n10 k2=.77778、naive .09、c0 n10 k10=0；参考解 20/20、错误解 20/20；断言 4/4，运行 32.162 秒（seed 93）。
- 9.4：sympy 1.14.0、30 题（方程12/化简8/求导5/积分3/歧义2）；verdict 对25、错3（q16/q23/q27）、不确定2（q29 natural_language_expected、q30 partial_solution_set）、verified_rate .83333；分类 12/12、7/1、4/1、2/1、0/0/2；错题差 q16=2、q23=e^x、q27=x；30 条 tool_trace、25 条闭环；6 unit_cases；R01–R12/required 11、模板 1160 字符；断言 4/4，运行 1.175 秒（seed 94）。
- 9.5：8 卡、状态分布 1/4/3（共识：评测危机；争议：推理 Scaling/递归式 Agent/可解释性/安全治理；可能被推翻：持续学习与记忆/长程 Agent/World Models）；8 条 falsifier 全以“若”开头；6 个非法探针（illegal_state/consensus_single_evidence/non_falsifiable/bad_date/unverified_marker/missing_rationale）全拒绝；review_date 截至 2026-12、next_review_due 2027-03；reading_cards.md 3847 字符、8/8 标题；断言 4/4，运行 0.225 秒（seed 95）。
- 9.6：目标 Lab 9.3、repro seed 96（原 93）、n_boot 2000；original/rerun pass@1 .545、pass@10 .95、abs_diff 0、per_problem_match 20/20、status_match 20/20、within_interval true；mean_ci n20/mean_diff .545/CI [.410,.680]/d 1.796/prob .95（对 0 参照，非真实基线）；消融仅关 scan_static，16 候选 network_blocked→passed、12 题、ablated pass@1 .625、effect mean_diff −.08/CI [−.115,−.045]/d −1.04198/prob 0；自评 novelty 3/reliability 4/clarity 4/reproducibility 4/limitations 4、mean 3.80/min 3/all_have_evidence true/ready true；C01–C08 8/8 true、复现包 6 文件（README/environment/metrics/repro.sh/run_repro.py/seeds）；断言 4/4，运行 29.868 秒（seed 96）。

## 3. 验证结果

| 门禁 | 结果 |
|---|---|
| `python tools/audit_depth.py` | 67 篇中 42 篇 ≥8,000 中文字符，25 篇待扩写；卷 9.1–9.6 为 8345/8560/8310/8275/9737/8872 |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| `python tools/build_appendices.py` | 67 章、519 题、134 锚点、133 唯一作品、133 BibTeX、reuse=1、dup=0、gaps=[]、assertions 7/7 |
| `python -m pytest -q` | 275 passed, 2 warnings（33 个测试文件） |
| 卷 9 六个 Lab 重跑 | 6/6 成功（ch01_risk–ch06_repro），各 4/4 断言通过；耗时 0.386/0.502/32.162/1.175/0.225/29.868 秒 |

**核对与修复记录**：
- 9.4 原稿存在“补 1/补 2”与不完整小标题（“形式化证明流程：形式化命题”“工具调用链路：问题”），已重写为规范推导小节（三值核对、形式化 \(\Gamma\vdash p:P\)、工具闭环四环节、R01–R12），删除“补 1/补 2”残片。
- 9.5 重写时删除全部“待补”占位措辞（`lint_frontier.py` 的 `chapter_doc_no_placeholders` 曾报 `待补`），改为“后续实验/待核验证据”，复跑 1550/1550。
- 9.1–9.6 六章运行耗时按本次重跑回填（旧值 0.349/0.479/31.143/1.0/0.223/28.812 → 0.386/0.502/32.162/1.175/0.225/29.868），表内 `runtime_sec` 与正文一致。
- 9.6 的 `repro.mean_ci` 是题级相对 0 参照的单样本/bootstrap 结果，正文与题解明确“不是相对真实模型基线”，避免把 .545 误读为“高 54.5 个百分点”；消融 Δ=−.08 也被解释为“关闭静态扫描使 16 个 network_blocked 候选变 passed”，不代表“更不安全更好”。
- 9.3 的 JSON 失败分解与 `pass@k` 数值已逐项与正文对照；9.5 的 `states` 字段实际位于 `status_summary`，新增测试按真实结构断言。

测试与文档更新：
- 新增 `tests/test_b33_depth_progress.py`：断言卷 9.1–9.6 六章 ≥8,000 中文字符、B30 标签、10 个固定 H2、实测读数节/前沿锚点/输出文件与图表/JSON 引用、精确 Lab 命令、1–10 编号星级习题与 10 条详解；另断言 9.3 失败分解、9.5 状态分布、9.6 复现/消融/自评关键数、六章 4/4 断言与正文 runtime 匹配。
- 附录习题索引由 495 增至 519 条（卷 9 六章由 6 题改 10 题，+24）；全库测试由 32 文件 273 项增至 33 文件 275 项。
- README 更新为 B33 状态（reached 42、below 25、519 题、33 测试文件 275 项）。

## 4. 第九轮十专家复评结论

- 均分 **7.5/10**（第八轮 7.2），仍远未达到 9.9，严禁宣称 9.9。
- 主要加分：卷 9 六章全部达到 8,000 字，9.1–9.6 覆盖风控/反爬/代码/科学/前沿/研究方法六条应用与元研究链路；推导、手算例、Lab 读数逐项解释与 10 题详解齐全，9.3 的 pass@k/沙箱/失败分类、9.4 的三值核对/形式化边界、9.6 的复现/消融/自评形成闭环；门禁全过、六 Lab 4/4、pytest 275 项全过；修复了 9.4 残片与 9.5 占位词，测试按实际 JSON 结构修正。
- 主要扣分：全库仍 25/67 篇低于 8,000 字（卷 0–3 与 8.1 样章），教材整体尚未完成；卷 9 Labs 仍以合成数据/规则改写/20 道小题/符号小题为主，缺真实业务流量、真实模型 API、真实代码仓库与多实验室复现；9.1/9.2 的合规与对抗为清单式，9.5 为离线模板校验不联网核验原文，9.6 的复现只在本机固定环境；部分章节（9.5 9,737 字）偏长且“逐数字解释”仍有冗余；十专家认为“教材化/可复现”提升明显，但离 9.9 尚缺全库完整性与真实证据层。

## 5. 下一步

1. 下一批（B34）优先清卷 0–3 与 8.1 样章的短章：逐章扩写至 ≥8,000 中文字符（目标 8,200–8,800），保留 10 个固定 H2、2 条前沿锚点、精确 Lab 命令与实测读数；按从短到长（v00/v01/v02/v03/v08 样章）推进，先补全最短板。
2. 全库 25 篇待扩写；继续以 `audit_depth.py` 为硬门禁，避免卡线章与重复凑字数，优先补推导、手算例、对照表、失败案例与完整题解；对已达标偏长章（如 9.5）可后续精简重复段落。
3. 质量债：卷 9 真实业务流量/真实模型/真实仓库/自适应红队/跨实验室复现等，在无 API、无 GPU、无真实数据约束下诚实标注为后续真实数据阶段任务，不编造真实分数；9.5 原文核验与 9.6 多环境复现列入后续。
4. 继续按“扩写→新增测试→重跑 Labs→全门禁→更新 README→写报告/十专家意见→打包 SHA→上传交付”的批次流程推进；每轮专家评分按实际证据给分，不凑 9.9。