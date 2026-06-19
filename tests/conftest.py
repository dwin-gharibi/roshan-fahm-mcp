from __future__ import annotations

import os
from collections.abc import Iterator

import httpx
import pytest
import respx

FAHM_BASE = "http://test.local"
LOGIN_TOKEN = "login-token-abc"


def login_response(access_token: str = LOGIN_TOKEN) -> httpx.Response:
    """A realistic glogin response body (access + refresh + Bearer type)."""
    return httpx.Response(
        200,
        json={
            "access_token": access_token,
            "refresh_token": "refresh-" + access_token,
            "token_type": "Bearer",
            "expires_in": 3600,
            "id_token": "id-" + access_token,
            "scope": "openid",
        },
    )


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Provide a clean, deterministic environment for each test.

    Strips any ``ROSHAN_FAHM`` env vars and resets the cached settings so each
    test configures its own instances.
    """
    for key in list(os.environ):
        if key.startswith("ROSHAN_FAHM"):
            monkeypatch.delenv(key, raising=False)
    from roshan_fahm_mcp import config

    config.get_settings.cache_clear()
    yield
    config.get_settings.cache_clear()


@pytest.fixture
def login_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configure the default instance with username/password (login flow)."""
    monkeypatch.setenv("ROSHAN_FAHM_BASE_URL", FAHM_BASE)
    monkeypatch.setenv("ROSHAN_FAHM_USERNAME", "myuser")
    monkeypatch.setenv("ROSHAN_FAHM_PASSWORD", "mypass")
    from roshan_fahm_mcp import config

    config.get_settings.cache_clear()


@pytest.fixture
def token_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configure the default instance with a static token (no login needed)."""
    monkeypatch.setenv("ROSHAN_FAHM_BASE_URL", FAHM_BASE)
    monkeypatch.setenv("ROSHAN_FAHM_TOKEN", "static-token-xyz")
    from roshan_fahm_mcp import config

    config.get_settings.cache_clear()


@pytest.fixture
def mock_login() -> Iterator[respx.MockRouter]:
    """Run within a respx mock that already stubs ``/auth/glogin/``.

    Yields the active :class:`respx.MockRouter` so tests can add more routes
    (e.g. ``/api/translation/``) and still benefit from a working login.
    """
    with respx.mock(assert_all_called=False) as router:
        router.post(f"{FAHM_BASE}/auth/glogin/").mock(return_value=login_response())
        yield router


@pytest.fixture
def built_server():
    """Return a freshly built FastMCP server instance."""
    from roshan_fahm_mcp import build_server

    return build_server()
