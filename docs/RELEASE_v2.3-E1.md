# v2.3-E1 电子教学版（GitHub Release）

**发布日期**：2026-12-27  
**性质**：电子教学版（非正式出版）。无 ISBN，未经出版社三审三校。  
**生成与审阅说明**：见书内版本页与 [电子教学版说明](EDITION_E1_20261227.md)。

## 发布资产

| 资产 | 大小 | SHA-256 |
|---|---:|---|
| `llm-textbook_v2.3-E1_teaching-edition_A4.pdf` | 20,319,093 字节 | `0d96a60982dff737a5b7adb3c9846b8c81c6dd30409ae8fcfbbbbd30dd2a9473` |
| `llm-textbook_v2.3-E1_teaching-edition_20261227.zip` | 36,889,051 字节 | `a7eb38e5fa1f471e8c9114098146f431123ccd70b5dab529dfc33437618b9a4a` |
| `SHA256SUMS.txt` | — | 校验 PDF 与 zip 两个资产 |

> GitHub Release 资产名使用 ASCII 文件名以兼容下载链接与跨平台工具；zip 包内的 PDF、Markdown 与文档保留中文文件名（三个易重名的 README 为避免解压覆盖加了说明性后缀，详见包内 `README_交付清单.md`），SHA-256 按包内实际文件计算。

PDF 为 A4 版，页数、文件大小与 SHA-256 的权威记录见 [电子教学版说明](EDITION_E1_20261227.md)；PDF 元数据标题为“大模型教科书（v2.3-E1）电子教学版”。

完整 zip 包含：电子教学版 PDF、全本阅读版 Markdown（附 `plots/` 下 76 张 SVG 图，图片链接可直接打开）、版本说明与许可、许可引用的两份教学整理 CSV、构建脚本与源（含 LaTeX 源与 76 张 PNG 图）、交付清单与包内 `SHA256SUMS.txt`。包内各说明文件使用互不重名的文件名（如 `03_说明与许可/LICENSES/README_许可说明.md`、`03_说明与许可/data/README_数据说明.md`、`03_说明与许可/data/open/README_开放数据说明.md`），避免解压时同名覆盖；包内 `SHA256SUMS.txt` 覆盖全部内容文件（不含交付清单与 SHA 文件自身）。

## 本版内容

- 公开版本号 `v2.3-E1`，统一用于封面、版本页、页眉、封底、PDF 元数据与文件名。
- 67 章正文、68 个 CPU Lab、10 个卷末项目、附录 A–J、教师用书、8 册 256 道补充练习册（`补充练习册 1`–`补充练习册 8`）。
- 619 道原习题、公式、Lab 读数、图与附录 A–J 与 v2.3 定稿一致。
- 全本 Markdown、LaTeX 源与电子教学版 PDF 从同一批源文件构建。

按已确认方案，**不逐页加页脚声明**，页脚保持纯页码；「生成与审阅说明」统一放在书内版本页 1 处。

## 校验

```bash
sha256sum -c SHA256SUMS.txt
```

GitHub Release 的 `SHA256SUMS.txt` 校验 PDF 与 zip 两个 Release 资产（使用上面的 ASCII 文件名）；完整 zip 内还有逐文件 `SHA256SUMS.txt`。