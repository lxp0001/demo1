#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
PYTHON_COMMAND="${PYTHON:-python3}"
if ! command -v "$PYTHON_COMMAND" >/dev/null 2>&1; then
  printf '找不到 Python 命令：%s\n' "$PYTHON_COMMAND" >&2
  exit 1
fi

"$PYTHON_COMMAND" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' \
  || { printf '需要 Python 3.12 或更高版本。\n' >&2; exit 1; }
printf 'Python 环境可用。项目仅使用标准库，无需安装第三方依赖。\n'
