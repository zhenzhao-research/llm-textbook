# 最小复现包：9.3 代码沙箱与 pass@k（卷 9.6 自评对象）

## data

- 数据为 `labs/v09/ch03_codesandbox.py` 内置的 20 道 Python 小题与参考解/错误解；无外部下载。
- 每题 10 个候选由 `C_PATTERN` 确定性生成：前 c 个为参考解，其余依次为错误解、死循环、导入期崩溃、`import socket`。

## 文件

- `run_repro.py`：独立重跑全部 200 个候选，写出 `repro_metrics.json`。
- `repro.sh`：从仓库根目录依次执行原 Lab、复现 Lab 与独立脚本。
- `environment.txt` / `seeds.json`：环境、版本、种子与目标 JSON 哈希。
- `metrics.json`：本次重跑指标、逐题通过数与平均 pass@1 的 bootstrap 区间。

## expected

- 原 Lab：pass@1=0.545，pass@10=0.950；独立重跑：pass@1=0.545，pass@10=0.950。
- pass@1 的逐题 bootstrap 95% 区间：[0.410, 0.680]；原值落在区间内：True。
- 重跑时间约 30–40 秒（CPU）；若机器负载高，超时候选仍应稳定判为 timeout。

## limitations

- 题集仅 20 道小题、候选为规则生成，不代表真实模型的代码能力，外推需谨慎。
- 沙箱静态扫描名单可被绕过，不是生产级安全边界；本实验只用于教学性复现与异常分类演练。
- 关闭静态网络扫描的消融只改一个开关，保留进程隔离/超时/内存/运行时 socket 兜底，结论仅限本设定。
