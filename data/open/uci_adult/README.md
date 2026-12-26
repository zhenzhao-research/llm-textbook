# UCI Adult（Census Income）

- **来源**：UCI Machine Learning Repository，Adult [Dataset]，Donated 1996-04-30。
- **引用**：Becker, B. & Kohavi, R. (1996). Adult [Dataset]. UCI Machine Learning Repository. DOI: 10.24432/C5XW20。
- **许可**：Creative Commons Attribution 4.0 International（CC BY 4.0），随文引用与署名即可再分发与改编；数据集页面：https://archive.ics.uci.edu/dataset/2/adult
- **本仓库文件**：`adult-all.csv`（5,277,365 字节，SHA-256 `21e0ea2f925a00338929a8c86c27354c72ac1c79819bcca81c7d91c3d64218c2`）；`adult.names`（5,229 字节，SHA-256 `c248284c0b5de30c9e1958d6cdd168a34a654758b620e68f46aefa83fc0a576a`）。
- **来源与预处理说明**：`adult-all.csv` 取自 jbrownlee/Datasets 的 `adult-all.csv` 镜像（https://raw.githubusercontent.com/jbrownlee/Datasets/master/adult-all.csv），把 UCI `adult.data`（32,561 行）与 `adult.test`（16,281 行）合并为无表头 CSV（48,842 行、15 列），目标列为 `<=50K` / `>50K`。本仓库未改动该镜像的行内容；分类缺失值仍为 `?`，由 Lab 的 OneHotEncoder 作为未知类别处理。
- **官方文件字段级核对（B47 补齐）**：`official/adult.data`（3,974,305 字节，SHA-256 `5b00264637dbfec36bdeaab5676b0b309ff9eb788d63554ca0a249491c86603d`）与 `official/adult.test`（2,003,153 字节，SHA-256 `a2a9044bc167a35b2361efbabec64e89d69ce82d9790d2980119aac5fd7e9c05`）来自 UCI 原始文件（https://archive.ics.uci.edu/ml/machine-learning-databases/adult/）。`tools/audit_open_data.py` 按字段逐项 strip、跳过 `|1x3 Cross validator` 注释行、去掉 `adult.test` 标签末尾句点后，把 48,842 行与镜像 `adult-all.csv` 逐字段比较：行数相等、字段数差异 0、字段值差异 0、`exact_equal_after_normalization=true`（见 `outputs/vApp/b47_open_data_audit.json` 的 `adult_official_diff`）。这是**字段级规范化后的逐项一致**，不是逐字节一致。
- **核验边界**：官方文件比对只证明本仓库镜像与这两份 UCI 文件在规范化后逐字段相同，不证明镜像上游长期不变，也不证明 Adult 数据适合某个业务。
- **字段与任务**：年龄、工作类型、fnlwgt、教育、教育年限、婚姻、职业、关系、种族、性别、资本收益/损失、每周工时、原籍国；二分类任务为年收入是否超过 50K（正例 11,687 / 48,842 = 23.93%）。
- **用途与边界**：用于 B46 的 prevalence-shift 校准与自适应重训机制探针（锚点 `kothandaraman2026paar`，章 9.1）；仅为人口普查表格数据，**不是欺诈交易数据**，不能据此声称复现 PAAR 的 BAF/FDH 合成欺诈结果。数据可能含人口属性与历史社会偏见；仅做教学机制验证，不做敏感属性公平性结论。
