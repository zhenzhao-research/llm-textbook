# 卷 6 前沿快照（v2.3）— 检索增强与上下文工程

## 版头

- 截至日期：2026-12
- 负责人：卷 6 责任人（B13 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-03-31
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 6.1 已登记 2 条锚点：`upasani2026specprefill`（B，2026-03-03，跨家族小草稿模型做免训练长上下文压缩）、`tungsununtham2026effcomp`（B，2026-11-02，RL+监督训练提示压缩器）。主题：上下文工程从手工模板走向“压缩器 + 成本/信息损失”联合优化。
- 6.2 已登记 2 条锚点：`mahabaduge2026sinhala`（B，2026-12-01，僧伽罗语 BM25/稠密/混合对比）、`gunjal2026hybridscheme`（B，2026-11-19，英-马拉地双语政策混合检索）。主题：低资源与跨语言场景下，混合检索继续是默认工程形态。
- 6.3 已登记 2 条锚点：`liu2026gpuanns`（B，2026-02-10，GPU 图向量检索分类与实证）、`dabod2026rerankgate`（B，2026-06-30，重排可能有害，需不确定性门控）。主题：ANN 优化向硬件靠拢，同时“重排必增益”的假设被系统检验。
- 6.4 已登记 2 条锚点：`jain2026cuer`（B，2026-04-07，RAG 评测应超越最终答案看证据使用）、`leung2026citationverify`（B，2026-07-09，引用验证器基准）。主题：RAG 质量口径从答案正确率转向证据级忠实度与引用核验。
- 6.5 已登记 2 条锚点：`feng2026agentmodular`（B，2026-10-04，模块化 Agent 架构搜索）、`he2026mcpaudit`（B，2026-07-28，MCP 工具生命周期安全分析）。主题：Agent 工程从“提示词技巧”转向模块化 harness 与工具协议安全。
- 6.6 已登记 2 条锚点：`bellibatlu2026audit`（B，2026-09-29，工具型 Agent 环境的可执行契约审计）、`patel2026leaderboards`（B，2026-06-18，静态排行榜的预测效度）。主题：Agent 评测强调环境契约、可复现与多指标成本-效果，而非单一成功率。
- 6.7 已登记 2 条锚点：`liu2026longpibench`（B，2026-08-28，长上下文提示注入基准）、`kurakin2026agentswarm`（B，2026-11-09，自适应攻击智能体群）。主题：间接注入与自适应红队升级，护栏必须是分层+回归测试，而非单层过滤。

## 3 个争议

1. 上下文压缩的信息损失如何定义：`tungsununtham2026effcomp` 用下游奖励/监督评估压缩器，但“压缩后哪些命题不能丢”依赖任务；与 6.1 的命题保留率相比，端到端指标可能掩盖关键事实丢失。
2. 混合检索是否总是优于单路：跨语言/低资源实验（`mahabaduge2026sinhala`、`gunjal2026hybridscheme`）有增益，但增益依赖稠密模型与语料；本章合成实验只能验证 RRF 机制，不能外推。
3. 重排与引用验证是否值得成本：`dabod2026rerankgate` 说明重排可能伤效果，`leung2026citationverify` 追问是否必须用前沿模型做引用核验；成本-收益边界仍未定论。

## 2 个可能被推翻的判断

1. 判断：稀疏+稠密的 RRF 融合可稳定不差于任一单路。｜依据：本章 6.2 在 40 个合成查询上 hybrid recall@5 0.7375 高于 sparse 0.5 与 dense 0.6062。｜推翻信号：真实语料中两路高度相关、或某一路检索质量极差时，RRF 给差路的名次分配噪声，混合反而降低 nDCG。｜若推翻修改：6.2 增加按路加权的 RRF 与置信门控，并把“混合未必不差”写入误区。
2. 判断：给检索片段附引用编号即可显著提升可核验性。｜依据：本章 6.4 抽取式答案的引用对齐率为 1.0，忠实度 0.8 高于无检索基线 0。｜推翻信号：生成模型会“借编号错配”或引用片段与命题语义不一致，表面编号存在不等于支撑。｜若推翻修改：6.4 增加句子级 NLI/覆盖判定，引用对齐必须检查片段确实包含该命题，而非关键词重合。

## 观察项（未核验）

- ColBERT/晚交互与多向量检索的新进展：LEMUR（arXiv:2601.21853）、Lychee-Reranker（arXiv:2606.22807）：作为 6.3 选读候选，尚未核验正文数据。
- GraphRAG、Self-RAG 的 2026 新版本、MCP 规范版本：下轮复核时记录版本号与日期，不进正文结论。
- 安全侧：AgentWatcher（arXiv:2604.01194）、Backdoor-Powered Prompt Injection（arXiv:2510.03705）：与 6.7 护栏回归相关，留待 8.5 红队章联合复核。

## 豁免说明

本卷 7 章均为 B 类 required，每章 2 条 B 级预印本锚点，无豁免章；所有锚点均在 18 个月窗口内且每章至少 1 条在 12 个月窗口内。

## 本卷学生延伸阅读 3–5 条

1. Robertson & Zaragoza (2009), *The Probabilistic Relevance Framework: BM25 and Beyond*.
2. Lewis et al. (2020), *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*.
3. Yao et al. (2022), *ReAct: Synergizing Reasoning and Acting in Language Models*；Shinn et al. (2023), *Reflexion*.
4. Malkov & Yashunin (2020), *Efficient and Robust Approximate Nearest Neighbor Search Using HNSW*；Nogueira & Cho (2019), *Passage Re-ranking with BERT*.
5. Greshake et al. (2023), *Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection*；Liu et al. (2026), *LongPIBench*（前沿锚点）。