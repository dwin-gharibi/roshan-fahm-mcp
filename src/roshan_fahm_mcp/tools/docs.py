from __future__ import annotations
from typing import Any

from mcp.server.fastmcp import FastMCP

from .. import catalog
from ._base import register, wrap_errors


@wrap_errors
async def roshan_fahm_docs(topic: str | None = None) -> dict[str, Any]:
    """Return documentation about the Fahm service and this server's tools.

    Lets an agent discover capabilities, endpoints and the authentication model
    without leaving the MCP session. Links point at the official documentation
    at https://docs.roshan-ai.ir.

    Persian purpose: مستندات سرویس فهم و ابزارهای این سرور.

    Args:
        topic: Optional filter — a tool name (e.g. ``"fahm_summarize"``) or a
            free-text term matched against tool names and summaries. When
            omitted, the full catalog is returned.

    Returns:
        A documentation payload: the service overview plus either all tools or
        the tool(s) matching ``topic``.
    """
    service = catalog.describe_service()
    if topic:
        key = topic.strip()
        tool = catalog.TOOLS.get(key)
        if tool is not None:
            return {
                "service": service,
                "tool": dict(tool),
                "docs_url": catalog.DOCS_BASE,
            }
        lowered = key.lower()
        matched = [
            dict(t)
            for t in catalog.TOOLS.values()
            if lowered in t["name"].lower() or lowered in t["summary"].lower()
        ]
        if matched:
            return {
                "service": service,
                "matched_tools": matched,
                "docs_url": catalog.DOCS_BASE,
            }
        return {
            "service": service,
            "note": (
                f"No tool matched topic {topic!r}. Known tools: "
                f"{', '.join(catalog.tool_names())}."
            ),
            "tools": [dict(t) for t in catalog.TOOLS.values()],
            "docs_url": catalog.DOCS_BASE,
        }

    return {
        "service": service,
        "tools": [dict(t) for t in catalog.TOOLS.values()],
        "docs_url": catalog.DOCS_BASE,
        "note": (
            "Every tool accepts an optional `instance` argument to target a "
            "specific self-hosted Fahm deployment. Authentication "
            "(login + token caching) is handled automatically."
        ),
    }


def register_tools(mcp: FastMCP) -> None:
    """Register the docs meta tool on ``mcp``."""
    register(mcp, roshan_fahm_docs)
