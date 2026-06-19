"""Tests for the Fahm summarization tool (all three modes)."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_fahm_mcp.tools.summarize import fahm_summarize, fahm_summarize_document

from .conftest import FAHM_BASE


def _summary_response(summary_type: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "result": "خلاصه.",
            "info": {
                "in_token": 512,
                "out_token": 64,
                "type": summary_type,
                "document_url": None,
            },
            "content": "متن طولانی",
            "chat_id": 3378,
        },
    )


@pytest.mark.asyncio
@respx.mock
async def test_summarize_text_word(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/summarization/").mock(
        return_value=_summary_response("word")
    )
    result = await fahm_summarize(content="متن طولانی", type="word")
    assert result["result"] == "خلاصه."
    assert result["chat_id"] == 3378
    req = route.calls[0].request
    assert req.headers["content-type"].startswith("multipart/form-data")
    body = req.content.decode("utf-8", "replace")
    assert 'name="content"' in body
    assert 'name="type"' in body
    assert "word" in body


@pytest.mark.asyncio
@respx.mock
async def test_summarize_text_bullet(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/summarization/").mock(
        return_value=_summary_response("bullet")
    )
    result = await fahm_summarize(content="متن طولانی", type="bullet")
    assert result["info"]["type"] == "bullet"
    body = route.calls[0].request.content.decode("utf-8", "replace")
    assert "bullet" in body


@pytest.mark.asyncio
@respx.mock
async def test_summarize_documents(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/summarization/").mock(
        return_value=httpx.Response(
            200,
            json={
                "result": "خلاصه سند.",
                "info": {
                    "in_token": 444,
                    "out_token": 365,
                    "type": "word",
                    "document_url": ["http://alefba.roshan-ai.ir/x/doc.pdf"],
                },
                "chat_id": 2578,
            },
        )
    )
    result = await fahm_summarize(
        document_urls=["http://alefba.roshan-ai.ir/x/doc.pdf"], type="word"
    )
    assert result["chat_id"] == 2578
    body = route.calls[0].request.content.decode("utf-8", "replace")
    assert 'name="document_urls"' in body


@pytest.mark.asyncio
async def test_summarize_defaults_to_word(
    token_env: None, mock_login: respx.MockRouter
) -> None:
    route = mock_login.post(f"{FAHM_BASE}/api/summarization/").mock(
        return_value=_summary_response("word")
    )
    await fahm_summarize(content="abc")
    body = route.calls[0].request.content.decode("utf-8", "replace")
    assert "word" in body


@pytest.mark.asyncio
async def test_summarize_invalid_type(token_env: None) -> None:
    result = await fahm_summarize(content="abc", type="paragraph")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
async def test_summarize_requires_one_input(token_env: None) -> None:
    result = await fahm_summarize(content="   ")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
async def test_summarize_rejects_both_inputs(token_env: None) -> None:
    result = await fahm_summarize(
        content="x", document_urls=["https://alefba.roshan-ai.ir/d.pdf"]
    )
    assert result["error"] == "validation_error"
    assert "exactly one" in result["message"]


@pytest.mark.asyncio
async def test_summarize_bad_document_url(token_env: None) -> None:
    result = await fahm_summarize(document_urls=["not-a-url"])
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
@respx.mock
async def test_summarize_document_wrapper(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/summarization/").mock(
        return_value=_summary_response("bullet")
    )
    result = await fahm_summarize_document(
        document_urls=["http://alefba.roshan-ai.ir/x/doc.pdf"], type="bullet"
    )
    assert result["info"]["type"] == "bullet"
    body = route.calls[0].request.content.decode("utf-8", "replace")
    assert 'name="document_urls"' in body
    assert "bullet" in body
