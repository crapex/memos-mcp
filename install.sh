#!/usr/bin/env bash
# Bootstrap the memos-mcp server:
#   1. create a local .venv
#   2. install dependencies
#   3. create .env from .env.example if missing
# Run:  bash install.sh   (or:  ./install.sh)
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo ">> Creating .venv ..."
python3 -m venv .venv
./.venv/bin/python -m pip install --quiet --upgrade pip
./.venv/bin/python -m pip install --quiet -r requirements.txt

if [ ! -f .env ]; then
    echo ">> .env not found — creating from .env.example (EDIT IT with real token)."
    cp .env.example .env
    echo "   >>> OPEN .env AND SET MEMOS_API_URL / MEMOS_TOKEN <<<"
else
    echo ">> .env already exists — leaving it untouched."
fi

echo
echo "Done. Point your MCP host's command at this project's launcher:"
echo
echo "  $(pwd)/memos.sh"
