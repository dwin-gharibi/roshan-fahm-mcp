from __future__ import annotations
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient, RoshanError
from ..config import get_settings
from ._base import register, wrap_errors
from ._exec import run_with_client


@wrap_errors
async def healthcheck(instance: str | None = None) -> dict[str, Any]:
    """Check connectivity and health of a configured Fahm instance.

    Calls Fahm's ``GET /api/healthcheck`` endpoint (authenticating first via
    ``POST /auth/glogin/`` with the instance's username/password, unless a static
    Bearer token is configured). A successful response means the base URL is
    reachable and the credentials are valid. The service returns
    ``{status, message, service, version}``, surfaced under ``response``.

    Persian purpose: بررسی سلامت و در دسترس بودن سرویس فهم.

    Args:
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        A status dict with ``ok``, the resolved ``instance`` name, the
        ``base_url``, and either the service ``response`` or an error
        ``message`` (with secrets redacted).
    """
    settings = get_settings()
    name = instance or settings.default_instance
    config = settings.resolve(instance)

    async def call(client: RoshanClient) -> Any:
        return await client.get("/api/healthcheck")

    try:
        response = await run_with_client(instance, call)
        return {
            "ok": True,
            "instance": name,
            "base_url": config.normalized_base_url(),
            "response": response,
        }
    except RoshanError as exc:
        return {
            "ok": False,
            "instance": name,
            "base_url": config.normalized_base_url(),
            "status_code": exc.status_code,
            "message": str(exc),
        }


@wrap_errors
async def list_instances() -> dict[str, Any]:
    """List the configured Fahm instances (names and base URLs only).

    Secrets (tokens, usernames, passwords) are never returned — only the
    instance ``name``, its ``base_url``, and whether credentials are configured.

    Persian purpose: فهرست نمونه‌های پیکربندی‌شده فهم (بدون افشای اطلاعات محرمانه).

    Returns:
        A dict with the ``default_instance`` name and a list of ``instances``
        (each ``name`` + ``base_url`` + ``has_credentials``).
    """
    settings = get_settings()
    instances = [
        {
            "name": name,
            "base_url": cfg.normalized_base_url(),
            "verify_ssl": cfg.verify_ssl,
            "has_credentials": bool(
                cfg.token or (cfg.username and cfg.password)
            ),
        }
        for name, cfg in sorted(settings.instances.items())
    ]
    return {
        "default_instance": settings.default_instance,
        "count": len(instances),
        "instances": instances,
    }


def register_tools(mcp: FastMCP) -> None:
    """Register the meta tools on ``mcp``."""
    register(mcp, healthcheck)
    register(mcp, list_instances)
