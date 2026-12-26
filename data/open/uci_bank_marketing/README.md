# UCI Bank Marketing（电话营销定期存款）

- **来源**：UCI Machine Learning Repository，Bank Marketing [Dataset]，Donated 2012-02-13。
- **引用**：Moro, S., Rita, P., & Cortez, P. (2014). Bank Marketing [Dataset]. UCI Machine Learning Repository. DOI: 10.24432/C5K306。
- **许可**：Creative Commons Attribution 4.0 International（CC BY 4.0）；数据集页面：https://archive.ics.uci.edu/dataset/222/bank+marketing
- **本仓库文件**：`bank-additional-full.csv`（5,834,924 字节，SHA-256 `74adfc578bf77a7ff4bb1ba4a9f8709d9e3c6907342959c2c8416847e0afb4d8`）；`bank-additional-names.txt`（5,458 字节，SHA-256 `10045462a4c026f858dffa159370c4270510230c1fc63c6c91ca51bba4b3df26`）。
- **来源与预处理**：从 UCI 原始 `bank-additional.zip` 解压 `bank-additional/bank-additional-full.csv` 与 `bank-additional/bank-additional-names.txt`，未改内容；CSV 分隔符为 `;`，41,188 行、21 列（20 个特征 + `y`），正例 `yes` 4,640 / 41,188 = 11.27%。
- **用途与边界**：用于公开数据试点的 prevalence-shift 校准与自适应重训机制探针（锚点 `kothandaraman2026paar`，章 9.1）；为银行电话营销表格数据，**不是欺诈交易数据**，不能据此声称复现 PAAR 的 BAF/FDH 结果。仅做教学机制验证。
