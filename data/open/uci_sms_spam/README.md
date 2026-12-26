# UCI SMS Spam Collection（短信垃圾/正常消息）

- **来源**：UCI Machine Learning Repository，SMS Spam Collection [Dataset]，Donated 2012-06-21。
- **引用**：Almeida, T. & Hidalgo, J. (2011). SMS Spam Collection [Dataset]. UCI Machine Learning Repository. DOI: 10.24432/C5CC84。
- **许可**：Creative Commons Attribution 4.0 International（CC BY 4.0）；数据集页面：https://archive.ics.uci.edu/dataset/228/sms+spam+collection
- **本仓库文件**：`SMSSpamCollection`（477,907 字节，SHA-256 `7d039a24a6083ed9ef0f806ebad56bbb976e3aeb8de05669173bfdc4996c239d`）；`readme.txt`（5,868 字节，SHA-256 `8753cd2d3cab68f80c8257851b8c2037778c267f55accb6fd1b5a2e32d36a84e`）。
- **来源与预处理**：从 UCI 原始 `smsspamcollection.zip` 解压 `SMSSpamCollection` 与 `readme`（保存为 `readme.txt`），未改内容；每行 `label<TAB>text`，共 5,574 行（ham 4,827 / spam 747 = 13.40% 正例）。
- **用途与边界**：用于公开数据试点的 data-frugal 机器遗忘机制探针（锚点 `sajith2026dfmu`，章 8.6）；为真实用户短信文本，含电话号码、广告语等潜在 PII/垃圾内容，仅做离线教学实验，不对外展示原始文本、不用于生产过滤；本探针不是 DFMU 模块重要性算法的复现，只做数据节约型重训/反演对照。
