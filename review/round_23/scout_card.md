# 外部实践卡 — 大模型教科书 v2.3-E1 电子教学版（v2.3.2 新评审轮） v2.3-E1

- 日期：2026-12-28
- 角色：外部实践侦察官（模拟）
- 审稿范围：全文（67 章正文、68 个 CPU Lab、10 个卷末项目、附录 A–J、教师用书、8 册补充练习册与公开电子教学版发布包）
- 检索方式：联网检索（公开网页与论文；检索时间为 2026-12-28）
- 联网豁免：否
- 联网豁免原因：不适用
- 检索日期：2026-12-28

## 1. 检索式与覆盖

| 来源类别 | 检索式 | 是否覆盖 | 说明 |
|---|---|---|---|
| 官方文档 / 标准 / 公告 | `Stanford CS336 Language Modeling from Scratch official course website 2025` | 是 | 命中 Stanford CS336 官方课程页（2025 归档页与 Stanford Online 课程页）；另检索 MIT Professional Education 官方课程表 PDF |
| 行业文章 / 实践报告 | `industry LLM curriculum syllabus 2025 engineering training large language models course` | 部分 | 命中高校/培训机构的课程大纲与短期课程表；未查到可独立验证的行业统一课程标准，不采用营销类二手文章作为 A/B 证据 |
| 开源仓库 / 现成教材或模板 | `github stanford-cs336 spring2025-lectures` | 是 | 命中 Stanford CS336 官方讲义仓库 `https://github.com/stanford-cs336/spring2025-lectures`（经官方课程页与公开检索结果交叉指向）与 Hugging Face LLM Course 官方学习页 |
| 教材 / 学术文献 | `arxiv teaching large language models course curriculum paper` | 是 | 命中 Charles University 的 LLM 课程教学论文 arXiv:2407.19798、两段式 ML→LLM 课程设计论文 arXiv:2512.05167，以及多篇 LLM 教学实践论文 |

## 2. 有效来源

| 编号 | 来源标题 | URL | 访问日期 | 证据等级（A/B/C） | 采纳/改造/拒绝 | 适用边界 |
|---|---|---|---|---|---|---|
| S-01 | Stanford CS336: Language Modeling from Scratch (Spring 2025 官方课程页) | `http://cs336.stanford.edu/spring2025/index.html` | 2026-12-28 | A | 采纳 | 研究生级、从零实现语言模型全流程；以 GPU 训练与系统实验为主，不能直接替代本教材的 CPU-only 约束；采纳其“从零实现 + 全流程数据/训练/评测”课程主线与资源核算意识 |
| S-02 | Stanford CS336: Language Modeling from Scratch（Stanford Online 官方页） | `https://online.stanford.edu/courses/cs336-language-modeling-scratch` | 2026-12-28 | A | 采纳 | 官方课程说明与 5 学分课程定位；用于核对“从数据收集、Transformer 构建、训练到部署前评估”的课程覆盖边界 |
| S-03 | Stanford CS336 Spring 2025 官方讲义仓库 | `https://github.com/stanford-cs336/spring2025-lectures` | 2026-12-28 | A | 改造 | 开源课程材料可作课程组织与作业设计参考；其内容与版本随学期变化，只作实践参照，不把外部仓库代码或讲义直接纳入本教材许可范围 |
| S-04 | Hugging Face LLM Course（官方学习页） | `https://huggingface.co/learn/llm-course/zh-TW/chapter1/1` | 2026-12-28 | B | 改造 | 面向 Transformer 库使用与微调的开放课程，覆盖广但偏“调用库”而非从零实现；用于对照本教材的“从零 CPU 实现 + 可复现实验”定位，不照搬其工具链 |
| S-05 | Teaching LLMs at Charles University: Assignments and Activities（arXiv:2407.19798） | `https://arxiv.org/html/2407.19798` | 2026-12-28 | B | 采纳 | 13 次课程的可选课教学报告，含作业、课堂测验与论文讨论；样本为单校单年课程，不能外推为学习效果因果证据；用于对照作业/活动多样性与课程更新机制 |
| S-06 | Bridging Traditional Machine Learning and Large Language Models: A Two-Part Course Design for Modern AI Education（arXiv:2512.05167） | `https://arxiv.org/html/2512.05167v1` | 2026-12-28 | C | 改造 | 预印本课程设计报告，提出基础 ML + LLM 应用两段式结构；未见长期学习效果对照数据，仅作课程衔接与 RAG/Agent 覆盖的参照 |
| S-07 | 《大语言模型通识》课程教学大纲（南京工程学院，2025-12-09） | `https://sce.njit.edu.cn/info/1241/3785.htm` | 2026-12-28 | B | 改造 | 2 学分/32 学时研究生选修课，覆盖 Transformer、预训练、提示工程、Agent、RAG 与伦理；学时与深度均低于本教材，仅作高校课程主题覆盖对照 |
| S-08 | MIT Professional Education: AI System Architecture and Large Language Model Applications（2025-07 课程表） | `https://professional.mit.edu/sites/default/files/course-schedules/MIT%20AILLM%20Schedule_July%202025.pdf` | 2026-12-28 | B | 改造 | 高管短訓课程表，偏系统架构、Agent、RAG 与评估；只作产业培训主题覆盖对照，不能作为学术教材严谨性标杆 |

