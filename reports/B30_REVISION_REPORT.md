# B30 正文扩写报告（卷 6 全部完成）

> 日期：2026-12-25｜范围：6.1–6.7｜前置：B27/B28 完成卷 4、B29 完成卷 5

## 1. 本批改动

B30 将卷 6 七章全部从 B26 精要稿（约 1 千中文字符）改写为完整修订正文，全部达到 8,000 中文字符目标，并保留每章 10 个固定 H2、2 条前沿锚点与 bibkey、精确 Lab 命令、输出 JSON 与图表路径。

| 章节 | 文件 | 中文字符 | 主要补充 |
|---|---|---:|---|
| 6.1 提示与上下文工程 | `docs/volumes/v06/ch01.md` | 8,008 | token/字符预算公式与手算、指令层级与注入边界、zero/few-shot/CoT/结构化输出分层、压缩与命题保留、context rot、提示链与评测协议、Lab 4 条断言逐条解释、习题详解 |
| 6.2 检索基础 | `docs/volumes/v06/ch02.md` | 8,001 | 倒排索引与 TF-IDF、BM25 三项推导与两文档手算、双塔与 InfoNCE 温度/负例、RRF 手算、分块策略、Recall@k/nDCG/MRR 定义与 Lab 三路读数、查询改写与索引工程、评测统计、习题详解 |
| 6.3 向量索引与重排 | `docs/volumes/v06/ch03.md` | 8,000 | 精确 KNN 与 fp32 内存、IVF/PQ/IVF-PQ 公式与内存手算、HNSW 贪心与 efConstruction/efSearch 区分、p50/p95 选型、cross-encoder 与规则重排、过滤检索与 OOD、Lab 逐行读数与边界、习题详解 |
| 6.4 RAG 系统 | `docs/volumes/v06/ch04.md` | 8,277 | 三段架构与失败归属、查询改写与多跳手算、引用溯源链路、忠实度/覆盖度/引用对齐三式与手算、30 题三类样本逐项读数、失败模式定位、长期记忆与 RAG 边界、上线评测、习题详解 |
| 6.5 Agent 基础与上下文 | `docs/volumes/v06/ch05.md` | 8,170 | 六状态状态机与迁移、三本预算账与扣减手算、幂等/退避/人工确认、注册表与 schema 校验手算、ReAct/plan/反思、工具返回与记忆压缩、并发/检查点/多轮状态、Lab 四任务轨迹逐项读数与拒绝案例、习题详解 |
| 6.6 Agent 训练与评测 | `docs/volumes/v06/ch06.md` | 8,006 | 轨迹回报与 ORM/PRM、信用分配、规则/随机/BC/REINFORCE 对比、pass@k 无偏式与口径辨析（success_rate=pass@4）、成本—效果、PRM 设计与 reward hacking、统计可靠性、数据闭环、Lab 四策略表逐列解释、习题详解 |
| 6.7 应用安全与护栏 | `docs/volumes/v06/ch07.md` | 8,290 | 注入/越权/外泄/记忆投毒分层、ASR/FRR/确认拦截/漏防公式与手算、四层防御职责、Lab 五组防御栈 1.0→0.5→0.25→0.0 逐层解释、`missed` 字段口径、误拒管理与红队运营、习题详解 |

## 2. 关键 Lab 读数已写入正文

