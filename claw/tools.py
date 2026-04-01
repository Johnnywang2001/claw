"""Tool definitions and implementations for claw."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Callable, Dict, Iterable, Optional


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to read."}
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a file with the provided content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to write."},
                    "content": {"type": "string", "description": "Full content for the file."},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace an exact text snippet in a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to edit."},
                    "old_text": {"type": "string", "description": "Existing text to replace."},
                    "new_text": {"type": "string", "description": "Replacement text."},
                },
                "required": ["path", "old_text", "new_text"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command after user approval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to execute."}
                },
                "required": ["command"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List files and directories in a path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path to list."}
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search files under a directory for a text pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Text pattern to search for."},
                    "path": {"type": "string", "description": "Root directory to search."},
                },
                "required": ["pattern", "path"],
                "additionalProperties": False,
            },
        },
    },
]


ApprovalCallback = Callable[[str], str]
ToolCallback = Callable[[str, Dict[str, object]], None]


def _expand_path(path: str) -> Path:
    return Path(path).expanduser().resolve()


def read_file(path: str) -> str:
    target = _expand_path(path)
    try:
        return target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return "Error: file is not valid UTF-8: {}".format(target)
    except OSError as exc:
        return "Error reading {}: {}".format(target, exc)


def write_file(path: str, content: str) -> str:
    target = _expand_path(path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return "Wrote {} bytes to {}".format(len(content.encode("utf-8")), target)
    except OSError as exc:
        return "Error writing {}: {}".format(target, exc)


def edit_file(path: str, old_text: str, new_text: str) -> str:
    target = _expand_path(path)
    try:
        original = target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return "Error: file is not valid UTF-8: {}".format(target)
    except OSError as exc:
        return "Error reading {}: {}".format(target, exc)
    if old_text not in original:
        return "Error: target text not found in {}".format(target)
    updated = original.replace(old_text, new_text, 1)
    try:
        target.write_text(updated, encoding="utf-8")
        return "Edited {}".format(target)
    except OSError as exc:
        return "Error writing {}: {}".format(target, exc)


def run_command(command: str) -> str:
    try:
        completed = subprocess.run(
            command,
            shell=True,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except OSError as exc:
        return "Error running command: {}".format(exc)
    parts = [
        "Exit code: {}".format(completed.returncode),
        "STDOUT:\n{}".format(completed.stdout.rstrip() or "(empty)"),
        "STDERR:\n{}".format(completed.stderr.rstrip() or "(empty)"),
    ]
    return "\n".join(parts)


def list_directory(path: str) -> str:
    target = _expand_path(path)
    if not target.exists():
        return "Error: path does not exist: {}".format(target)
    if not target.is_dir():
        return "Error: not a directory: {}".format(target)
    try:
        entries = sorted(target.iterdir(), key=lambda item: (item.is_file(), item.name.lower()))
    except OSError as exc:
        return "Error listing {}: {}".format(target, exc)
    lines = []
    for entry in entries:
        suffix = "/" if entry.is_dir() else ""
        lines.append("{}{}".format(entry.name, suffix))
    return "\n".join(lines) if lines else "(empty)"


def search_files(pattern: str, path: str) -> str:
    root = _expand_path(path)
    if not root.exists():
        return "Error: path does not exist: {}".format(root)
    matches = []
    for current_root, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in {".git", "__pycache__"}]
        for filename in filenames:
            target = Path(current_root) / filename
            try:
                with target.open("r", encoding="utf-8") as handle:
                    for line_number, line in enumerate(handle, 1):
                        if pattern in line:
                            matches.append("{}:{}:{}".format(target, line_number, line.rstrip()))
            except (OSError, UnicodeDecodeError):
                continue
    if not matches:
        return "No matches for {!r} under {}".format(pattern, root)
    return "\n".join(matches[:200])


def execute_tool(
    name: str,
    arguments: Dict[str, object],
    approval_callback: Optional[ApprovalCallback] = None,
    tool_callback: Optional[ToolCallback] = None,
) -> str:
    if tool_callback is not None:
        tool_callback(name, arguments)

    if name == "read_file":
        return read_file(str(arguments.get("path", "")))
    if name == "write_file":
        return write_file(str(arguments.get("path", "")), str(arguments.get("content", "")))
    if name == "edit_file":
        return edit_file(
            str(arguments.get("path", "")),
            str(arguments.get("old_text", "")),
            str(arguments.get("new_text", "")),
        )
    if name == "run_command":
        command = str(arguments.get("command", ""))
        if approval_callback is None:
            return "Error: run_command requires an approval callback"
        decision = approval_callback(command)
        if decision not in {"y", "always"}:
            return "Command denied by user."
        return run_command(command)
    if name == "list_directory":
        return list_directory(str(arguments.get("path", "")))
    if name == "search_files":
        return search_files(str(arguments.get("pattern", "")), str(arguments.get("path", "")))
    return "Error: unknown tool {}".format(name)


def parse_tool_arguments(arguments: str) -> Dict[str, object]:
    if not arguments:
        return {}
    try:
        parsed = json.loads(arguments)
    except json.JSONDecodeError as exc:
        return {"_error": "Invalid tool arguments: {}".format(exc), "_raw": arguments}
    return parsed if isinstance(parsed, dict) else {"_error": "Tool arguments must be an object"}
