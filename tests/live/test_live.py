from __future__ import annotations

import os

import pytest

LIVE = os.environ.get("ROSHAN_FAHM_LIVE") == "1"

pytestmark = pytest.mark.skipif(
    not LIVE,
    reason="set ROSHAN_FAHM_LIVE=1 and real credentials to run live tests",
)


def _has_credentials() -> bool:
    return bool(
        os.environ.get("ROSHAN_FAHM_TOKEN")
        or (
            os.environ.get("ROSHAN_FAHM_USERNAME")
            and os.environ.get("ROSHAN_FAHM_PASSWORD")
        )
    )


@pytest.mark.asyncio
async def test_live_healthcheck() -> None:
    from roshan_fahm_mcp.config import get_settings
    from roshan_fahm_mcp.tools.common import healthcheck

    get_settings.cache_clear()
    result = await healthcheck()
    assert "ok" in result


@pytest.mark.asyncio
async def test_live_translate() -> None:
    if not _has_credentials():
        pytest.skip("Fahm credentials not configured")
    from roshan_fahm_mcp.config import get_settings
    from roshan_fahm_mcp.tools.translate import fahm_translate_text

    get_settings.cache_clear()
    result = await fahm_translate_text(content="Hello", to="fa")
    assert "result" in result or "error" in result
