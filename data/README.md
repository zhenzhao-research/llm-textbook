# data/ — 数据文件说明

本仓库的 `data/` 分为两类，许可边界不同；**公开开源不等于对第三方数据重新许可**。

## 1. 教学整理数据（本目录根下的两份 CSV）

| 文件 | 规模 | 来源与用途 |
|---|---|---|
| `scaling_points_chinchilla.csv` | 244 条数据行（另 1 行表头） | Hoffmann 等（2022）《Training Compute-Optimal Large Language Models》Figure 4 散点；按 Besiroglu 等（2024）Epoch AI replication（arXiv:2404.10102）的数字化口径整理；每行含 `source`、`source_url`、`figure`、`model_params`、`training_tokens`、`loss`、`train_flops`、`digitization_note`。用于 2.7 章 Scaling Laws 教学复算，loss 读数误差约 ±0.01–0.02。 |
| `scaling_published_coefficients.csv` | 15 条数据行（另 1 行表头） | Hoffmann 等（2022）Appendix D.2 Eq. (10) 与 Table 2、Kaplan 等 Table 5/6 的公开对照系数；字段含 `source`、`source_url`、`location`、`quantity`、`value`、`unit`、`notes`。仅作教学对照。 |

**许可口径**：这两份 CSV 是依据公开论文与 Epoch AI replication 整理的教学数据表，**不是 `data/open/` 下带独立数据卡的第三方数据集**。本项目对其中新增的整理、注释与字段编排部分按 **CC BY-NC-SA 4.0** 提供；完整文献引用见第 4 节。上游论文、Epoch AI replication 及任何第三方内容仍归各自权利人，**不因本仓库的 CC BY-NC-SA 4.0 或 MIT 许可而重新许可**；如上游条款更严格，以上游条款为准。商业使用或再分发前请自行核对上游条款与引用要求。

引用时请保留 CSV 内的 `source` / `source_url` / `digitization_note`，并注明 Hoffmann 等（2022）与 Epoch AI replication（arXiv:2404.10102）。如权利人认为某条数据不宜分发，请按 `SECURITY.md` 或仓库 Issue 模板联系，我们会核实后移除/更新。

## 2. 第三方公开数据集（`data/open/`）

`data/open/` 下的 UCI Adult/Bank/SMS、WikiText-2、HC3、CODS 2025、LongPIBench、prompt-injections、SmolLM2-135M 等数据集与来源卡，遵循各自 `README.md` / `DATA_CARD.md` 的原始许可，详见 `data/open/README.md` 与 `NOTICE`。

## 3. 与本项目许可文件的关系

- 根 `LICENSE` 第 3 节明确列出本文件与上述两份 CSV 的归属；
- 代码（`llmbook/`、`labs/`、`projects/`、`tools/`、`tests/`、`publication/*.py` 等）仍为 MIT；
- 文档、正文、图表、审稿与法务记录按根 `LICENSE` 第 1 节 CC BY-NC-SA 4.0。

> 本说明为开源发布口径说明，不是法律意见；正式出版或商业使用前请咨询具备资质的真实律师。
## 4. 引用与来源（完整文献）

- Hoffmann, J., Borgeaud, S., Mensch, A., et al. (2022). *Training Compute-Optimal Large Language Models*. arXiv:2203.15556. https://arxiv.org/abs/2203.15556
- Kaplan, J., McCandlish, S., Henighan, T., et al. (2020). *Scaling Laws for Neural Language Models*. arXiv:2001.08361. https://arxiv.org/abs/2001.08361
- Besiroglu, T., Erdil, E., Barnett, M., & You, J. (2024). *Chinchilla Scaling: A replication attempt*. arXiv:2404.10102. https://arxiv.org/abs/2404.10102

上述题录已按 arXiv 官方元数据核对（核对日期 2026-12-27）；引用时请保留原文与 arXiv 链接。