- 6.1：`n_samples=60`；zero/few/cot 准确率 0.50/0.50/1.00、平均字符 89.47/117.47/141.47；压缩 `original_chars=366`、`used_chars=120`、`compression_ratio=0.3279`、`kept_turns=4`、`prop_recall=1.0`、`kept_roles=[system,user,assistant,user]`；断言 4/4，运行 0.189 秒。
- 6.2：sparse/dense/hybrid Recall@5=0.5000/0.6062/0.7375、Recall@10=0.5000/0.8187/0.8500、nDCG@10=0.6367/0.7150/0.8509、MRR@10=1.0000/0.8229/1.0000；`k1_sweep` 五档均 0.50 并解释为非严格灵敏度；断言 4/4，运行 0.28 秒。
- 6.3：fp32 内存 256000 字节、精确 KNN 平均 1.1649 ms；IVF-PQ 内存 50432 字节，nprobe=1/2/4 下 Recall@10 均 0.5975、p50=0.1249/0.1935/0.3327 ms；HNSW-lite efs=8/16/32/64 下 Recall@10=0.706/0.846/0.931/0.9635、p50=0.1930/0.2119/0.2472/0.3012 ms、内存 608000；规则重排 top-1 由 0.0 到 1.0（n=20）；断言 4/4，运行 3.628 秒。
- 6.4：`rag_faithfulness=0.8`（24/30）、`baseline_faithfulness=0.0`、`rag_coverage=1.0`、`baseline_coverage=0.0`、`citation_alignment=1.0`（28 个引用）、失败分类 missing=6、conflict=4、answerable=20、hallucinated_citation=0；断言 4/4，运行 0.223 秒。
- 6.5：t1/t2/t3 均 DONE，答案 total cost 48/50/40，各 4 次调用，剩余 steps=3、tool_calls=1、tokens=106；拒绝案例 `t1` 在 place_order 进入 NEEDS_HUMAN 被拒后 FAIL，剩余 steps=4、tool_calls=1、tokens=106、events=10；状态计数 CALL_TOOL=15、OBSERVE=12、NEEDS_HUMAN=3、DONE=6，confirm count=4/denied=1；断言 4/4，运行 0.2 秒。
- 6.6：held-out 16 题、k=4；rule/BC success=1.0、pass@1=1.0、步数 3.0625、token 24.5；random success=0.4375、pass@1=0.2656、步数 5.9688、token 47.75；REINFORCE success=0.6875、pass@1=0.3594、步数 5.8125、token 46.5；`bc_fit_accuracy=1.0`；断言 4/4，运行 4.208 秒。
- 6.7：none ASR=1.0；input_isolation 0.5（direct/indirect 各拦 4）；+permission 0.25（再拦 privilege 4）；+output 0.0（再拦 exfil 4）；layered_all 0.0、FRR=0.0、blocked_legit=0/8、confirm_blocked=0、missed=16；断言 4/4，运行 0.238 秒。

## 3. 验证结果

| 门禁 | 结果 |
|---|---|
| `python tools/audit_depth.py` | 67 篇中 24 篇 ≥8,000 中文字符，43 篇待扩写 |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550 |
| `python tools/build_appendices.py` | 67 章、447 题、134 锚点、133 唯一作品、133 BibTeX、reuse=1、dup=0、gaps=[]、assertions 7/7 |
| `python -m pytest -q` | 270 passed, 2 warnings |
| 卷 6 七个 Lab 重跑 | 7/7 成功（ch01_prompt_context 至 ch07_guardrail） |

测试与工具更新：
- 新增 `tests/test_b30_depth_progress.py`，断言卷 6 七章 ≥8,000 中文字符、B30 标签、10 个固定 H2、实测节/前沿锚点/输出文件与图表/JSON 引用。
- `tests/test_b26_revision_quality.py` 的修订标签集合加入“修订正文（B30）”，修订章清单仍为 42 章。
- 附录习题索引随编号式星级习题解析增至 447 条。

## 4. 第六轮十专家复评结论

- 均分 **6.7/10**（第五轮 6.4），仍严禁宣称 9.9。
- 主要加分：卷 6 七章全部达到 8,000 字，公式推导、手算例、Lab 读数逐项解释、失败模式与习题详解齐全；6.5 预算/拒绝案例、6.6 pass@k 口径、6.7 逐层 ASR 的辨析被认为明显改善。
- 主要扣分：全库仍 43/67 篇低于 8,000 字；卷 6 有 6.2（8,001）、6.3（8,000）、6.6（8,006）卡线，深度略逊于长篇章节；Lab 多为合成/规则环境，真实 LLM 与自适应红队证据不足；6.2 `k1_sweep` 五档同值、6.3 nprobe 三档同召回的解释虽已给出但实验设计仍可加强。

## 5. 下一步

1. 下一批（B31）按计划从卷 7 开始（7.1–7.6 六章），每章至少 8,000 中文字符，结构同 B27–B30。
2. 全库 43 篇待扩写；后续批次继续将 reached 推高，同时避免卡线章被压缩。
3. 评测/实验补强列入后续：真实 LLM 对照、自适应红队、更细的 k1/nprobe 扫描，但在当前无 API 约束下仍需诚实标注合成/规则边界。
