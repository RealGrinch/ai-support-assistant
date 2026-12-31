"""Command-line entry point: ingest, bot, api."""

from __future__ import annotations

import argparse
import asyncio
import sys

import uvicorn

from support_assistant.api.app import create_app
from support_assistant.config import get_settings
from support_assistant.container import build_container
from support_assistant.logging_config import configure_logging


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Cedar Lane support assistant (demo)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ingest", help="Rebuild the knowledge-base index")
    sub.add_parser("bot", help="Run the Telegram bot")
    sub.add_parser("api", help="Run the FastAPI server")
    args = parser.parse_args(argv)
    settings = get_settings()
    configure_logging(settings.log_level)
    if args.command == "ingest":
        asyncio.run(_ingest())
    elif args.command == "bot":
        asyncio.run(_bot())
    elif args.command == "api":
        _api()
    else:  # pragma: no cover
        parser.error("unknown command")
        sys.exit(2)


async def _ingest() -> None:
    container = await build_container(ingest_on_start=False)
    try:
        report = container.ingest.run(container.settings.kb_dir, rebuild=True)
        print(
            f"Indexed {report.files} files, {report.pages} pages, {report.chunks} chunks."
        )
    finally:
        await container.aclose()


async def _bot() -> None:
    from support_assistant.bot.app import run_bot

    container = await build_container()
    try:
        await run_bot(container)
    finally:
        await container.aclose()


def _api() -> None:
    settings = get_settings()
    uvicorn.run(
        create_app(),
        host=settings.api_host,
        port=settings.api_port,
        factory=False,
    )


if __name__ == "__main__":
    main()
