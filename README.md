<div align="center">

# claw-mini

**A coding agent in a single dependency-free package.**
Full tool-calling CLI agent. Pure Python standard library. If you have Python, you have an agent.

[![Python](https://img.shields.io/badge/python-3.9+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Dependencies](https://img.shields.io/badge/third_party_deps-0-10b981)](#requirements)
[![Install](https://img.shields.io/badge/install-none-6366f1)](#run)

</div>

---

## Why claw-mini

Every agent framework ships a node_modules. claw-mini proves the loop —
chat completions + tool calling + a REPL — needs none of it:

```bash
python -m claw
```

That's the whole install.

## Features

- **OpenAI-compatible client** on `urllib.request` (with streaming SSE support) — works against any `/chat/completions` endpoint
- **Built-in tool calling** for reads, writes, edits, listing, search, and shell commands
- **Interactive config bootstrap** persisted at `~/.claw/config.json`
- **Env-var overrides** for `CLAW_API_KEY`, `CLAW_BASE_URL`, `CLAW_MODEL`
- **ANSI-colored REPL** with `/help`, `/config`, `/clear`, `/quit`
- **Context management** — conversation history trims automatically past ~128k estimated tokens

## Quick start

Requirements: Python 3.9+. No pip install, no venv, nothing.

```bash
git clone https://github.com/Johnnywang2001/claw-mini.git
cd claw-mini
CLAW_API_KEY=your-key python -m claw
```

First run bootstraps config interactively; defaults live at `~/.claw/config.json`:

```json
{
  "base_url": "https://opencode.ai/zen/v1",
  "api_key": "YOUR_KEY",
  "model": "gpt-5.4-nano"
}
```

Environment variables always win over the config file.

## Tools

| Tool | Purpose |
|---|---|
| `read_file(path)` | read a file |
| `write_file(path, content)` | write a file |
| `edit_file(path, old_text, new_text)` | targeted edit |
| `run_command(command)` | shell execution, behind user approval |
| `list_directory(path)` | directory listing |
| `search_files(pattern, path)` | text search |

All tools return plain strings.

## Notes

- The API client posts to `/chat/completions` relative to `base_url`.
- Streaming SSE is implemented in `claw/api.py` for OpenAI-compatible endpoints.
