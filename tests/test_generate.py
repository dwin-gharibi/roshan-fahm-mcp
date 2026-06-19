"""Tests for the Fahm text-generation tools (letter + correction)."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_fahm_mcp.tools.generate import fahm_correct_text, fahm_generate_letter

from .conftest import FAHM_BASE


@pytest.mark.asyncio
@respx.mock
async def test_generate_letter(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/letter/").mock(
        return_value=httpx.Response(
            201,
            json={
                "result": "به نام خدا\n\nمدیریت محترم ...",
                "chat_id": 2137,
                "content": "نوشتن یک نامه مرخصی",
            },
        )
    )
    result = await fahm_generate_letter(content="نامه درخواست مرخصی")
    assert result["chat_id"] == 2137
    assert result["result"].startswith("به نام خدا")
    body = route.calls[0].request.content.decode()
    assert '"content"' in body


@pytest.mark.asyncio
async def test_generate_letter_empty(token_env: None) -> None:
    result = await fahm_generate_letter(content="  ")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
@respx.mock
async def test_correct_text(token_env: None) -> None:
    route = respx.post(f"{FAHM_BASE}/api/text-correction/").mock(
        return_value=httpx.Response(
            200,
            json={"result": "متن تصحیح‌شده.", "chat_id": 22406},
        )
    )
    result = await fahm_correct_text(
        text="گوینده 1: متن دارای غلط.", description="لطفاً متن را تصحیح کنید"
    )
    assert result["chat_id"] == 22406
    assert result["result"] == "متن تصحیح‌شده."
    body = route.calls[0].request.content.decode()
    assert '"text"' in body
    assert '"description"' in body


@pytest.mark.asyncio
async def test_correct_text_missing_description(token_env: None) -> None:
    result = await fahm_correct_text(text="some text", description="")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
async def test_correct_text_missing_text(token_env: None) -> None:
    result = await fahm_correct_text(text="", description="fix it")
    assert result["error"] == "validation_error"


@pytest.mark.asyncio
@respx.mock
async def test_letter_login_flow(login_env: None, mock_login: respx.MockRouter) -> None:
    route = mock_login.post(f"{FAHM_BASE}/api/letter/").mock(
        return_value=httpx.Response(201, json={"result": "x", "chat_id": 1})
    )
    result = await fahm_generate_letter(content="topic")
    assert result["chat_id"] == 1
    assert route.calls[0].request.headers["authorization"] == "Bearer login-token-abc"
