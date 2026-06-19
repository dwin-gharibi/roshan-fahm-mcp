"""Tests for server assembly and tool registration."""

from __future__ import annotations

import pytest

from roshan_fahm_mcp import __version__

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


def test_version() -> None:
    assert __version__ == "0.2.0"


def test_server_name(built_server) -> None:
    assert built_server.name == "roshan-fahm-mcp"


@pytest.mark.asyncio
async def test_all_tools_registered(built_server) -> None:
    tools = await built_server.list_tools()
    names = {t.name for t in tools}
    assert names == EXPECTED_TOOLS
    assert len(tools) == len(EXPECTED_TOOLS)


@pytest.mark.asyncio
async def test_every_tool_has_description_and_instance(built_server) -> None:
    tools = await built_server.list_tools()
    for tool in tools:
        assert tool.description, f"{tool.name} missing description"
        props = (tool.inputSchema or {}).get("properties", {})
        if tool.name in NO_INSTANCE:
            assert "instance" not in props, f"{tool.name} should not expose instance"
        else:
            assert "instance" in props, f"{tool.name} missing instance param"
