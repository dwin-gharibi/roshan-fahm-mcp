"""Tests for the catalog and the roshan_fahm_docs meta tool."""

from __future__ import annotations

import pytest

from roshan_fahm_mcp import catalog
from roshan_fahm_mcp.tools.docs import roshan_fahm_docs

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


def test_catalog_covers_all_tools() -> None:
    assert set(catalog.TOOLS) == EXPECTED_TOOLS


def test_catalog_service_metadata() -> None:
    svc = catalog.describe_service()
    assert svc["name"] == "Fahm"
    assert svc["persian_name"] == "فهم"
    assert svc["default_base_url"] == "https://fahm.roshan-ai.ir"
    assert "Bearer" in svc["auth"]
    assert "/auth/glogin/" in svc["auth"]


def test_catalog_endpoints_present() -> None:
    endpoints = {t["endpoint"] for t in catalog.TOOLS.values()}
    for ep in (
        "/api/chat/",
        "/api/chat/list/",
        "/api/translation/",
        "/api/summarization/",
        "/api/letter/",
        "/api/text-correction/",
        "/api/classification/",
        "/api/information-extraction/",
        "/api/healthcheck",
    ):
        assert ep in endpoints


@pytest.mark.asyncio
async def test_docs_full() -> None:
    result = await roshan_fahm_docs()
    assert result["service"]["name"] == "Fahm"
    assert "docs.roshan-ai.ir" in result["docs_url"]
    names = {t["name"] for t in result["tools"]}
    assert names == EXPECTED_TOOLS


@pytest.mark.asyncio
async def test_docs_single_tool() -> None:
    result = await roshan_fahm_docs("fahm_summarize")
    assert result["tool"]["name"] == "fahm_summarize"
    assert result["tool"]["endpoint"] == "/api/summarization/"


@pytest.mark.asyncio
async def test_docs_term_match() -> None:
    result = await roshan_fahm_docs("translate")
    assert "matched_tools" in result
    assert any("translate" in t["name"] for t in result["matched_tools"])


@pytest.mark.asyncio
async def test_docs_chat_tool() -> None:
    result = await roshan_fahm_docs("fahm_chat")
    assert result["tool"]["endpoint"] == "/api/chat/"
    listed = await roshan_fahm_docs("fahm_list_chats")
    assert listed["tool"]["endpoint"] == "/api/chat/list/"


@pytest.mark.asyncio
async def test_docs_no_match() -> None:
    result = await roshan_fahm_docs("zzz-nope")
    assert "note" in result
    assert len(result["tools"]) == len(EXPECTED_TOOLS)
