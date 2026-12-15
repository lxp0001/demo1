#!/usr/bin/env bash
set -euo pipefail

exec "${PYTHON:-python3}" backend/start_all.py
