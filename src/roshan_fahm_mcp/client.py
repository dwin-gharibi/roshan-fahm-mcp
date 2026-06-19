from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from .config import InstanceConfig
from .guardrails import redact_headers, redact_text

logger = logging.getLogger("roshan_fahm_mcp.client")
LOGIN_PATH = "/auth/glogin/"


class RoshanError(RuntimeError):
    """Raised for any Fahm API or transport error (with secrets redacted)."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(redact_text(message))
        self.status_code = status_code


class RoshanClient:
    """Thin async wrapper over :class:`httpx.AsyncClient` for one Fahm instance.

    A separate :class:`RoshanClient` is created per named instance. The instance
    config carries the ``base_url`` (the host root) and credentials. Service
    endpoints are addressed with their full ``/api/...`` path; login uses
    ``/auth/glogin/``.
    """

    def __init__(self, config: InstanceConfig) -> None:
        self._config = config
        self._base_url = config.normalized_base_url()
        self._token: str | None = config.token
        self._login_lock = asyncio.Lock()
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=config.timeout,
            verify=config.verify_ssl,
            headers={"Accept": "application/json"},
        )

    async def aclose(self) -> None:
        """Close the underlying HTTP connection pool."""
        await self._client.aclose()

    async def __aenter__(self) -> RoshanClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    def _has_credentials(self) -> bool:
        return bool(self._config.username and self._config.password)

    async def _login(self) -> str:
        """Authenticate via ``POST /auth/glogin/`` and cache the access token."""
        if not self._has_credentials():
            raise RoshanError(
                "No token configured and username/password missing; cannot "
                "authenticate to Fahm. Set a token, or username and password."
            )
        try:
            resp = await self._client.post(
                LOGIN_PATH,
                json={
                    "username": self._config.username,
                    "password": self._config.password,
                },
            )
        except httpx.HTTPError as exc:
            raise RoshanError(f"Login request to Fahm failed: {exc}") from exc

        if resp.status_code >= 400:
            raise RoshanError(
                f"Fahm login (POST {LOGIN_PATH}) failed with HTTP "
                f"{resp.status_code}: {_safe_body(resp)}",
                status_code=resp.status_code,
            )
        try:
            data = resp.json()
        except ValueError as exc:
            raise RoshanError("Fahm login returned a non-JSON response.") from exc

        token = data.get("access_token")
        if not token:
            raise RoshanError(
                "Fahm login response did not contain an access_token."
            )
        self._token = token
        logger.info("Authenticated to Fahm instance at %s", self._base_url)
        return token

    async def _ensure_token(self) -> str:
        """Return a usable token, logging in once if necessary (thread-safe)."""
        if self._token:
            return self._token
        async with self._login_lock:
            if self._token:
                return self._token
            return await self._login()

    def _auth_headers(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    async def request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Perform an authenticated request, retrying once after re-login on 401.

        Exactly one of ``json`` (an ``application/json`` body) or ``data`` (a
        ``multipart/form-data`` body, as Fahm's summarization endpoint expects)
        may be supplied. Returns the parsed JSON body, or raises
        :class:`RoshanError` on failure.
        """
        token = await self._ensure_token()
        response = await self._send(
            method, path, token, json=json, data=data, params=params
        )

        if response.status_code == 401 and self._has_credentials():
            logger.info("Token rejected (401); re-authenticating to Fahm.")
            self._token = None
            token = await self._ensure_token()
            response = await self._send(
                method, path, token, json=json, data=data, params=params
            )

        if response.status_code >= 400:
            raise RoshanError(
                f"Fahm API error on {method} {path}: HTTP "
                f"{response.status_code}: {_safe_body(response)}",
                status_code=response.status_code,
            )

        if not response.content:
            return {}
        try:
            return response.json()
        except ValueError:
            return {"raw": response.text}

    async def _send(
        self,
        method: str,
        path: str,
        token: str,
        *,
        json: dict[str, Any] | None,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None,
    ) -> httpx.Response:
        headers = self._auth_headers(token)
        files = _as_multipart(data) if data is not None else None
        try:
            return await self._client.request(
                method,
                path,
                json=json,
                files=files,
                params=params,
                headers=headers,
            )
        except httpx.HTTPError as exc:
            raise RoshanError(
                f"Request to Fahm failed ({method} {path}) with headers "
                f"{redact_headers(headers)}: {exc}"
            ) from exc

    async def post(self, path: str, json: dict[str, Any]) -> Any:
        return await self.request("POST", path, json=json)

    async def post_form(self, path: str, data: dict[str, Any]) -> Any:
        return await self.request("POST", path, data=data)

    async def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return await self.request("GET", path, params=params)


def _as_multipart(data: dict[str, Any]) -> list[tuple[str, tuple[None, str]]]:
    """Encode a flat dict as multipart/form-data fields for httpx.

    List values are expanded into repeated fields (so ``document_urls=[a, b]``
    becomes two ``document_urls`` parts). ``None`` values are dropped. Each
    field is sent as a plain text part (``(None, str_value)``) so httpx selects
    a ``multipart/form-data`` encoding without writing the values as files.
    """
    fields: list[tuple[str, tuple[None, str]]] = []
    for key, value in data.items():
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            for item in value:
                if item is None:
                    continue
                fields.append((key, (None, str(item))))
        else:
            fields.append((key, (None, str(value))))
    return fields


def _safe_body(response: httpx.Response) -> str:
    """Return a redacted, length-capped representation of a response body."""
    text = response.text or ""
    if len(text) > 600:
        text = text[:600] + "…"
    return redact_text(text)
