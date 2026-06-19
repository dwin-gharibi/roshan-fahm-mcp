"""Tests for the Fahm chat tools (fahm_chat + fahm_list_chats)."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from roshan_fahm_mcp.tools.chat import fahm_chat, fahm_list_chats

from .conftest import FAHM_BASE


@pytest.mark.asyncio
async def test_chat_logs_in_then_chats(
    login_env: None, mock_login: respx.MockRouter
) -> None:
    route = mock_login.post(f"{FAHM_BASE}/api/chat/").mock(
        return_value=httpx.Response(
            200,
            json={
                "response": "سلام! چطور می‌توانم کمک کنم؟",
                "chat_id": 1234,
                "service_history_id": 5678,
            },
        )
    )
    result = await fahm_chat(query="سلام")
    assert result["chat_id"] == 1234
    assert result["service_history_id"] == 5678
    assert route.calls[0].request.headers["authorization"] == "Bearer login-token-abc"
    sent = json.loads(route.calls[0].request.content)
    assert sent["query"] == "سلام"
    assert sent["history"] is False
    assert sent["stream"] is False
    assert sent["deep_research"] is False

    assert "document_urls" not in sent
    assert "media_urls" not in sent
    assert "search_mode" not in sent


@pytest.mark.asyncio
@respx.mock
async def test_chat_with_documents_media_and_search_mode(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/chat/").mock(
        return_value=httpx.Response(
            200,
            json={"response": "ok", "chat_id": 1, "service_history_id": 2},
        )
    )
    result = await fahm_chat(
        query="این سند درباره چیست؟",
        history=True,
        document_urls=["http://alefba.roshan-ai.ir/x/doc.pdf"],
        media_urls=["https://media.roshan-ai.ir/x/a.mp3"],
        deep_research=True,
        search_mode="alefba",
    )
    assert result["response"] == "ok"
    sent = json.loads(route.calls[0].request.content)
    assert sent["history"] is True
    assert sent["deep_research"] is True
    assert sent["search_mode"] == "alefba"
    assert sent["document_urls"] == ["http://alefba.roshan-ai.ir/x/doc.pdf"]
    assert sent["media_urls"] == ["https://media.roshan-ai.ir/x/a.mp3"]


@pytest.mark.asyncio
async def test_chat_empty_query_returns_error(token_env: None) -> None:
    result = await fahm_chat(query="   ")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
async def test_chat_bad_document_url_returns_error(token_env: None) -> None:
    result = await fahm_chat(query="hi", document_urls=["not-a-url"])
    assert result["error"] == "validation_error"
    assert "document_urls" in result["message"]


@pytest.mark.asyncio
async def test_chat_bad_media_url_returns_error(token_env: None) -> None:
    result = await fahm_chat(query="hi", media_urls=["ftp://nope"])
    assert result["error"] == "validation_error"
    assert "media_urls" in result["message"]


@pytest.mark.asyncio
@respx.mock
async def test_chat_api_error_surfaced(token_env: None) -> None:
    respx.post(f"{FAHM_BASE}/api/chat/").mock(
        return_value=httpx.Response(500, json={"detail": "boom"})
    )
    result = await fahm_chat(query="hi")
    assert result["error"] == "api_error"
    assert result["status_code"] == 500


@pytest.mark.asyncio
async def test_chat_unknown_instance(token_env: None) -> None:
    result = await fahm_chat(query="hi", instance="ghost")
    assert result["error"] == "unknown_instance"


@pytest.mark.asyncio
@respx.mock
async def test_list_chats_all(token_env: None) -> None:
    route = respx.get(f"{FAHM_BASE}/api/chat/list/").mock(
        return_value=httpx.Response(
            200,
            json={
                "count": 2,
                "next": None,
                "previous": None,
                "services": [
                    {
                        "id": 1,
                        "name": "گفتگوی اول",
                        "type": "chat",
                        "created_at": "2024-01-01T00:00:00Z",
                        "updated_at": "2024-01-01T00:00:00Z",
                    },
                    {
                        "id": 2,
                        "name": "ترجمه",
                        "type": "translation",
                        "created_at": "2024-01-02T00:00:00Z",
                        "updated_at": "2024-01-02T00:00:00Z",
                    },
                ],
            },
        )
    )
    result = await fahm_list_chats()
    assert result["count"] == 2
    assert result["services"][0]["name"] == "گفتگوی اول"
    assert "id" not in route.calls[0].request.url.params


@pytest.mark.asyncio
@respx.mock
async def test_list_chats_by_id(token_env: None) -> None:
    route = respx.get(f"{FAHM_BASE}/api/chat/list/").mock(
        return_value=httpx.Response(
            200,
            json={
                "count": 1,
                "next": None,
                "previous": None,
                "services": [
                    {
                        "id": 42,
                        "name": "گفتگو",
                        "type": "chat",
                        "created_at": "2024-01-01T00:00:00Z",
                        "updated_at": "2024-01-01T00:00:00Z",
                    }
                ],
            },
        )
    )
    result = await fahm_list_chats(id="42")
    assert result["services"][0]["id"] == 42
    assert route.calls[0].request.url.params["id"] == "42"


@pytest.mark.asyncio
async def test_list_chats_login_flow(
    login_env: None, mock_login: respx.MockRouter
) -> None:
    route = mock_login.get(f"{FAHM_BASE}/api/chat/list/").mock(
        return_value=httpx.Response(200, json={"count": 0, "services": []})
    )
    result = await fahm_list_chats()
    assert result["count"] == 0
    assert route.calls[0].request.headers["authorization"] == "Bearer login-token-abc"


@pytest.mark.asyncio
async def test_list_chats_unknown_instance(token_env: None) -> None:
    result = await fahm_list_chats(instance="ghost")
    assert result["error"] == "unknown_instance"
