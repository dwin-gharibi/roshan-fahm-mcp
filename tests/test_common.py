"""Tests for guardrails and the meta tools (healthcheck, list_instances)."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_fahm_mcp.guardrails import (
    ValidationError,
    clamp_summary_type,
    clamp_translate_target,
    redact,
    validate_document_urls,
    validate_non_empty_text,
    validate_optional_urls,
    validate_questions,
    validate_tags,
)
from roshan_fahm_mcp.tools.common import healthcheck, list_instances

from .conftest import FAHM_BASE


def test_clamp_translate_target() -> None:
    assert clamp_translate_target("FA") == "fa"
    assert clamp_translate_target(" en ") == "en"
    with pytest.raises(ValidationError):
        clamp_translate_target("de")


def test_clamp_summary_type() -> None:
    assert clamp_summary_type(None) == "word"
    assert clamp_summary_type("BULLET") == "bullet"
    with pytest.raises(ValidationError):
        clamp_summary_type("paragraph")


def test_validate_non_empty_text() -> None:
    assert validate_non_empty_text("hi", "content") == "hi"
    with pytest.raises(ValidationError):
        validate_non_empty_text("   ", "content")


def test_validate_document_urls() -> None:
    assert validate_document_urls(["https://x.test/a.pdf"]) == ["https://x.test/a.pdf"]
    with pytest.raises(ValidationError):
        validate_document_urls([])
    with pytest.raises(ValidationError):
        validate_document_urls(["ftp://x"])


def test_validate_optional_urls() -> None:
    assert validate_optional_urls(None, "document_urls") is None
    assert validate_optional_urls([], "media_urls") is None
    assert validate_optional_urls(["https://x.test/a.pdf"], "document_urls") == [
        "https://x.test/a.pdf"
    ]
    with pytest.raises(ValidationError):
        validate_optional_urls(["not-a-url"], "document_urls")


def test_validate_tags() -> None:
    cleaned = validate_tags([{"title": " A ", "description": "d"}])
    assert cleaned == [{"title": "A", "description": "d"}]
    assert validate_tags([{"title": "A"}]) == [{"title": "A", "description": ""}]
    with pytest.raises(ValidationError):
        validate_tags([])
    with pytest.raises(ValidationError):
        validate_tags([{"description": "no title"}])


def test_validate_questions() -> None:
    cleaned = validate_questions([{"title": "q", "text": "t?"}])
    assert cleaned == [{"title": "q", "text": "t?", "type": "str"}]
    with pytest.raises(ValidationError):
        validate_questions([])
    with pytest.raises(ValidationError):
        validate_questions([{"title": "q"}])


def test_redact_nested() -> None:
    data = {
        "token": "abc",
        "password": "pw",
        "nested": {"alefba_token": "x", "keep": 1},
        "list": [{"Authorization": "Token y"}],
    }
    out = redact(data)
    assert out["token"] == "<redacted>"
    assert out["password"] == "<redacted>"
    assert out["nested"]["alefba_token"] == "<redacted>"
    assert out["nested"]["keep"] == 1
    assert out["list"][0]["Authorization"] == "<redacted>"


@pytest.mark.asyncio
async def test_list_instances_hides_secrets(login_env: None) -> None:
    result = await list_instances()
    assert result["default_instance"] == "default"
    names = [i["name"] for i in result["instances"]]
    assert "default" in names
    default = next(i for i in result["instances"] if i["name"] == "default")
    assert default["base_url"] == FAHM_BASE
    assert default["has_credentials"] is True
    text = repr(result)
    assert "mypass" not in text
    assert "myuser" not in text


@pytest.mark.asyncio
async def test_list_instances_multiple(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_FAHM__INSTANCES__TENANTA__TOKEN", "secret-token-aaa")
    monkeypatch.setenv("ROSHAN_FAHM__INSTANCES__TENANTB__TOKEN", "secret-token-bbb")
    from roshan_fahm_mcp import config

    config.get_settings.cache_clear()
    result = await list_instances()
    names = {i["name"] for i in result["instances"]}
    assert {"tenanta", "tenantb"} <= names
    assert "secret-token-aaa" not in repr(result)
    assert "secret-token-bbb" not in repr(result)


@pytest.mark.asyncio
@respx.mock
async def test_healthcheck_ok(token_env: None) -> None:
    respx.get(f"{FAHM_BASE}/api/healthcheck").mock(
        return_value=httpx.Response(
            200,
            json={"status": "ok", "message": "Server is up and ready", "service": "fahm"},
        )
    )
    result = await healthcheck()
    assert result["ok"] is True
    assert result["instance"] == "default"
    assert result["base_url"] == FAHM_BASE
    assert result["response"]["status"] == "ok"


@pytest.mark.asyncio
@respx.mock
async def test_healthcheck_error(token_env: None) -> None:
    respx.get(f"{FAHM_BASE}/api/healthcheck").mock(
        return_value=httpx.Response(503, json={"detail": "down"})
    )
    result = await healthcheck()
    assert result["ok"] is False
    assert result["status_code"] == 503
    assert "mypass" not in repr(result)


@pytest.mark.asyncio
async def test_healthcheck_unknown_instance(token_env: None) -> None:
    result = await healthcheck(instance="ghost")
    assert result["error"] == "unknown_instance"
