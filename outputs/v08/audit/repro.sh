#!/usr/bin/env bash
set -euo pipefail
# 卷 8 mini audit：从零重跑全部 Lab 与本项目（CPU，约 1 分钟）
python tools/lint_frontier.py --chapter 8.1
python tools/lint_frontier.py --chapter 8.2
python tools/lint_frontier.py --chapter 8.3
python tools/lint_frontier.py --chapter 8.4
python tools/lint_frontier.py --chapter 8.5
python tools/lint_frontier.py --chapter 8.6
python tools/lint_frontier.py --chapter 8.7
python -m labs.v08.ch01_audit
python -m labs.v08.ch02_stats
python -m labs.v08.ch03_harness
python -m labs.v08.ch04_interp
python -m labs.v08.ch05_redteam
python -m labs.v08.ch06_privacy
python -m labs.v08.ch07_uncertainty
python -m projects.v08_audit.run_project
python -m pytest -q tests/test_v08_outputs.py
