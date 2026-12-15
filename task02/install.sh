#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
"${PYTHON:-python3}" -c 'import sys; sys.version_info >= (3, 12) or sys.exit("需要 Python 3.12 或更高版本。")'
printf 'Python 环境可用。项目仅使用标准库，无需安装第三方依赖。\n'
