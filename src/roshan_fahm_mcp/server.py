from __future__ import annotations

import logging

from mcp.server.fastmcp import FastMCP

from .config import get_settings
from .tools import register_all

SERVER_NAME = "roshan-fahm-mcp"

SERVER_INSTRUCTIONS = (
    "Wraps Roshan AI's Fahm (فهم) Persian language service: chat over "
    "documents/media (fahm_chat, fahm_list_chats), translation "
    "(fahm_translate_text / fahm_translate_documents / fahm_translate), "
    "summarization (fahm_summarize / fahm_summarize_document), text generation "
    "(fahm_generate_letter), text correction (fahm_correct_text), document "
    "classification (fahm_classify) and information extraction "
    "(fahm_extract_information). Authentication is SSO/Bearer "
    "(POST /auth/glogin/ -> access_token, cached and refreshed on 401); "
    "endpoints live under /api/. Every tool accepts an optional `instance` "
    "argument to target a specific self-hosted Fahm deployment; omit it to use "
    "the default. Use list_instances to discover configured instances, "
    "healthcheck to probe one, and roshan_fahm_docs for capability details."
)


def _configure_logging() -> None:
    level_name = get_settings().log_level.upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def build_server() -> FastMCP:
    """Build and return a fully-configured :class:`FastMCP` server.

    Registers all Fahm tool modules. Safe to call multiple times (e.g. in tests).
    """
    _configure_logging()
    mcp = FastMCP(name=SERVER_NAME, instructions=SERVER_INSTRUCTIONS)
    register_all(mcp)
    return mcp

mcp = build_server()
