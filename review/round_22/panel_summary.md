# 100 个模拟专家席位说明（round_22）

- **性质**：同一模型按 T1–T16 角色分工的模拟席位，共 **100 席**；不是 100 位独立真人专家，不以票数制造共识，不构成正式审稿结论。
- **结构**：T1–T16 每角色 6 席（96 席），覆盖 GitHub 发布面、E1 包内许可引用与 32 个审读单元；另设 4 个复核席：T16 事实核验/门判定主席、T13 Release 资产复核、T9 代码/CI 复现复核、T15 许可/发布合规复核。
- **范围**：GitHub 发布版（基线 commit `eb9191d`）：README、LICENSE/NOTICE/LICENSES、data/README 与 scaling 来源、E1 Release zip 包内许可引用、CI、review/legal 索引与全部发布文档；**未重审 67 章正文**（沿用 round_18，正文未变）。
- **独立性说明**：本轮是新开 round_22 的独立复评，不直接引用 round_21 的结论作为证据；结论以本轮 issue/evidence 与 `gate_runner.py` 为准。`panel_roster.csv` 共 100 行，`is_simulated=true`。

## 声明

本轮为模拟审稿（simulated review），不等同于真人三审三校，不产出正式审稿结论。另附 `legal/round_04/` 为模拟外部法务复核，不是真实律师意见。
