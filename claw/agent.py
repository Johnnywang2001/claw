"""Core agent loop for claw."""

from __future__ import annotations

import json
from typing import Callable, Dict, List, Optional

from .api import APIError, ChatAPIClient
from .prompt import SYSTEM_PROMPT
from .tools import TOOL_DEFINITIONS, execute_tool, parse_tool_arguments

MAX_CONTEXT_TOKENS = 128000
CHARS_PER_TOKEN = 4

ApprovalCallback = Callable[[str], str]
StatusCallback = Callable[[str], None]
ToolCallback = Callable[[str, Dict[str, object]], None]


class Agent:
    """Stateful assistant session with tool calling."""

    def __init__(
        self,
        *,
        client: ChatAPIClient,
        model: str,
        approval_callback: ApprovalCallback,
        status_callback: Optional[StatusCallback] = None,
        tool_callback: Optional[ToolCallback] = None,
    ) -> None:
        self.client = client
        self.model = model
        self.approval_callback = approval_callback
        self.status_callback = status_callback
        self.tool_callback = tool_callback
        self.messages: List[Dict[str, object]] = [{"role": "system", "content": SYSTEM_PROMPT}]

    def clear(self) -> None:
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def run(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})
        while True:
            self._trim_history()
            if self.status_callback is not None:
                self.status_callback("thinking")
            try:
                response = self.client.create_chat_completion(
                    model=self.model,
                    messages=self.messages,
                    tools=TOOL_DEFINITIONS,
                    stream=False,
                )
            except APIError as exc:
                return "API error: {}".format(exc)

            try:
                message = response["choices"][0]["message"]
            except (KeyError, IndexError, TypeError):
                return "API error: malformed response"

            assistant_message: Dict[str, object] = {"role": "assistant"}
            if message.get("content") is not None:
                assistant_message["content"] = message.get("content")
            tool_calls = message.get("tool_calls") or []
            if tool_calls:
                assistant_message["tool_calls"] = tool_calls
            self.messages.append(assistant_message)

            if tool_calls:
                self._handle_tool_calls(tool_calls)
                continue

            content = message.get("content")
            return content if isinstance(content, str) and content.strip() else "(no response)"

    def _handle_tool_calls(self, tool_calls: List[Dict[str, object]]) -> None:
        for tool_call in tool_calls:
            function = tool_call.get("function", {})
            name = function.get("name", "")
            raw_arguments = function.get("arguments", "")
            parsed_arguments = parse_tool_arguments(raw_arguments)
            if "_error" in parsed_arguments:
                result = str(parsed_arguments["_error"])
            else:
                result = execute_tool(
                    str(name),
                    parsed_arguments,
                    approval_callback=self.approval_callback,
                    tool_callback=self.tool_callback,
                )
            self.messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.get("id", ""),
                    "content": result,
                }
            )

    def _trim_history(self) -> None:
        while self._estimated_tokens() > MAX_CONTEXT_TOKENS and len(self.messages) > 2:
            del self.messages[1]

    def _estimated_tokens(self) -> int:
        size = 0
        for message in self.messages:
            try:
                size += len(json.dumps(message, ensure_ascii=False))
            except TypeError:
                size += len(str(message))
        return max(1, size // CHARS_PER_TOKEN)
