# 多格式排版烟测记录

> 生成日期：2026-12-26｜用途：记录 Markdown 源到 HTML 的抽章烟测。当前公开阅读资产为 Markdown 全本阅读版与 `v2.3-E1` 电子教学版 A4 PDF（见 `README.md` 与 `docs/RELEASE_v2.3-E1.md`）；EPUB 留待正式出版阶段。

## 烟测范围

抽取 3 个重点章（1.4 位置编码、2.5 优化稳定性、3.5 蒸馏与剪枝），用 Pandoc 3 将 Markdown 转成独立 HTML（含 MathJax 脚本引用）：

```bash
pandoc docs/volumes/v01/ch04.md -s --mathjax --metadata title="..." -o /tmp/ch04_smoke.html
pandoc docs/volumes/v02/ch05.md -s --mathjax --metadata title="..." -o /tmp/ch05_smoke.html
pandoc docs/volumes/v03/ch05.md -s --mathjax --metadata title="..." -o /tmp/ch05b_smoke.html
```

## 结果

- 3/3 章退出码 0，stderr 0 字节；HTML 输出约 52.6 KB、62.0 KB、51.4 KB。
- 图片引用保留为相对路径（`../../../plots/...svg`），在仓库目录结构中可解析；跨平台发布时需再统一资源打包。
- 本次烟测只覆盖 HTML；完整 PDF 的构建、分页、书签与公式渲染见 `v2.3-E1` 出版构建与发布说明。EPUB 尚未制作，正式出版前需补相应版式、分页、公式渲染与图像打包检查。

## 边界

- 页面里的 MathJax 为 HTML 端脚本引用，不改变 Markdown 源公式口径；离线阅读需本地化数学渲染资源。
- 烟测不等于全书逐页排版验收，也不替代真人三审三校。