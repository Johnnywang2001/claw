"""CLI entry point for python -m claw."""

from __future__ import annotations

import argparse
import sys
from typing import Dict

from .agent import Agent
from .api import ChatAPIClient
from .config import ensure_config, format_config_summary

GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
CYAN = "\033[36m"
RESET = "\033[0m"


def colorize(text: str, color: str) -> str:
    return "{}{}{}".format(color, text, RESET)


class CLI:
    """Interactive CLI wrapper for the agent."""

    def __init__(self, config: Dict[str, str]) -> None:
        self.config = config
        self.always_allow_commands = False
        client = ChatAPIClient(base_url=config["base_url"], api_key=config["api_key"])
        self.agent = Agent(
            client=client,
            model=config["model"],
            approval_callback=self.approve_command,
            status_callback=self.show_status,
            tool_callback=self.show_tool_call,
        )

    def show_status(self, status: str) -> None:
        if status == "thinking":
            print(colorize("thinking...", CYAN))

    def show_tool_call(self, name: str, arguments: Dict[str, object]) -> None:
        if name == "run_command":
            target = str(arguments.get("command", ""))
        elif "path" in arguments:
            target = str(arguments.get("path", ""))
        else:
            target = str(arguments)
        print(colorize("[tool] {}: {}".format(name, target), YELLOW))

    def approve_command(self, command: str) -> str:
        if self.always_allow_commands:
            return "always"
        while True:
            prompt = colorize("[cmd] {}  [y/n/always] ".format(command), YELLOW)
            decision = input(prompt).strip().lower()
            if decision in {"y", "n", "always"}:
                if decision == "always":
                    self.always_allow_commands = True
                return decision
            print(colorize("Enter y, n, or always.", RED))

    def run_repl(self) -> int:
        print(colorize("claw interactive mode. Type /help for commands.", CYAN))
        while True:
            try:
                user_input = input("> ")
            except KeyboardInterrupt:
                print()
                print(colorize("Interrupted. Use /quit to exit.", CYAN))
                continue
            except EOFError:
                print()
                return 0

            stripped = user_input.strip()
            if not stripped:
                continue
            if stripped.startswith("/"):
                if self.handle_command(stripped):
                    return 0
                continue

            try:
                response = self.agent.run(stripped)
            except KeyboardInterrupt:
                print()
                print(colorize("Interrupted while waiting for response.", RED))
                continue
            print(colorize(response, GREEN))

    def handle_command(self, command: str) -> bool:
        if command == "/quit":
            return True
        if command == "/clear":
            self.agent.clear()
            print(colorize("Conversation cleared.", CYAN))
            return False
        if command == "/config":
            print(colorize(format_config_summary(self.config), CYAN))
            return False
        if command == "/help":
            print(
                colorize(
                    "\n".join(
                        [
                            "/help   Show this message",
                            "/config Show active configuration",
                            "/clear  Clear conversation history",
                            "/quit   Exit claw",
                        ]
                    ),
                    CYAN,
                )
            )
            return False
        print(colorize("Unknown command. Type /help.", RED))
        return False


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m claw",
        description="Zero-dependency terminal coding agent.",
    )
    parser.add_argument(
        "--print-config",
        action="store_true",
        help="print the resolved configuration and exit",
    )
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = ensure_config(interactive=not args.print_config)

    if args.print_config:
        print(format_config_summary(config))
        return 0

    if not config.get("api_key"):
        print(colorize("Missing API key. Set CLAW_API_KEY or run interactively once.", RED), file=sys.stderr)
        return 1

    cli = CLI(config)
    return cli.run_repl()


if __name__ == "__main__":
    raise SystemExit(main())
