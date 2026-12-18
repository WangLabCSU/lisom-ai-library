#!/bin/bash
#
# Bioinfo Daily Wrapper Script
# 生成本地日报；不创建或发送飞书文档
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/pubmed_search.py" "$@"
