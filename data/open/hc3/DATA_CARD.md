# HC3 open_qa 公开子集数据卡

## 数据

- 数据集：`Hello-SimpleAI/HC3` 的 `open_qa.jsonl` 子集（Hello-SimpleAI 的 Human-ChatGPT Comparison Corpus）。
- 来源：https://huggingface.co/datasets/Hello-SimpleAI/HC3
- 本地文件：`data/open/hc3/open_qa.jsonl`，**2,910,828 字节**，**1,187 题**；每行含 `question`、`human_answers`（1 条/题）、`chatgpt_answers`（3 条/题）。
- 许可：**CC BY-SA 4.0**（HF 数据集 API `cardData.license` / tags `license:cc-by-sa-4.0`，2026-12-25 核验）。
- SHA-256：`4d968e1e1473cbdf5978024872768f0c6f27dacf681f35166dc191733dccd664`。
- 未下载全量 `all.jsonl`（约 73.7 MB）；只取 `open_qa` 子集，避免把其他域无必要地纳入仓库。

## 确定性预处理与切分

1. 对每题取第 1 条 `human_answers[0]` 与第 1 条 `chatgpt_answers[0]`，按空白折叠为单行字符串。
2. **长度匹配截断**：令共同长度 `m = min(len(human), len(chatgpt), 240)`；若 `m < 100` 丢弃该题；否则把两条答案都截到不超过 `m` 个字符（优先切在词边界），以减少 HC3 中 AI 答案普遍更长带来的长度捷径。匹配后共 **964 个有效配对**。
3. 按题随机打乱（`seed=52`）后切分：前 **764 对**训练（1,528 条）、接着 **100 对**验证（200 条）、接着 **100 对**测试（200 条）；每题只属于一个 split，人工=0 / ChatGPT=1 各半。
4. 基线实验用 Qwen2.5-1.5B-Instruct GGUF 对测试集 100 对（200 条 = 100 人工 + 100 AI）逐条改写。后续复核发现这实际是“双向改写”：FPR 变化混入了人工文本也被改写的分布偏移。严格协议保持 100 条人工文本原样、只改写 100 条 AI 文本，作为严格 AI-only paraphrase attack；另以 T5-base 作为第二改写器复核。

## 多 seed 与冷启动复核

- 数据切分保持不变：964 对有效配对、按题 764/100/100 对、测试 100 对 = 200 条（100 人工原样 + 100 AI 改写）。
- T5 第二改写器扩到 seed 53/54/55 三次采样（每次 100 条 AI 文本；100 条人工文本不动），并在冷启动无缓存模式下重生成 Qwen 200 条与 T5 三个 seed：Qwen 200/200 条与基线冻结缓存逐条一致，T5 seed 53 100/100 条与严格协议缓存逐条一致，干净检测器 `max_abs_diff=0.0`。
- Qwen2.5-1.5B 改写扩到 seed 52/53/54 三次采样：seed 52 冷启动重生成完整 200 条并只取 100 条 AI 位置对照严格协议 Qwen 指标（9 个字段 max abs diff 0.0）；seed 53/54 各改写 100 条 AI 文本，100 条人工文本在三次评估中始终原样（`human_unchanged_by_seed` 全 true）。
- 三 seed 稳定性：Qwen 三 seed 平均 AUROC gap 0.11065 / 0.11525 / 0.117425（均值 0.114442 ± 0.003459），集成 AUROC 0.8657 / 0.8592 / 0.8583；三 seed 均小于 T5 的最小 gap 0.194725，但 Qwen 攻击后排名跨 seed 不稳定（seed 52/54 集成第 1，seed 53 TF-IDF 第 1）。
- 仍不引入 HC3 其他子集；`open_qa` 单域、同题共享问题上下文、短答案丢弃 223 对（18.8%）的选择偏差仍在，不能称为分布匹配或全量 HC3；跨机器 / 跨 torch / 跨 CPU 版本的逐位确定性不作为指标。

## 用途与边界

- 用途：9.2 `shportko2026paraphrase` 的 **AI 文本检测改写攻击鲁棒性 CPU 机制试点**，对应锚点“微调 RoBERTa / Binoculars / 文本特征分析及其集成在改写攻击下的性能—鲁棒性两难”。
- **不是论文全量复现**：本仓库只做 HC3 `open_qa` 的长度匹配子集，Qwen2.5-1.5B 与 T5-base 两个改写器，严格 AI-only 与双向改写两种协议，三个检测器（TF-IDF 逻辑回归、风格特征随机森林、微调 DistilBERT）与概率平均集成；不是论文的 RoBERTa / Binoculars、8 个 LLM judge 或全量 HC3 / 多域实验。
- **检测器是代理实现**：DistilBERT-base-uncased（66M）只作为小型微调神经检测器代理，不声称等价于 RoBERTa；TF-IDF / 风格特征是轻量特征分析代理；集成是概率平均，不是论文的 Random Forest stacking。
- **改写质量**：基线实验只报告词 Jaccard、字符 3-gram Jaccard、长度比与空输出 / 完全重复计数；严格协议增补 `cross-encoder/nli-deberta-v3-xsmall` 双向 NLI（最小蕴含均值 Qwen 0.5269 / T5 0.5108，≥0.8 比例 0.48 / 0.43），但**仍无人评语义等价审查**，NLI 不是守恒概率或人评通过率；改写器可能改写失败、扩写或改变事实，必须把这些质量指标与检测指标一起读。
- **长度匹配边界**：匹配截断减少了长度线索，但没有让同题人工 / AI 答案完全相同；同题答案共享问题上下文，主题、标点和风格差异仍在。964 对中最终测试仅 100 题（200 条），置信区间较宽。
- **不能声称**：真实内容平台检测器鲁棒性、SOTA 检测器排名、跨域 / 跨语言泛化、所有改写攻击下的排名或生产部署结论；也不能把所用改写器当作攻击者上限。
- 数据合规：HC3 遵循 CC BY-SA 4.0（署名、相同方式共享）；数据可能含 PII / 敏感内容，未做逐条人工或法务审核；本仓库只做离线 CPU 机制验证，不再分发衍生版本。