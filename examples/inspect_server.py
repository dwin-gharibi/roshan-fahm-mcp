#!/usr/bin/env python3
"""Print the roshan-fahm-mcp service catalog and registered tools.

Useful for exploring the server without any credentials or network access::

    python examples/inspect_server.py
"""

from __future__ import annotations

import asyncio
import json


async def _run() -> None:
    from roshan_fahm_mcp import __version__, build_server
    from roshan_fahm_mcp.catalog import SERVICE, TOOLS

    print("=" * 72)
    print(f"roshan-fahm-mcp {__version__}")
    print("=" * 72)

    print(f"\nService: {SERVICE['name']} ({SERVICE['persian_name']})")
    print(f"  vendor: {SERVICE['vendor']}  <{SERVICE['vendor_url']}>")
    print(f"  host:   {SERVICE['default_base_url']}")
    print(f"  auth:   {SERVICE['auth']}")

    server = build_server()
    tools = await server.list_tools()
    print(f"\nRegistered tools ({len(tools)}):")
    for tool in sorted(tools, key=lambda t: t.name):
        props = list((tool.inputSchema or {}).get("properties", {}).keys())
        summary = (tool.description or "").strip().splitlines()[0]
        print(f"  - {tool.name}")
        print(f"      params: {props}")
        print(f"      {summary}")

    print("\nCatalog (tool -> endpoint):")
    print(json.dumps({k: v for k, v in TOOLS.items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(_run())
