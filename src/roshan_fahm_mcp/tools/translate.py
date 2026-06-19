from __future__ import annotations
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import (
    ValidationError,
    clamp_translate_target,
    validate_document_urls,
    validate_non_empty_text,
)
from ._base import register, wrap_errors
from ._exec import run_with_client, trim


@wrap_errors
async def fahm_translate_text(
    content: str, to: str, instance: str | None = None
) -> dict[str, Any]:
    """Translate text from any source language into Persian or English.

    Fahm (فهم) auto-detects the source language; only the *target* is
    constrained to Persian (``fa``) or English (``en``). Authentication is
    handled automatically (login + token caching).

    Persian purpose: ترجمه یک متن از هر زبانی به فارسی یا انگلیسی.

    Args:
        content: The text to translate.
        to: Target language — ``"fa"`` (Persian) or ``"en"`` (English).
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``result`` (the translation), ``info``
        (``in_token``/``out_token`` counts, detected ``language``,
        ``document_url``), the echoed ``content``, and the conversation
        ``chat_id``.
    """
    text = validate_non_empty_text(content, "content")
    target = clamp_translate_target(to)

    async def call(client: RoshanClient) -> Any:
        return await client.post("/api/translation/", {"content": text, "to": target})

    return trim(await run_with_client(instance, call))


@wrap_errors
async def fahm_translate_documents(
    document_urls: list[str], to: str, instance: str | None = None
) -> dict[str, Any]:
    """Translate one or more Alefba documents into Persian or English.

    Provide the document URLs from the Alefba system (the part of the panel URL
    between ``page_image/`` and ``@page``). Only the *target* language is
    constrained to Persian (``fa``) or English (``en``).

    Persian purpose: ترجمه یک یا چند سند الفبا به فارسی یا انگلیسی.

    Args:
        document_urls: Absolute http(s) URLs of Alefba documents.
        to: Target language — ``"fa"`` (Persian) or ``"en"`` (English).
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``result`` (the translation), ``info`` (token
        counts, ``language``, the echoed ``document_url`` list), and the
        conversation ``chat_id``.
    """
    urls = validate_document_urls(document_urls)
    target = clamp_translate_target(to)

    async def call(client: RoshanClient) -> Any:
        return await client.post(
            "/api/translation/", {"document_urls": urls, "to": target}
        )

    return trim(await run_with_client(instance, call))


@wrap_errors
async def fahm_translate(
    content: str | None = None,
    document_urls: list[str] | None = None,
    to: str = "fa",
    instance: str | None = None,
) -> dict[str, Any]:
    """Translate text *or* Alefba documents — an ergonomic single entry point.

    A convenience wrapper that dispatches to :func:`fahm_translate_text` when
    ``content`` is given, or :func:`fahm_translate_documents` when
    ``document_urls`` is given (exactly one is required). Both hit Fahm's
    ``POST /api/translation/`` endpoint. Only the *target* language is
    constrained to Persian (``fa``) or English (``en``); the source is
    auto-detected.

    Persian purpose: ترجمه متن یا اسناد به فارسی یا انگلیسی (نقطه ورود ساده).

    Args:
        content: Raw text to translate. Mutually exclusive with
            ``document_urls``.
        document_urls: Absolute http(s) URLs of Alefba documents. Mutually
            exclusive with ``content``.
        to: Target language — ``"fa"`` (Persian, default) or ``"en"`` (English).
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm ``/api/translation/`` response (``result``, ``info``,
        ``content``, ``chat_id``).
    """
    has_content = bool(content and content.strip())
    has_docs = bool(document_urls)
    if has_content == has_docs:
        raise ValidationError(
            "Provide exactly one of `content` or `document_urls` to translate."
        )
    target = clamp_translate_target(to)
    if has_content:
        text = validate_non_empty_text(content, "content")
        payload: dict[str, Any] = {"content": text, "to": target}
    else:
        payload = {
            "document_urls": validate_document_urls(document_urls or []),
            "to": target,
        }

    async def call(client: RoshanClient) -> Any:
        return await client.post("/api/translation/", payload)

    return trim(await run_with_client(instance, call))


def register_tools(mcp: FastMCP) -> None:
    """Register the translation tools on ``mcp``."""
    register(mcp, fahm_translate_text)
    register(mcp, fahm_translate_documents)
    register(mcp, fahm_translate)
