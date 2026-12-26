# 卷 1 前沿快照（v2.3）— Transformer 与注意力

## 版头

- 截至日期：2026-12
- 负责人：卷 1 责任人（B0/B1.1 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-03-25（FAST 章 90 天窗口；STABLE 章最迟 2027-06-23）
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 1.1 语言模型目标：`das2026tree`（arXiv:2611.23093，2026-11-17，B）用层次 tree-gram 把 n-gram 写成受控容量近似；`magnusson2026count`（arXiv:2610.20456，2026-10-14，B）把 n-gram 计数存主机内存、加权 LM unembedding，主张固定算力下改善验证 loss 并支持免训练域适应。
- 1.2 分词与词表：`alqahtani2026tokenizers`（EACL 2026，arXiv:2601.13260，2026-01-19，A）把 tokenizer 提升为核心设计决策；`smith2026expansion`（arXiv:2607.15232，2026-07-16，B）给出延续旧 BPE merges 的词表原位扩展、精确子 token 分解与嵌入初始化。
- 1.3 注意力：`lai2026msa2`（arXiv:2612.07395，2026-12-04，B）与 `kubicek2026lsa`（arXiv:2610.42147，2026-10-30，B）把稀疏注意力的评价推向硬件效率、索引器成本与端到端吞吐。
- 1.4 位置编码：`zhu2026rirope`（arXiv:2611.37952，2026-11-27，B）为稀疏注意力做查询相关的位置重编号；`zilberman2026decay`（arXiv:2612.34444，2026-12-21，B）分析 RoPE 内积长程极限，挑战“自动衰减到 0”的说法。
- 1.5 Block 与归一化：`kanavalau2026tapernorm`（arXiv:2602.10408，2026-02-11，B）讨论内部归一化的渐退与最终归一化的尺度锚定；`trochelmann2026kitenorm`（NeurIPS 2026，arXiv:2611.12729，2026-11-09，A）以方差正则化与残差缩放让 Post-LN 重新可规模化。
- 1.6 从零训练：`joseph2026minigpt`（arXiv:2605.17398，2026-05-17，B）提供 GPT 训练闭环的独立实现对照；`teke2026ufakzeka`（arXiv:2609.25081，2026-09-18，B）报告 151M 土耳其语模型从零训练并强调 seed 方差与配方差异同量级。
- 1.7 解码：`wang2026decoding`（ACM SIGKDD Explorations Newsletter 28(1)，arXiv:2608.14797，2026-08-14，B）综述 token 级、序列级与并行解码三范式；`zenn2026likely`（arXiv:2606.27359，2026-06-25，B）指出序列概率与正确性的关系随解码方法和重复作答而不稳定。
- 本卷 7 章共 14 条锚点（15 条中 1.3 为 B0 既有，新增 12 条）；全部在 18 个月窗口内，且每章至少 1 条在 12 个月窗口内（核对日 2026-12-25）。

## 3 个争议

1. **n-gram/计数路线是否只是教学对照**：tree-gram 与 COUNT 把 n-gram 从“被 Transformer 取代的历史”改写为可控容量近似与主机内存资源路线；反方认为其容量/工程上限仍不足以挑战大规模端到端模型。教材处理：保留 1.1 作为目标与度量主线，前沿只进“争议”框，不把预印本结论写成普适替代。
2. **Tokenizer 应该固定为预处理还是与模型联合设计**：立场论文要求把语言、领域、跨语言公平与部署纳入 tokenizer 设计；词表扩展工作显示改词表需要精确分解、嵌入初始化和继续训练。反方担忧频繁改词表破坏可复现性与旧能力。教材处理：1.2 把合并定义与设计取舍分开写。
3. **位置编码与训练稳定性是否有“银弹”**：RoPE 的长程衰减不是自动定理，长度外推还依赖重编号/训练/注意力预算；Post-LN 经方差正则化后又在大规模上显示竞争力。教材处理：1.4/1.5 不写“RoPE 自动外推”“Post-LN 已过时”这类单向结论。

## 2 个可能被推翻的判断

1. 判断：n-gram 与计数方法只适合作为 1.1 的历史铺垫，不能进入现代模型主路线。｜依据：`das2026tree` 与 `magnusson2026count` 给出层次组合与主机内存计数的新路线。｜推翻信号：大规模端到端主模型系统采用计数/树模型并报告可复现的通用能力收益；或这些结果在独立复现中消失。｜若推翻修改：1.1 增加“计数路线复兴”小节与 CPU 复现实验，更新本文件与 `coverage.yaml`。
2. 判断：RoPE 的长程内积衰减是结构内置性质，模型因此天然偏好近处 token。｜依据：`zilberman2026decay` 指出随机模型下长程内积只趋于均值 0、幅度按 \(d^{-1/2}\) 缩小，不趋于 0。｜推翻信号：后续工作证明实际训练后的 Q/K 投影在标准目标下必然使长程注意力权重指数衰减（而非依赖具体头与训练）。｜若推翻修改：1.4 的“争议边界”段与 3.5 长上下文节同步改写。

## 观察项（未核验）

- 1.2 的 B 类章节尚无 C 级官方技术报告/模型卡槽位；`alqahtani2026tokenizers`（A 级/EACL）与 `smith2026expansion`（B 级）满足配额，但下一轮可检索官方 tokenizer 规范/模型卡作为 C 级补充。
- 1.4 的 RoPE 长程极限分析（`zilberman2026decay`）与 1.5 的 KiteNorm 规模结果均来自 2026 预印本/会议，尚未做独立复现；仅作争议，不进 Lab 默认数值。
- 1.6 的单 seed 方差提醒（`teke2026ufakzeka`）需要在后续 B1.x 多 seed 实验设计中复核，不在本章 1M 级 Lab 外推。
- 1.1 的两条预印本尚未查找到官方代码仓库；作为观察项，不列入学生必做实验。

## 豁免说明

本卷无豁免章。1.1/1.2/1.4/1.5/1.6/1.7 与 B0 的 1.3 均为 required；1.1/1.3/1.4 为 A 类，1.2/1.5/1.6/1.7 为 B 类（与 v2.3 卷 1 的 3 A / 4 B 分档一致）， freshness 仅 1.6/1.7 为 FAST。

## 本卷学生延伸阅读 3–5 条

1. Vaswani et al. (2017), *Attention Is All You Need*.
2. Dao et al. (2022), *FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness*.
3. Su et al. (2021), *RoFormer: Enhanced Transformer with Rotary Position Embedding*.
4. Sennrich, Haddow & Birch (2016), *Neural Machine Translation of Rare Words with Subword Units*.
5. Xiong et al. (2020), *On Layer Normalization in the Transformer Architecture*.