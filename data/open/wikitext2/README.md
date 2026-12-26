# WikiText-2 raw excerpt (open dataset)

- Source: `Salesforce/wikitext`, config `wikitext-2-raw-v1`, split `train`.
- URL: https://huggingface.co/datasets/Salesforce/wikitext
- Source parquet: `wikitext-2-raw-v1/train-00000-of-00001.parquet`
- Source parquet SHA-256: `e83889baabc497075506f91975be5fac0d45c5290b6b20582c8cd1e853d0c9f7`
- Excerpt: first 8,000 rows concatenated verbatim as UTF-8 text (including blank rows), 2,354,946 characters, 5,223 non-empty lines.
- Excerpt SHA-256: `4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b`
- License: Creative Commons Attribution-ShareAlike 3.0 Unported (CC BY-SA 3.0), per dataset card.
- Note: this file is a deterministic excerpt for offline CPU teaching labs; attribution and share-alike terms follow the source dataset.

## 用途与边界（B40 补充）

- 仅用于离线 CPU 教学 Lab 的确定性复核（分词/CLM/MLM/FIM/packing/稳定性/裁剪）；不用于训练或发布通用模型。
- 本仓库**未做全量 PII、毒性、偏见、版权逐条扫描或法务级许可审核**；WikiText-2 源自维基百科文本，节选中可能包含人名、日期、地名、争议性表述或攻击性语言。Lab 只统计语言建模损失，不将其输出视为内容安全结论。
- 若需再分发或用于产品/对外材料，请保留来源、节选 SHA-256、CC BY-SA 3.0 署名与相同方式共享条款，并自行完成 PII/内容合规与法律复核。

## 固定 200 段启发式抽检（B41 补充）

- 脚本：`python tools/audit_wikitext_sample.py`；输出：`outputs/vApp/wikitext_sample_audit.json`。
- 抽样规则：按原文行序取长度 ≥120 字符的前 200 行（确定性，无随机），共 149,290 字符。
- 结果：`email_like`、`url_like`、`ipv4_like`、`phone_like`、`explicit_term_like` 五类正则/词干命中数均为 0；输出的 `segments_with_hits=0`。
- 边界：这是**启发式正则统计**，不是人工逐条审读，也不能证明数据集无 PII、无毒性、无偏见或无版权风险；它只提供一个可复算的抽检入口，不能替代法务级审核。
