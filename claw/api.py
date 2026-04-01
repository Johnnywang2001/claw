"""OpenAI-compatible chat completions client built on urllib."""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from typing import Callable, Dict, Iterable, Iterator, Optional


class APIError(RuntimeError):
    """Raised when the API returns an error or invalid response."""


class ChatAPIClient:
    """Minimal OpenAI-compatible chat completions client."""

    def __init__(self, base_url: str, api_key: str, timeout: int = 300) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def create_chat_completion(
        self,
        *,
        model: str,
        messages: Iterable[Dict[str, object]],
        tools: Optional[Iterable[Dict[str, object]]] = None,
        stream: bool = False,
    ):
        payload: Dict[str, object] = {
            "model": model,
            "messages": list(messages),
            "stream": stream,
        }
        if tools:
            payload["tools"] = list(tools)
            payload["tool_choice"] = "auto"

        url = self.base_url + "/chat/completions"
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(self.api_key),
        }
        request = urllib.request.Request(url, data=data, headers=headers, method="POST")

        try:
            response = urllib.request.urlopen(request, timeout=self.timeout)
        except urllib.error.HTTPError as exc:
            raise APIError(self._format_http_error(exc)) from exc
        except urllib.error.URLError as exc:
            reason = exc.reason
            if isinstance(reason, socket.timeout):
                raise APIError("Request timed out") from exc
            raise APIError("Network error: {}".format(reason)) from exc
        except socket.timeout as exc:
            raise APIError("Request timed out") from exc

        if stream:
            return self._iter_sse_events(response)
        try:
            body = response.read().decode("utf-8")
            return json.loads(body)
        except json.JSONDecodeError as exc:
            raise APIError("Invalid JSON response from API") from exc

    def _iter_sse_events(self, response) -> Iterator[Dict[str, object]]:
        while True:
            raw_line = response.readline()
            if not raw_line:
                break
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                yield json.loads(data)
            except json.JSONDecodeError:
                continue

    def _format_http_error(self, exc: urllib.error.HTTPError) -> str:
        try:
            body = exc.read().decode("utf-8")
        except Exception:
            body = ""
        prefix = "HTTP {} {}".format(exc.code, exc.reason)
        if exc.code == 401:
            return prefix + ": authentication failed"
        if exc.code == 429:
            return prefix + ": rate limit exceeded"
        if not body:
            return prefix
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            return prefix + ": " + body.strip()
        if isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, dict):
                message = error.get("message")
                if message:
                    return prefix + ": " + str(message)
            message = payload.get("message")
            if message:
                return prefix + ": " + str(message)
        return prefix
