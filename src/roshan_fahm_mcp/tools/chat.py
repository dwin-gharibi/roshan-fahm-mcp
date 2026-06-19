from __future__ import annotations
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import validate_non_empty_text, validate_optional_urls
from ._base import register, wrap_errors
from ._exec import run_with_client, trim


@wrap_errors
async def fahm_chat(
    query: str,
    history: bool = False,
    stream: bool = False,
    document_urls: list[str] | None = None,
    media_urls: list[str] | None = None,
    deep_research: bool = False,
    search_mode: str | None = None,
    instance: str | None = None,
) -> dict[str, Any]:
    """Chat with Fahm's LLM, optionally grounded on documents and media.

    Sends a ``query`` to Fahm's ``POST /api/chat/`` endpoint. The model can be
    grounded on Alefba ``document_urls`` and/or ``media_urls``, can carry
    conversation ``history``, can perform ``deep_research``, and can search a
    corpus via ``search_mode`` (e.g. ``"alefba"``).

    Streaming: when ``stream=True`` the API streams the answer incrementally;
    this tool does **not** stream tokens back over MCP — it issues the request in
    non-streaming mode by default and returns the complete answer. Leave
    ``stream`` at its default (``False``) for normal use; it is exposed only for
    API completeness.

    Persian purpose: گفتگو با مدل زبانی فهم، در صورت نیاز مبتنی بر اسناد و رسانه.

    Args:
        query: The user's message/question (required, non-empty).
        history: Whether to include prior conversation history (default
            ``False``).
        stream: Whether to request a streamed response (default ``False``; see
            the note above — answers are returned whole).
        document_urls: Optional Alefba document URLs to ground the answer on.
        media_urls: Optional media URLs to ground the answer on.
        deep_research: Whether to enable deep research mode (default ``False``).
        search_mode: Optional search mode, e.g. ``"alefba"``.
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``response`` (the model's answer), ``chat_id``,
        and ``service_history_id``.
    """
    text = validate_non_empty_text(query, "query")
    docs = validate_optional_urls(document_urls, "document_urls")
    media = validate_optional_urls(media_urls, "media_urls")

    payload: dict[str, Any] = {
        "query": text,
        "history": bool(history),
        "stream": bool(stream),
        "deep_research": bool(deep_research),
    }
    if docs is not None:
        payload["document_urls"] = docs
    if media is not None:
        payload["media_urls"] = media
    if search_mode and search_mode.strip():
        payload["search_mode"] = search_mode.strip()

    async def call(client: RoshanClient) -> Any:
        return await client.post("/api/chat/", payload)

    return trim(await run_with_client(instance, call))


@wrap_errors
async def fahm_list_chats(
    id: str | None = None, instance: str | None = None
) -> dict[str, Any]:
    """List Fahm chats, or fetch the history of one chat by ``id``.

    Calls Fahm's ``GET /api/chat/list/`` endpoint. Without ``id`` it returns the
    paginated list of chat/service history entries; with ``id`` it scopes the
    request to a single chat (its history). Each service entry carries
    ``{id, name, type, created_at, updated_at}``.

    Persian purpose: فهرست گفتگوها یا بازیابی تاریخچه یک گفتگو بر اساس شناسه.

    Args:
        id: Optional chat id to retrieve the history of a specific chat. When
            omitted, all chats are listed.
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``count``, ``next``, ``previous``, and
        ``services`` (a list of ``{id, name, type, created_at, updated_at}``).
    """
    params: dict[str, Any] | None = None
    if id is not None and str(id).strip():
        params = {"id": str(id).strip()}

    async def call(client: RoshanClient) -> Any:
        return await client.get("/api/chat/list/", params=params)

    return trim(await run_with_client(instance, call))


def register_tools(mcp: FastMCP) -> None:
    """Register the chat tools on ``mcp``."""
    register(mcp, fahm_chat)
    register(mcp, fahm_list_chats)
