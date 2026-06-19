from __future__ import annotations
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import validate_document_urls, validate_questions, validate_tags
from ._base import register, wrap_errors
from ._exec import run_with_client, trim


@wrap_errors
async def fahm_classify(
    document_urls: list[str],
    tags: list[dict[str, Any]],
    instance: str | None = None,
) -> dict[str, Any]:
    """Classify Alefba documents into one of a supplied set of labels (tags).

    Fahm (دسته‌بندی اطلاعات) receives a list of document URLs plus a set of
    candidate ``tags`` (each with a ``title`` and a ``description``) and returns,
    for each document and in the same order, the tag(s) it best matches.

    Persian purpose: دسته‌بندی چند سند بر اساس مجموعه‌ای از برچسب‌ها.

    Args:
        document_urls: Absolute http(s) URLs of Alefba documents to classify.
        tags: Candidate labels, each an object ``{"title": str,
            "description": str}`` describing the category.
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``results`` (per-document ``{tags: [...]}``),
        ``info`` (the resolved documents and considered ``information``/tags),
        the extracted ``content``, and the conversation ``chat_id``.
    """
    urls = validate_document_urls(document_urls)
    clean_tags = validate_tags(tags)

    async def call(client: RoshanClient) -> Any:
        return await client.post(
            "/api/classification/", {"document_urls": urls, "tags": clean_tags}
        )

    return trim(await run_with_client(instance, call))


@wrap_errors
async def fahm_extract_information(
    document_urls: list[str],
    questions: list[dict[str, Any]],
    instance: str | None = None,
) -> dict[str, Any]:
    """Answer a list of questions against each of several Alefba documents.

    Fahm (استخراج اطلاعات) receives a list of document URLs plus a list of
    ``questions`` and tries to answer every question for each document. When it
    has no answer for a question it returns ``null`` for that slot. Answers are
    returned per document, in the same order as ``document_urls``.

    Persian purpose: پاسخ به مجموعه‌ای از سوالات روی چند سند.

    Args:
        document_urls: Absolute http(s) URLs of Alefba documents to query.
        questions: Questions to answer, each an object ``{"title": str,
            "text": str, "type": str}`` (``type`` defaults to ``"str"``; other
            documented values include ``"date"``).
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``questions`` (echoed titles/types),
        ``answers`` (a list per document, each a list of answers aligned to the
        questions), ``info`` (the resolved documents), and ``chat_id``.
    """
    urls = validate_document_urls(document_urls)
    clean_questions = validate_questions(questions)

    async def call(client: RoshanClient) -> Any:
        return await client.post(
            "/api/information-extraction/",
            {"document_urls": urls, "questions": clean_questions},
        )

    return trim(await run_with_client(instance, call))


def register_tools(mcp: FastMCP) -> None:
    """Register the document-analysis tools on ``mcp``."""
    register(mcp, fahm_classify)
    register(mcp, fahm_extract_information)
