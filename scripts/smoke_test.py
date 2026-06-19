#!/usr/bin/env python3
"""Offline smoke test for roshan-fahm-mcp.

Builds the server, lists its tools, and asserts every tool has a non-empty
description and (except the two meta tools that don't route) an ``instance``
parameter. Requires no network and no credentials. Exits non-zero on any
problem.
"""

from __future__ import annotations

import asyncio
import sys

EXPECTED_TOOLS = {
    "fahm_chat",
    "fahm_list_chats",
    "fahm_translate_text",
    "fahm_translate_documents",
    "fahm_translate",
    "fahm_summarize",
    "fahm_summarize_document",
    "fahm_generate_letter",
    "fahm_correct_text",
    "fahm_classify",
    "fahm_extract_information",
    "healthcheck",
    "list_instances",
    "roshan_fahm_docs",
}

NO_INSTANCE = {"roshan_fahm_docs", "list_instances"}


async def _run() -> int:
    from roshan_fahm_mcp import __version__, build_server

    problems: list[str] = []
    server = build_server()
    tools = await server.list_tools()
    names = {t.name for t in tools}

    print(f"roshan-fahm-mcp {__version__}")
    print(f"registered {len(tools)} tools")

    missing = EXPECTED_TOOLS - names
    extra = names - EXPECTED_TOOLS
    if missing:
        problems.append(f"missing tools: {sorted(missing)}")
    if extra:
        problems.append(f"unexpected tools: {sorted(extra)}")

    for tool in sorted(tools, key=lambda t: t.name):
        props = (tool.inputSchema or {}).get("properties", {})
        has_instance = "instance" in props
        desc_ok = bool(tool.description and tool.description.strip())
        flag = "ok" if desc_ok else "NO-DESC"
        inst = "instance" if has_instance else "-"
        print(f"  - {tool.name:26s} [{flag}] ({inst})")
        if not desc_ok:
            problems.append(f"{tool.name} has an empty description")
        if tool.name in NO_INSTANCE:
            if has_instance:
                problems.append(f"{tool.name} should NOT expose 'instance'")
        elif not has_instance:
            problems.append(f"{tool.name} is missing the 'instance' parameter")

    if problems:
        print("\nFAILED:")
        for p in problems:
            print(f"  * {p}")
        return 1

    print("\nOK: all tools present with descriptions and correct 'instance' usage.")
    return 0


def main() -> int:
    return asyncio.run(_run())


if __name__ == "__main__":
    sys.exit(main())
