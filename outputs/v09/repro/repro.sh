#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
python -m labs.v09.ch03_codesandbox      # 原 Lab：生成 outputs/v09/ch03.json
python -m labs.v09.ch06_repro            # 复现与自评：生成 outputs/v09/ch06.json
python outputs/v09/repro/run_repro.py    # 独立复现脚本：生成 repro_metrics.json
