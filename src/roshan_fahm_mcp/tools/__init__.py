from __future__ import annotations
from mcp.server.fastmcp import FastMCP
from . import analyze, chat, common, docs, generate, summarize, translate

__all__ = [
    "register_all",
    "analyze",
    "chat",
    "common",
    "docs",
    "generate",
    "summarize",
    "translate",
]


def register_all(mcp: FastMCP) -> None:
    """Register every tool module on ``mcp``."""
    chat.register_tools(mcp)
    translate.register_tools(mcp)
    summarize.register_tools(mcp)
    generate.register_tools(mcp)
    analyze.register_tools(mcp)
    common.register_tools(mcp)
    docs.register_tools(mcp)
