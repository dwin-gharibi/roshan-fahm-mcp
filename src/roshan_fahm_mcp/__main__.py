from __future__ import annotations

import argparse
import logging
import os

from .server import build_server

TRANSPORTS = ("stdio", "sse", "streamable-http")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="roshan-fahm-mcp",
        description=(
            "Run the roshan-fahm-mcp server (wraps Roshan AI's Fahm (فهم) "
            "Persian language service: chat over documents, translation, "
            "summarization, text generation, correction, classification and "
            "information extraction)."
        ),
    )
    parser.add_argument(
        "--transport",
        choices=TRANSPORTS,
        default=os.environ.get("ROSHAN_FAHM_TRANSPORT", "stdio"),
        help="MCP transport to use (default: stdio).",
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("ROSHAN_FAHM_HOST", "127.0.0.1"),
        help="Bind host for HTTP transports (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("ROSHAN_FAHM_PORT", "8000")),
        help="Bind port for HTTP transports (default: 8000).",
    )
    parser.add_argument(
        "--log-level",
        default=os.environ.get("ROSHAN_FAHM__LOG_LEVEL"),
        help="Override log level (DEBUG/INFO/WARNING/ERROR).",
    )
    return parser


def main() -> None:
    """Parse args, build the server, and run the selected transport."""
    args = _build_parser().parse_args()

    if args.log_level:
        logging.getLogger().setLevel(args.log_level.upper())

    server = build_server()

    if args.transport in ("sse", "streamable-http"):
        server.settings.host = args.host
        server.settings.port = args.port

    server.run(transport=args.transport)


if __name__ == "__main__":
    main()
