# 外部实践卡 — 大模型教科书 v2.3-E1 电子教学版（v2.5.2 全书通审）

- 日期：2026-12-28
- 角色：外部实践侦察官（模拟）
- 审稿范围：全文（67 章、68 个 CPU Lab、10 个卷末项目、附录 A–J、教师用书、8 册补充练习册）＋ E1 公开电子教学版发布资产
- 检索方式：联网检索（公开网页与论文；检索与复核时间 2026-12-28）
- 联网豁免：否
- 联网豁免原因：不适用
- 检索日期：2026-12-28

## 1. 检索式与覆盖

| 来源类别 | 检索式 | 是否覆盖 | 说明 |
|---|---|---|---|
| 官方文档 / 标准 / 公告 | `Stanford CS336 Language Modeling from Scratch spring 2025 official course website` | 是 | 本轮复核命中 Stanford CS336 Spring 2025 官方课程页与 Stanford Online 课程页；另沿用 MIT Professional Education 官方课程表检索记录 |
| 行业文章 / 实践报告 | `industry LLM curriculum syllabus 2025 engineering training large language models course` | 部分 | 命中高校/培训机构课程大纲；未查到可独立验证的行业统一课程标准，不将营销类二手文章作为 A/B 证据 |
| 开源仓库 / 现成教材或模板 | `github stanford-cs336 spring2025-lectures` | 是 | 命中 Stanford CS336 官方讲义仓库；另参照 Hugging Face LLM Course 官方学习页 |
| 教材 / 学术文献 | `"Teaching LLMs at Charles University" arXiv 2407.19798`；`"Bridging Traditional Machine Learning and Large Language Models" arXiv 2512.05167` | 是 | 本轮复核两篇 arXiv 页面与摘要；均为课程设计/教学报告，不等同学习效果因果证据 |

## 2. 有效来源

| 编号 | 来源标题 | URL | 访问日期 | 证据等级（A/B/C） | 采纳/改造/拒绝 | 适用边界 |
|---|---|---|---|---|---|---|
| S-01 | Stanford CS336: Language Modeling from Scratch (Spring 2025 官方课程页) | `http://cs336.stanford.edu/spring2025/index.html` | 2026-12-28 | A | 采纳 | 研究生级、从零实现语言模型全流程；以 GPU 训练与系统实验为主，不能直接替代本教材的 CPU-only 约束；采纳其“从零实现 + 全流程数据/训练/评测”主线 |
| S-02 | Stanford CS336: Language Modeling from Scratch（Stanford Online 官方页） | `https://online.stanford.edu/courses/cs336-language-modeling-scratch` | 2026-12-28 | A | 采纳 | 官方课程说明与 5 学分课程定位；用于核对课程覆盖边界 |
| S-03 | Stanford CS336 Spring 2025 官方讲义仓库 | `https://github.com/stanford-cs336/spring2025-lectures` | 2026-12-28 | A | 改造 | 开源课程材料可作课程组织参考；不把外部仓库代码或讲义纳入本教材许可范围 |
| S-04 | Hugging Face LLM Course（官方学习页） | `https://huggingface.co/learn/llm-course/zh-TW/chapter1/1` | 2026-12-28 | B | 改造 | 偏 Transformer 库使用与微调；用于对照本教材“从零 CPU 实现 + 可复现实验”的定位，不照搬其工具链 |
| S-05 | Teaching LLMs at Charles University: Assignments and Activities（arXiv:2407.19798） | `https://arxiv.org/abs/2407.19798` | 2026-12-28 | B | 采纳 | 单校可选课教学报告，含 13 次课程、作业与课堂活动；样本有限，不能外推学习效果；用于对照作业/活动多样性 |
| S-06 | Bridging Traditional Machine Learning and Large Language Models: A Two-Part Course Design for Modern AI Education（arXiv:2512.05167） | `https://arxiv.org/abs/2512.05167` | 2026-12-28 | C | 改造 | 预印本/会议课程设计报告，提出基础 ML + LLM 应用两段式结构；未见长期学习效果对照数据，仅作课程衔接参照 |
| S-07 | 《大语言模型通识》课程教学大纲（南京工程学院，2025-12-09） | `https://sce.njit.edu.cn/info/1241/3785.htm` | 2026-12-28 | B | 改造 | 2 学分/32 学时研究生选修课；学时与深度低于本教材，仅作高校课程主题覆盖对照 |
| S-08 | MIT Professional Education: AI System Architecture and Large Language Model Applications（2025-07 课程表） | `https://professional.mit.edu/sites/default/files/course-schedules/MIT%20AILLM%20Schedule_July%202025.pdf` | 2026-12-28 | B | 改造 | 高管短期课程表，偏系统架构、Agent、RAG 与评估；只作产业培训主题覆盖对照 |

## 3. 未查到 / 未核实项

- 未查到可公开验证、覆盖“大模型教材”全领域的统一行业课程标准；行业类检索得到的多为高校课程大纲、培训机构课程页或媒体转述，未作为 A/B 证据采纳。
- 未查到针对本教材同类开源项目的真实外部读者学习效果对照研究（如随机对照、长期跟踪）；本教材的模拟读者与模拟彩排均不能替代真实外部验证。
- 外部来源的许可条款、课程版本与具体作业内容未逐页核验；S-07/S-08 沿用同日检索记录，未在 v2.5.2 本轮逐页重新打开；引用只用于课程结构与主题覆盖对照。
- 外部来源页面可能在访问日期后变更；本卡只记录 2026-12-28 的检索/复核结果。

## 4. 对教材与发布的影响

- 本教材“从零实现、CPU-only、可复现实验”与 S-01/S-02/S-03 的“from scratch”主线一致；与 S-04 的库调用型课程形成差异，定位清楚。
- 外部课程普遍覆盖“数据—预训练—对齐—系统/推理—评测—应用”全链路；本教材 67 章与 10 个卷末项目覆盖更宽，但真实外部教学验证仍为 0，公开页应继续保持模拟边界。
- S-05/S-06/S-07 强调作业、项目与课堂活动；本教材已有 68 个 CPU Lab、619 道原题、8 册补充练习册与 10 个项目，建议真实试点重点验证章节 Lab 的低成本可完成性与教师备课负担。
- 本轮外部检索不改变模拟审稿边界：所有审稿角色与彩排席位仍为模拟，真实外部读者/机构数量仍为 0。

## 5. 给 T1/T13/T15/T16 的建议

- T1（学科作者）：保持“从零实现 + 资源核算 + 可复现”差异化主线；在教师用书或前言中明确与库调用型课程的互补关系。
- T13（出版技术）：发布说明继续保留非正式出版、模拟审稿、模拟法务边界；按 v2.5.2 单一声明制度注入统一「生成与审阅说明」，不要用旧轮次/席位口号替代。
- T15（版权与合规）：外部课程与仓库仅用于结构对照，不拷贝其代码/讲义/图表；继续核查正文引用与图表来源的许可边界。
- T16（元审稿人）：把“真实外部验证=0、外部来源只作结构参照”写入阶段 9 结论；若未来开展真实试点，应单独立项并记录真实读者数量与机构，不得回溯性改写本轮模拟记录。