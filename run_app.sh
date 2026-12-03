#!/usr/bin/env bash
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || bash setup.sh
.venv/bin/python -c "import streamlit" 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
