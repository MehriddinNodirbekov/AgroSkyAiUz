#!/usr/bin/env bash
# Bir bosishda o'rnatish (macOS / Linux):  bash setup.sh [--demo]
set -euo pipefail
cd "$(dirname "$0")"

ok_py() { "$1" -c 'import sys; sys.exit(0 if (3,11) <= sys.version_info[:2] < (3,14) else 1)' 2>/dev/null; }
PY=""
for c in python3.11 python3.12 python3.13 python3 python; do
  if command -v "$c" >/dev/null 2>&1 && ok_py "$c"; then PY="$c"; break; fi
done

USE_UV=0
if [ -z "$PY" ]; then
  echo "[!] Python 3.11+ topilmadi, o'rnatishga harakat qilinadi..."
  if ! command -v uv >/dev/null 2>&1; then
    if command -v brew >/dev/null 2>&1; then brew install uv || true; fi
  fi
  if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh || true
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  fi
  if command -v uv >/dev/null 2>&1; then
    uv python install 3.11
    USE_UV=1
  elif command -v pyenv >/dev/null 2>&1; then
    pyenv install -s 3.11 && PY="$(pyenv prefix 3.11)/bin/python"
  elif command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update && sudo apt-get install -y python3.11 python3.11-venv && PY=python3.11
  else
    echo "[X] Avtomatik o'rnatib bo'lmadi. https://www.python.org/downloads/ dan Python 3.11 o'rnating."; exit 1
  fi
fi

if [ "$USE_UV" = 1 ]; then
  uv venv --python 3.11 .venv
  uv pip install --python .venv/bin/python -r requirements.txt
else
  "$PY" -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

mkdir -p data/sample_t1 data/sample_t2 outputs
echo; .venv/bin/python --version
echo "[OK] Muhit tayyor. Ishga tushirish:  .venv/bin/python main.py --demo"
if [ "${1:-}" = "--demo" ]; then .venv/bin/python main.py --demo; fi
