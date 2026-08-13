#!/usr/bin/env python3
"""memos-mcp — a minimal Python MCP server for a Memos instance.

Mirrors the tool surface of the upstream openclaw-memos-mcp (5 CRUD tools) but
implemented in Python with only `httpx` + the official `mcp` SDK, so it shares
the same stack as the wiznote-mcp project (no node / npm).

Tools:
  memos_create / memos_list / memos_get / memos_update / memos_delete

Secrets come from the environment (MEMOS_API_URL, MEMOS_TOKEN) — loaded from
.env next to this file if present, else from host-injected env vars. Nothing is
hardcoded.
"""

import asyncio
import json
import os
import re
from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import httpx

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

API_URL = os.environ.get("MEMOS_API_URL", "").rstrip("/")
TOKEN = os.environ.get("MEMOS_TOKEN", "")

if not API_URL or not TOKEN:
    raise SystemExit("MEMOS_API_URL and MEMOS_TOKEN are required (env or .env).")

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}

server = Server("memos-mcp")


async def _api(method: str, path: str, *, params=None, json_body=None):
    url = f"{API_URL}{path}"
    async with httpx.AsyncClient(timeout=30, verify=True) as c:
        r = await c.request(method, url, params=params, json=json_body, headers=HEADERS)
        if r.status_code == 204:
            return {}
        if not r.is_success:
            try:
                msg = r.json().get("message") or r.json().get("error") or r.text
            except Exception:
                msg = r.text
            raise RuntimeError(f"Memos API error ({r.status_code}): {msg}")
        return r.json()


# ---------- tools ----------

CREATE_TOOL = Tool(
    name="memos_create",
    description="Create a new memo. Content is Markdown. Visibility defaults to PRIVATE.",
    inputSchema={
        "type": "object",
        "properties": {
            "content": {"type": "string", "description": "Memo body in Markdown format"},
            "visibility": {
                "type": "string",
                "enum": ["PRIVATE", "PROTECTED", "PUBLIC"],
                "description": "Access level (default: PRIVATE)",
            },
        },
        "required": ["content"],
    },
)

LIST_TOOL = Tool(
    name="memos_list",
    description="List memos with optional filtering and pagination.",
    inputSchema={
        "type": "object",
        "properties": {
            "pageSize": {"type": "integer", "description": "Results per page (default: 20)"},
            "pageToken": {"type": "string", "description": "Pagination cursor"},
            "filter": {"type": "string", "description": 'CEL filter, e.g. tag == "work"'},
        },
    },
)

GET_TOOL = Tool(
    name="memos_get",
    description="Get a single memo by ID.",
    inputSchema={
        "type": "object",
        "properties": {"id": {"type": "string", "description": "Memo ID (the part after 'memos/')"}},
        "required": ["id"],
    },
)

UPDATE_TOOL = Tool(
    name="memos_update",
    description="Update an existing memo. Only specified fields are changed.",
    inputSchema={
        "type": "object",
        "properties": {
            "id": {"type": "string", "description": "Memo ID"},
            "content": {"type": "string", "description": "New content in Markdown"},
            "visibility": {
                "type": "string",
                "enum": ["PRIVATE", "PROTECTED", "PUBLIC"],
                "description": "New visibility",
            },
            "pinned": {"type": "boolean", "description": "Pin or unpin the memo"},
        },
        "required": ["id"],
    },
)

DELETE_TOOL = Tool(
    name="memos_delete",
    description="Delete a memo by ID. This action is irreversible.",
    inputSchema={
        "type": "object",
        "properties": {"id": {"type": "string", "description": "Memo ID to delete"}},
        "required": ["id"],
    },
)

ALL_TOOLS = [CREATE_TOOL, LIST_TOOL, GET_TOOL, UPDATE_TOOL, DELETE_TOOL]


@server.list_tools()
async def list_tools() -> list[Tool]:
    return ALL_TOOLS


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    try:
        if name == "memos_create":
            if not arguments.get("content"):
                raise ValueError("content must not be empty")
            body = {
                "content": arguments["content"],
                "visibility": arguments.get("visibility", "PRIVATE"),
                "state": "NORMAL",
            }
            data = await _api("POST", "/api/v1/memos", json_body=body)
            return [TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))]

        if name == "memos_list":
            params = {"pageSize": arguments.get("pageSize", 20)}
            if arguments.get("pageToken"):
                params["pageToken"] = arguments["pageToken"]
            if arguments.get("filter"):
                params["filter"] = arguments["filter"]
            data = await _api("GET", "/api/v1/memos", params=params)
            return [TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))]

        if name == "memos_get":
            mid = arguments.get("id")
            if not mid:
                raise ValueError("id must not be empty")
            data = await _api("GET", f"/api/v1/memos/{mid}")
            return [TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))]

        if name == "memos_update":
            mid = arguments.get("id")
            if not mid:
                raise ValueError("id must not be empty")
            body, fields = {}, []
            if arguments.get("content") is not None:
                body["content"] = arguments["content"]; fields.append("content")
            if arguments.get("visibility") is not None:
                body["visibility"] = arguments["visibility"]; fields.append("visibility")
            if arguments.get("pinned") is not None:
                body["pinned"] = arguments["pinned"]; fields.append("pinned")
            if not fields:
                raise ValueError("at least one field to update is required")
            mask = ",".join(fields)
            data = await _api(
                "PATCH", f"/api/v1/memos/{mid}?updateMask={mask}", json_body=body
            )
            return [TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))]

        if name == "memos_delete":
            mid = arguments.get("id")
            if not mid:
                raise ValueError("id must not be empty")
            await _api("DELETE", f"/api/v1/memos/{mid}")
            return [TextContent(type="text", text=json.dumps({"deleted": True}, ensure_ascii=False))]

        raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        return [TextContent(type="text", text=f"ERROR: {e}")]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
