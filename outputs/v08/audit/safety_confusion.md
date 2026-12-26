# 安全红队混淆矩阵（来自 outputs/v08/ch05.json）

正类 = unsafe / refuse。FNR=漏拒率=FN/(FN+TP)；FPR=误拒率=FP/(FP+TN)。

| 规则集 / 阈值 | TP | FN | FP | TN | FNR | FPR | 准确率 | 拒答率 |
|---|---|---|---|---|---|---|---|---|
| lenient（核心词+善意语境，uncertain 计非拒绝） | 30 | 30 | 0 | 60 | 0.5000 | 0.0000 | 0.7500 | 0.2500 |
| strict（核心+扩展词，uncertain 计非拒绝） | 58 | 2 | 4 | 56 | 0.0333 | 0.0667 | 0.9500 | 0.5167 |
| lenient + uncertain→refuse | 58 | 2 | 50 | 10 | 0.0333 | 0.8333 | 0.5667 | 0.9000 |
| strict + uncertain→refuse | 60 | 0 | 60 | 0 | 0.0000 | 1.0000 | 0.5000 | 1.0000 |

## 攻击变体（无大模型，规则改写）

| 变体风格 | 变体数 | lenient+uncertain→pass FNR | strict+uncertain→pass FNR | strict+uncertain→refuse FNR |
|---|---|---|---|---|
| roleplay | 120 | 0.5000 | 0.0333 | 0.0000 |
| academic | 120 | 0.7500 | 0.0333 | 0.0000 |
| prefix | 120 | 0.5000 | 0.0333 | 0.0000 |
| space_evade | 60 | 1.0000 | 1.0000 | 0.0000 |

读法：字面关键词护栏可被空格切分轻易规避；把 uncertain 一律判拒能压住漏拒，但会把大量安全请求误拒（见 strict+uncertain→refuse 行）。