## 3. 未查到 / 未核实项

- 未查到可公开验证、覆盖“大模型教材”全领域的统一行业课程标准；行业类检索得到的多为高校课程大纲、培训机构课程页或媒体转述，未作为 A/B 证据采纳。
- 未检索到针对本教材同类开源项目的真实外部读者学习效果对照研究（如随机对照、长期跟踪）；本教材的 1000 名合成读者与 50 席模拟彩排均不能替代真实外部验证。
- 外部来源的许可条款、课程版本与具体作业内容未逐页核验；引用只用于课程结构与主题覆盖对照，不作为正文知识点正确性的唯一依据。
- 外部来源页面可能在访问日期后变更；本卡只记录 2026-12-28 的检索结果。

## 4. 对教材与发布的影响

- 本教材的“从零实现、CPU-only、可复现实验”与 S-01/S-02/S-03 的“from scratch”主线一致；与 S-04 的“库调用型”课程形成差异，定位清楚。
- 外部课程普遍覆盖“数据—预训练—对齐—系统/推理—评测—应用”全链路；本教材 67 章与 10 个卷末项目覆盖更宽，但真实外部教学验证仍为 0，公开页应继续保持“模拟审稿/模拟读者”限定语。
- S-05/S-06/S-07 均强调作业、项目与课堂活动；本教材已有 68 个 CPU Lab、619 道原习题、8 册补充练习册与 10 个卷末项目，建议后续真实试点重点验证“章节 Lab 的低成本可完成性”与教师备课负担，而不是再增加同类习题数量。
- 本轮外部检索不改变本轮审稿的模拟边界：所有审稿角色与彩排席位仍为模拟，真实外部读者/机构数量仍为 0。

## 5. 给 T1/T13/T15/T16 的建议

- T1（学科作者）：保持“从零实现 + 资源核算 + 可复现”的差异化主线；在教师用书或前言中明确与库调用型课程（S-04）的互补关系，避免读者误以为学完即可直接替代工程框架实践。
- T13（出版技术）：发布包说明中继续保留“非正式出版、模拟审稿、模拟法务”声明；对外部链接/引用只标明出处，不宣称已获外部机构认证。
- T15（版权与合规）：外部课程与仓库仅用于结构对照，不拷贝其代码/讲义/图表；继续核查正文引用与图表来源的许可边界，尤其是来自外部课程的术语与作业形式。
- T16（元审稿人）：将“真实外部验证=0、外部来源只作结构参照”写入阶段 9 结论；若未来开展真实试点，应单独立项并记录真实读者数量与机构，不得回溯性改写本轮模拟记录。
