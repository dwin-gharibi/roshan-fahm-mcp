from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import (
    ValidationError,
    clamp_summary_type,
    validate_document_urls,
    validate_non_empty_text,
)
from ._base import register, wrap_errors
from ._exec import run_with_client, trim


@wrap_errors
async def fahm_summarize(
    content: str | None = None,
    document_urls: list[str] | None = None,
    type: str = "word",
    instance: str | None = None,
) -> dict[str, Any]:
    """Summarize a piece of text, or one or more Alefba documents.

    Provide exactly one of ``content`` (raw text) or ``document_urls`` (Alefba
    document URLs). Choose the output style with ``type``:

    * ``"word"`` — a flowing prose summary (خلاصه متنی), the default.
    * ``"bullet"`` — a bullet/list summary (خلاصه فهرست‌وار).

    These two styles, combined with text vs. document input, cover all three
    summarization modes Fahm documents (plain text, bullet, and document
    summary). The response language matches the input.

    Persian purpose: خلاصه‌سازی متن یا اسناد الفبا به‌صورت متنی یا فهرست‌وار.

    Args:
        content: Raw text to summarize. Mutually exclusive with
            ``document_urls``.
        document_urls: Absolute http(s) URLs of Alefba documents to summarize.
            Mutually exclusive with ``content``.
        type: Summary format — ``"word"`` (prose) or ``"bullet"`` (list).
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``result`` (the summary), ``info`` (token
        counts, the chosen ``type``, ``document_url``), the echoed ``content``,
        and the conversation ``chat_id``.
    """
    has_content = bool(content and content.strip())
    has_docs = bool(document_urls)
    if has_content == has_docs:
        raise ValidationError(
            "Provide exactly one of `content` or `document_urls` to summarize."
        )

    summary_type = clamp_summary_type(type)
    if has_content:
        text = validate_non_empty_text(content, "content")
        payload: dict[str, Any] = {"content": text, "type": summary_type}
    else:
        payload = {
            "document_urls": validate_document_urls(document_urls or []),
            "type": summary_type,
        }

    async def call(client: RoshanClient) -> Any:
        return await client.post_form("/api/summarization/", payload)

    return trim(await run_with_client(instance, call))


@wrap_errors
async def fahm_summarize_document(
    document_urls: list[str],
    type: str = "word",
    instance: str | None = None,
) -> dict[str, Any]:
    """Summarize one or more Alefba documents — an ergonomic wrapper.

    A convenience entry point for the document-summary mode of
    :func:`fahm_summarize`: it always summarizes ``document_urls`` (never inline
    text) via Fahm's ``POST /api/summarization/`` endpoint.

    Persian purpose: خلاصه‌سازی اسناد الفبا (نقطه ورود ساده).

    Args:
        document_urls: Absolute http(s) URLs of Alefba documents to summarize.
        type: Summary format — ``"word"`` (prose, default) or ``"bullet"``
            (list).
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm ``/api/summarization/`` response (``result``, ``info``,
        ``content``, ``chat_id``).
    """
    return await fahm_summarize(
        document_urls=document_urls, type=type, instance=instance
    )


def register_tools(mcp: FastMCP) -> None:
    """Register the summarization tools on ``mcp``."""
    register(mcp, fahm_summarize)
    register(mcp, fahm_summarize_document)
