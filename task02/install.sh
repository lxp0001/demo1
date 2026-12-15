#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_COMMAND="${PYTHON:-}"
if [[ -n "$PYTHON_COMMAND" ]]; then
  if ! command -v "$PYTHON_COMMAND" >/dev/null 2>&1; then
    printf '找不到 Python 命令：%s\n' "$PYTHON_COMMAND" >&2
    exit 1
  fi
else
  for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 \
      && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1; then
      PYTHON_COMMAND="$candidate"
      break
    fi
  done
fi

if [[ -z "$PYTHON_COMMAND" ]] \
  || ! "$PYTHON_COMMAND" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1; then
  printf '需要 Python 3.12 或更高版本。可设置 PYTHON 指向对应解释器。\n' >&2
  exit 1
fi

printf 'Python 环境可用。项目仅使用标准库，无需安装第三方依赖。\n'
