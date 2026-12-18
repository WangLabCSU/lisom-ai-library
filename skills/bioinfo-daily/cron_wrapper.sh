#!/bin/bash
# Bioinfo Daily Cron Wrapper - 运行日报并输出本地文件路径

# 运行日报生成脚本
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/scripts/pubmed_search.py" "$@"
