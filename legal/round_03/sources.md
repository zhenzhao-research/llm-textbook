# 主要依据与检索入口（模拟法务 round_03）

> 本清单是模拟法务团队使用的材料索引，不是法律意见。外链仅作检索入口；未逐条抓取核验 2026 年最新修订/新规，正式出版或商用前请由真实律师核对现行有效文本。

## 一、仓库内文本（主要事实依据）

- `LICENSE`（SHA-256 `c1d685e7...`）、`NOTICE`（SHA-256 `9d93cb7f...`）、`LICENSES/MIT.txt`、`LICENSES/README.md`
- `README.md`、`CONTRIBUTING.md`、`SECURITY.md`、`AI_GENERATION_DISCLOSURE.md`、`CITATION.cff`
- `data/README.md`、`data/scaling_points_chinchilla.csv`（244 数据行）、`data/scaling_published_coefficients.csv`（15 数据行）
- `data/open/README.md` 与各数据卡：`data/open/prompt_injections/DATA_CARD.md`、`SOURCE_CARD.md`，`data/open/longpibench/`，`data/open/hc3/`，`data/open/uci_sms_spam/`
- `review/round_18/`、`review/round_19/`、`review/round_20/`、`review/round_21/`、`legal/round_01/`–`round_03/`（审阅记录与证据）
- E1 Release zip（SHA-256 `d898f5d3...`）内 `SHA256SUMS.txt`（95 行）、`README_交付清单.md`、`03_说明与许可/LICENSE`
- `pdffonts` 对 E1 PDF 的嵌入字体输出（见 `legal/round_02/evidence_log.csv` EV-L2-005 及本轮 LGL3-06）

## 二、开源许可与公共许可文本

- CC BY-NC-SA 4.0 法律文本：https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode
- CC BY 4.0 法律文本：https://creativecommons.org/licenses/by/4.0/legalcode
- MIT License：https://opensource.org/license/mit
- Apache License 2.0：https://www.apache.org/licenses/LICENSE-2.0
- deepset/prompt-injections 数据集页：https://huggingface.co/datasets/deepset/prompt-injections
- Epoch AI replication（arXiv:2404.10102）：https://arxiv.org/abs/2404.10102
- Hoffmann 等（2022）Training Compute-Optimal Large Language Models：https://arxiv.org/abs/2203.15556
- GitHub Site Policy（平台规则入口）：https://docs.github.com/en/site-policy

## 三、中国法律法规与监管文件（检索入口）

- 国家法律法规数据库（《中华人民共和国著作权法》《中华人民共和国民法典》《中华人民共和国个人信息保护法》等现行文本）：https://flk.npc.gov.cn/
- 国家互联网信息办公室（《生成式人工智能服务管理暂行办法》《互联网信息服务深度合成管理规定》等检索入口）：https://www.cac.gov.cn/

## 四、局限

- 本审阅未联系数据上游、未向任何机构发函、未做法律检索数据库付费检索、未核对 2026 年最新法规/案例；所有法律判断均以公开文本与通行开源实践为依据。
- 所有外链需由真实律师/出版方法务在正式出版前重新核验。