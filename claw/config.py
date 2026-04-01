"""Configuration loading for claw."""

from __future__ import annotations

import json
import os
from getpass import getpass
from pathlib import Path
from typing import Any, Dict

DEFAULT_BASE_URL = "https://opencode.ai/zen/v1"
DEFAULT_MODEL = "gpt-5.4-nano"
CONFIG_DIR = Path.home() / ".claw"
CONFIG_PATH = CONFIG_DIR / "config.json"


def _read_config_file() -> Dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {}
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_config(config: Dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with CONFIG_PATH.open("w", encoding="utf-8") as handle:
        json.dump(config, handle, indent=2, sort_keys=True)
        handle.write("\n")


def ensure_config(interactive: bool = True) -> Dict[str, str]:
    file_config = _read_config_file()
    env_config = {
        "api_key": os.environ.get("CLAW_API_KEY"),
        "base_url": os.environ.get("CLAW_BASE_URL"),
        "model": os.environ.get("CLAW_MODEL"),
    }
    merged = {
        "base_url": env_config["base_url"] or file_config.get("base_url") or DEFAULT_BASE_URL,
        "api_key": env_config["api_key"] or file_config.get("api_key") or "",
        "model": env_config["model"] or file_config.get("model") or DEFAULT_MODEL,
    }

    if merged["api_key"] or not interactive:
        return merged

    print("No claw config found. Enter API settings for first run.")
    api_key = getpass("API key: ").strip()
    base_url = input("Base URL [{}]: ".format(merged["base_url"])).strip() or merged["base_url"]
    model = input("Model [{}]: ".format(merged["model"])).strip() or merged["model"]

    merged.update({"api_key": api_key, "base_url": base_url, "model": model})
    save_config(merged)
    return merged


def format_config_summary(config: Dict[str, str]) -> str:
    api_key = config.get("api_key", "")
    if api_key:
        masked = "{}...{}".format(api_key[:4], api_key[-4:]) if len(api_key) > 8 else "configured"
    else:
        masked = "missing"
    return "\n".join(
        [
            "Config path: {}".format(CONFIG_PATH),
            "Base URL: {}".format(config.get("base_url", DEFAULT_BASE_URL)),
            "Model: {}".format(config.get("model", DEFAULT_MODEL)),
            "API key: {}".format(masked),
        ]
    )
