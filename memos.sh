#!/usr/bin/env bash
# Launcher for the memos-mcp server.
# Loads .env from this script's directory (if present), then execs the server
# with the interpreter found in PATH (or a local .venv if present).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -f "$SCRIPT_DIR/.env" ]; then
    while IFS= read -r line || [ -n "$line" ]; do
        line="${line%%#*}"
        line="$(echo "$line" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
        [ -z "$line" ] && continue
        case "$line" in *=*) ;; *) continue ;; esac
        k="${line%%=*}"; v="${line#*=}"
        k="$(echo "$k" | sed -e 's/[[:space:]]*$//')"
        v="$(echo "$v" | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")"
        [ -z "$k" ] && continue
        [ -z "${!k:-}" ] && export "$k=$v"
    done < "$SCRIPT_DIR/.env"
fi

if [ -x "$SCRIPT_DIR/.venv/bin/python" ]; then
    PY="$SCRIPT_DIR/.venv/bin/python"
elif [ -n "${MEMOS_MCP_PYTHON:-}" ]; then
    PY="$MEMOS_MCP_PYTHON"
else
    PY="$(command -v python3)"
fi

exec "$PY" "$SCRIPT_DIR/memos_mcp.py" "$@"
