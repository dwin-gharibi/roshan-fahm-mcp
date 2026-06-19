"""Tests for the Fahm document-analysis tools (classification + extraction)."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from roshan_fahm_mcp.tools.analyze import fahm_classify, fahm_extract_information

from .conftest import FAHM_BASE

DOCS = [
    "http://alefba.roshan-ai.ir/x/test_file3.pdf",
    "http://alefba.roshan-ai.ir/x/test_file1.pdf",
]


@pytest.mark.asyncio
@respx.mock
async def test_classify(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/classification/").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [{"tags": ["سند اداری"]}, {"tags": ["سند مالی"]}],
                "info": {"document_url": [], "title": None, "information": []},
                "content": ["doc one", "doc two"],
                "chat_id": 3937,
            },
        )
    )
    result = await fahm_classify(
        document_urls=DOCS,
        tags=[
            {"title": "سند اداری", "description": "..."},
            {"title": "سند مالی", "description": "..."},
        ],
    )
    assert result["results"][0]["tags"] == ["سند اداری"]
    assert result["chat_id"] == 3937
    body = route.calls[0].request.content.decode()
    assert "document_urls" in body
    assert "tags" in body


@pytest.mark.asyncio
async def test_classify_empty_tags(token_env: None) -> None:
    result = await fahm_classify(document_urls=DOCS, tags=[])
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
async def test_classify_tag_missing_title(token_env: None) -> None:
    result = await fahm_classify(
        document_urls=DOCS, tags=[{"description": "no title here"}]
    )
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
async def test_classify_bad_urls(token_env: None) -> None:
    result = await fahm_classify(
        document_urls=["nope"], tags=[{"title": "x", "description": "y"}]
    )
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
@respx.mock
async def test_extract_information(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/information-extraction/").mock(
        return_value=httpx.Response(
            200,
            json={
                "questions": [
                    {"title": "موضوع", "type": "str"},
                    {"title": "تاریخ", "type": "date"},
                ],
                "answers": [["موضوع نامه", "۱۴۰۲/۱۰/۰۵"], ["موضوع دیگر", None]],
                "info": {"document_urls": []},
                "chat_id": 3938,
            },
        )
    )
    result = await fahm_extract_information(
        document_urls=DOCS,
        questions=[
            {"title": "موضوع", "text": "موضوع چیست؟", "type": "str"},
            {"title": "تاریخ", "text": "تاریخ نامه؟", "type": "date"},
        ],
    )
    assert result["chat_id"] == 3938
    assert result["answers"][1][1] is None
    body = route.calls[0].request.content.decode()
    assert "questions" in body
    assert "document_urls" in body


@pytest.mark.asyncio
async def test_extract_default_question_type(
    token_env: None, mock_login: respx.MockRouter
) -> None:
    route = mock_login.post(f"{FAHM_BASE}/api/information-extraction/").mock(
        return_value=httpx.Response(200, json={"answers": [], "chat_id": 1})
    )
    await fahm_extract_information(
        document_urls=DOCS, questions=[{"title": "q", "text": "what?"}]
    )
    sent = json.loads(route.calls[0].request.content)
    assert sent["questions"][0]["type"] == "str"


@pytest.mark.asyncio
async def test_extract_empty_questions(token_env: None) -> None:
    result = await fahm_extract_information(document_urls=DOCS, questions=[])
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
async def test_extract_question_missing_text(token_env: None) -> None:
    result = await fahm_extract_information(
        document_urls=DOCS, questions=[{"title": "q"}]
    )
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
@respx.mock
async def test_classify_api_error(token_env: None) -> None:
    respx.post(f"{FAHM_BASE}/api/classification/").mock(
        return_value=httpx.Response(422, json={"detail": "bad"})
    )
    result = await fahm_classify(
        document_urls=DOCS, tags=[{"title": "x", "description": "y"}]
    )
    assert result["error"] == "api_error"
    assert result["status_code"] == 422
