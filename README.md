# claw

`claw` is a fully self-contained Python CLI coding agent that uses only the Python standard library.

## Requirements

- Python 3.9+
- No third-party packages

## Run

```bash
python -m claw
```

## Features

- OpenAI-compatible chat completions client using `urllib.request`
- Built-in tool calling for file reads, writes, edits, directory listing, text search, and shell commands
- Interactive config bootstrap stored at `~/.claw/config.json`
- Environment variable overrides for `CLAW_API_KEY`, `CLAW_BASE_URL`, and `CLAW_MODEL`
- ANSI-colored terminal REPL with `/help`, `/config`, `/clear`, and `/quit`

## Configuration

Default config:

```json
{
  "base_url": "https://opencode.ai/zen/v1",
  "api_key": "YOUR_KEY",
  "model": "gpt-5.4-nano"
}
```

Saved at:

```text
~/.claw/config.json
```

Environment variables override the config file:

```bash
export CLAW_API_KEY=...
export CLAW_BASE_URL=https://opencode.ai/zen/v1
export CLAW_MODEL=gpt-5.4-nano
```

## Tools

- `read_file(path)`
- `write_file(path, content)`
- `edit_file(path, old_text, new_text)`
- `run_command(command)` with user approval
- `list_directory(path)`
- `search_files(pattern, path)`

All tools return plain strings.

## Notes

- The API client posts to `/chat/completions` relative to `base_url`.
- Streaming SSE support is implemented in `claw/api.py` for OpenAI-compatible endpoints.
- Conversation history is trimmed when the estimated context exceeds 128k tokens.
