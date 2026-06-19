"""Tests for RoshanClient: glogin, Bearer token caching, re-login on 401, redaction."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_fahm_mcp.client import RoshanClient, RoshanError, _as_multipart
from roshan_fahm_mcp.config import InstanceConfig
from roshan_fahm_mcp.guardrails import redact_headers, redact_text

from .conftest import FAHM_BASE, login_response


def _login_config() -> InstanceConfig:
    return InstanceConfig(base_url=FAHM_BASE, username="myuser", password="mypass")


@pytest.mark.asyncio
@respx.mock
async def test_glogin_caches_token_and_reuses_it() -> None:
    login = respx.post(f"{FAHM_BASE}/auth/glogin/").mock(
        return_value=login_response("login-token-123")
    )
    translate = respx.post(f"{FAHM_BASE}/api/translation/").mock(
        return_value=httpx.Response(200, json={"result": "ok"})
    )
    client = RoshanClient(_login_config())
    try:
        await client.post("/api/translation/", {"content": "a", "to": "en"})
        await client.post("/api/translation/", {"content": "b", "to": "en"})
    finally:
        await client.aclose()

    assert login.call_count == 1
    assert translate.call_count == 2

    assert translate.calls[1].request.headers["authorization"] == "Bearer login-token-123"
    login_body = login.calls[0].request.content.decode()
    assert "myuser" in login_body and "mypass" in login_body


@pytest.mark.asyncio
@respx.mock
async def test_static_token_skips_login() -> None:
    login = respx.post(f"{FAHM_BASE}/auth/glogin/")
    route = respx.post(f"{FAHM_BASE}/api/translation/").mock(
        return_value=httpx.Response(200, json={"result": "ok"})
    )
    client = RoshanClient(InstanceConfig(base_url=FAHM_BASE, token="static-tok"))
    try:
        await client.post("/api/translation/", {"content": "a", "to": "en"})
    finally:
        await client.aclose()
    assert login.call_count == 0
    assert route.calls[0].request.headers["authorization"] == "Bearer static-tok"


@pytest.mark.asyncio
@respx.mock
async def test_relogin_on_401() -> None:
    respx.post(f"{FAHM_BASE}/auth/glogin/").mock(
        side_effect=[
            login_response("old-token"),
            login_response("new-token"),
        ]
    )
    translate = respx.post(f"{FAHM_BASE}/api/translation/").mock(
        side_effect=[
            httpx.Response(401, json={"detail": "expired"}),
            httpx.Response(200, json={"result": "done"}),
        ]
    )
    client = RoshanClient(_login_config())
    try:
        result = await client.post("/api/translation/", {"content": "a", "to": "en"})
    finally:
        await client.aclose()

    assert result == {"result": "done"}
    assert translate.call_count == 2
    assert translate.calls[1].request.headers["authorization"] == "Bearer new-token"


@pytest.mark.asyncio
@respx.mock
async def test_login_failure_raises() -> None:
    respx.post(f"{FAHM_BASE}/auth/glogin/").mock(
        return_value=httpx.Response(400, json={"detail": "bad creds"})
    )
    client = RoshanClient(_login_config())
    try:
        with pytest.raises(RoshanError) as exc:
            await client.post("/api/translation/", {"content": "a"})
    finally:
        await client.aclose()
    assert exc.value.status_code == 400


@pytest.mark.asyncio
@respx.mock
async def test_login_without_access_token_raises() -> None:
    respx.post(f"{FAHM_BASE}/auth/glogin/").mock(
        return_value=httpx.Response(200, json={"token_type": "Bearer"})
    )
    client = RoshanClient(_login_config())
    try:
        with pytest.raises(RoshanError) as exc:
            await client.post("/api/translation/", {"content": "a"})
    finally:
        await client.aclose()
    assert "access_token" in str(exc.value)


@pytest.mark.asyncio
async def test_missing_credentials_raises() -> None:
    client = RoshanClient(InstanceConfig(base_url=FAHM_BASE))
    try:
        with pytest.raises(RoshanError) as exc:
            await client.post("/api/translation/", {})
    finally:
        await client.aclose()
    assert "username and password" in str(exc.value)


@pytest.mark.asyncio
@respx.mock
async def test_api_error_carries_status_code() -> None:
    client = RoshanClient(InstanceConfig(base_url=FAHM_BASE, token="t"))
    respx.post(f"{FAHM_BASE}/api/summarization/").mock(
        return_value=httpx.Response(500, json={"detail": "boom"})
    )
    try:
        with pytest.raises(RoshanError) as exc:
            await client.post_form("/api/summarization/", {"content": "x", "type": "word"})
    finally:
        await client.aclose()
    assert exc.value.status_code == 500


@pytest.mark.asyncio
@respx.mock
async def test_401_without_credentials_not_retried() -> None:
    login = respx.post(f"{FAHM_BASE}/auth/glogin/")
    route = respx.post(f"{FAHM_BASE}/api/translation/").mock(
        return_value=httpx.Response(401, json={"detail": "nope"})
    )
    client = RoshanClient(InstanceConfig(base_url=FAHM_BASE, token="static"))
    try:
        with pytest.raises(RoshanError) as exc:
            await client.post("/api/translation/", {"content": "a"})
    finally:
        await client.aclose()
    assert exc.value.status_code == 401
    assert login.call_count == 0
    assert route.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_get_passes_query_params() -> None:
    client = RoshanClient(InstanceConfig(base_url=FAHM_BASE, token="t"))
    route = respx.get(f"{FAHM_BASE}/api/chat/list/").mock(
        return_value=httpx.Response(200, json={"count": 0, "services": []})
    )
    try:
        await client.get("/api/chat/list/", params={"id": "42"})
    finally:
        await client.aclose()
    assert route.calls[0].request.url.params["id"] == "42"
    assert route.calls[0].request.headers["authorization"] == "Bearer t"


def test_redact_headers_masks_authorization() -> None:
    redacted = redact_headers({"Authorization": "Bearer secret", "X-Other": "v"})
    assert redacted["Authorization"] == "***REDACTED***"
    assert redacted["X-Other"] == "v"


def test_redact_text_scrubs_bearer_and_tokens() -> None:
    text = (
        'Authorization: Bearer abc123 and {"password": "hunter2"} '
        'and {"access_token": "tok-xyz", "refresh_token": "ref-xyz"}'
    )
    scrubbed = redact_text(text)
    assert "abc123" not in scrubbed
    assert "hunter2" not in scrubbed
    assert "tok-xyz" not in scrubbed
    assert "ref-xyz" not in scrubbed


def test_roshan_error_message_is_redacted() -> None:
    err = RoshanError("failed with Bearer sup3rs3cret value")
    assert "sup3rs3cret" not in str(err)


def test_as_multipart_expands_lists_and_drops_none() -> None:
    fields = _as_multipart({"type": "word", "document_urls": ["a", "b"], "x": None})
    names = [name for name, _ in fields]
    assert names.count("document_urls") == 2
    assert ("type", (None, "word")) in fields
    assert "x" not in names
