"""Tests for Fahm translation tools (with mocked login + API)."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_fahm_mcp.tools.translate import (
    fahm_translate,
    fahm_translate_documents,
    fahm_translate_text,
)

from .conftest import FAHM_BASE


@pytest.mark.asyncio
async def test_translate_text_logs_in_then_translates(
    login_env: None, mock_login: respx.MockRouter
) -> None:
    route = mock_login.post(f"{FAHM_BASE}/api/translation/").mock(
        return_value=httpx.Response(
            200,
            json={
                "result": "```به نام خدا```",
                "info": {
                    "in_token": 106,
                    "out_token": 6,
                    "language": "fa",
                    "document_url": None,
                },
                "content": "In the name of God",
                "chat_id": 3296,
            },
        )
    )
    result = await fahm_translate_text(content="In the name of God", to="fa")
    assert result["chat_id"] == 3296
    body = route.calls[0].request.content.decode()
    assert '"to":"fa"' in body
    assert "In the name of God" in body
    assert route.calls[0].request.headers["authorization"] == "Bearer login-token-abc"


@pytest.mark.asyncio
async def test_translate_text_invalid_language_returns_error(token_env: None) -> None:
    result = await fahm_translate_text(content="x", to="de")
    assert result["error"] == "validation_error"
    assert "fa" in result["message"]


@pytest.mark.asyncio
async def test_translate_text_empty_content_returns_error(token_env: None) -> None:
    result = await fahm_translate_text(content="   ", to="fa")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
@respx.mock
async def test_translate_documents(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/translation/").mock(
        return_value=httpx.Response(
            200,
            json={
                "result": "```سلام```",
                "info": {
                    "in_token": 8,
                    "out_token": 7,
                    "language": "fa",
                    "document_url": ["http://alefba.roshan-ai.ir/x/doc1.pdf"],
                },
                "content": None,
                "chat_id": 3297,
            },
        )
    )
    result = await fahm_translate_documents(
        document_urls=["http://alefba.roshan-ai.ir/x/doc1.pdf"], to="fa"
    )
    assert result["info"]["document_url"][0].endswith("doc1.pdf")
    body = route.calls[0].request.content.decode()
    assert "document_urls" in body


@pytest.mark.asyncio
async def test_translate_documents_bad_url(token_env: None) -> None:
    result = await fahm_translate_documents(document_urls=["not-a-url"], to="en")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
async def test_translate_documents_empty_list(token_env: None) -> None:
    result = await fahm_translate_documents(document_urls=[], to="en")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
@respx.mock
async def test_translate_api_error_surfaced(token_env: None) -> None:
    respx.post(f"{FAHM_BASE}/api/translation/").mock(
        return_value=httpx.Response(400, json={"error": "متن ورودی خالی است."})
    )
    result = await fahm_translate_text(content="x", to="en")
    assert result["error"] == "api_error"
    assert result["status_code"] == 400


@pytest.mark.asyncio
async def test_translate_unknown_instance(token_env: None) -> None:
    result = await fahm_translate_text(content="x", to="en", instance="ghost")
    assert result["error"] == "unknown_instance"


@pytest.mark.asyncio
@respx.mock
async def test_translate_wrapper_text(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/translation/").mock(
        return_value=httpx.Response(200, json={"result": "سلام", "chat_id": 1})
    )
    result = await fahm_translate(content="hello", to="fa")
    assert result["chat_id"] == 1
    body = route.calls[0].request.content.decode()
    assert '"to":"fa"' in body
    assert "hello" in body


@pytest.mark.asyncio
@respx.mock
async def test_translate_wrapper_documents(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/translation/").mock(
        return_value=httpx.Response(200, json={"result": "x", "chat_id": 2})
    )
    result = await fahm_translate(
        document_urls=["http://alefba.roshan-ai.ir/x/doc.pdf"], to="en"
    )
    assert result["chat_id"] == 2
    assert "document_urls" in route.calls[0].request.content.decode()


@pytest.mark.asyncio
async def test_translate_wrapper_requires_exactly_one(token_env: None) -> None:
    both = await fahm_translate(
        content="x", document_urls=["https://alefba.roshan-ai.ir/d.pdf"], to="fa"
    )
    assert both["error"] == "validation_error"
    neither = await fahm_translate(to="fa")
    assert neither["error"] == "validation_error"
