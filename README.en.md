# memos-mcp (A MCP server for CRUD operations to usesmemos/memos)

> 中文版: [README.md](./README.md)

A minimal **Python** MCP server for a [Memos](https://github.com/usememos/memos)
instance, offering full CRUD over memos, and depending only on `httpx` + the official
 `mcp` SDK.

All sensitive configuration (Memos URL, access token) lives in `.env` — **never
hardcoded in the source**.

---

## Tools

| Tool | Description | Key params |
|------|-------------|------------|
| `memos_create` | Create a memo | `content` (req), `visibility` (opt, default PRIVATE) |
| `memos_list` | List / filter memos | `pageSize`, `pageToken`, `filter` (CEL expr) |
| `memos_get` | Get a memo by ID | `id` (req) |
| `memos_update` | Update a memo | `id` (req), `content`, `visibility`, `pinned` |
| `memos_delete` | Delete a memo | `id` (req) |

---

## Install

```bash
git clone <your-repo> memos-mcp
cd memos-mcp
bash install.sh          # create .venv, install deps, generate .env from .env.example
vim .env                 # set MEMOS_API_URL / MEMOS_TOKEN
```

```dotenv
MEMOS_API_URL=https://memos.yourdomain.com
MEMOS_TOKEN=your-access-token     # Memos: Settings > Access Tokens > Create
```

---

## Register with an MCP host (stdio)

Point the host's `command` at this project's `memos.sh` (it auto-loads `.env`):

```json
{
  "mcpServers": {
    "memos": {
      "command": "/abs/path/to/memos-mcp/memos.sh",
      "args": []
    }
  }
}
```

> Or inject `MEMOS_API_URL` / `MEMOS_TOKEN` from the host directly; the server prefers
> host-injected env values over `.env`.

### Hermes Agent

Hermes loads this server over stdio. Point `command` at the project's `memos.sh`
(it auto-loads `.env`), and inject credentials via `env`:

```bash
hermes config set mcp_servers.memos.command "/abs/path/to/memos-mcp/memos.sh"
hermes config set mcp_servers.memos.args ""
hermes config set mcp_servers.memos.env '{"MEMOS_API_URL": "https://memos.yourdomain.com", "MEMOS_TOKEN": "your-access-token"}'
hermes gateway restart
```

> `args` must be left as an empty string. Credentials may also reference host `.env`
> variables (e.g. `"MEMOS_TOKEN": "${MCP_MEMOS_API_KEY}"`), expanded by Hermes at startup.

---

## License

MIT
