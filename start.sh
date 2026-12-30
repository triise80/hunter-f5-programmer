#!/bin/sh
# macOS and Linux. The first run puts pyserial in the folder .venv.
cd "$(dirname "$0")" || exit 1
[ -x .venv/bin/python ] || python3 -m venv .venv || { rm -rf .venv; exit 1; }
.venv/bin/python -c "import serial" 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt || exit 1
exec .venv/bin/python programmer.py "$@"
