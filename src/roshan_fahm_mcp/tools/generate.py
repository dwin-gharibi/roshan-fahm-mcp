from __future__ import annotations
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import validate_non_empty_text
from ._base import register, wrap_errors
from ._exec import run_with_client, trim


@wrap_errors
async def fahm_generate_letter(
    content: str, instance: str | None = None
) -> dict[str, Any]:
    """Generate Persian text (e.g. a letter) from a topic or instruction.

    Fahm (تولید متن) writes a full piece of text based on the short topic or
    instruction you provide — for instance ``"نامه درخواست مرخصی"`` (a leave
    request letter).

    Persian purpose: تولید یک متن (مثلاً نامه) بر اساس موضوع دلخواه.

    Args:
        content: The topic or instruction describing the text to generate.
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``result`` (the generated text), the echoed
        ``content``, and the conversation ``chat_id``.
    """
    text = validate_non_empty_text(content, "content")

    async def call(client: RoshanClient) -> Any:
        return await client.post("/api/letter/", {"content": text})

    return trim(await run_with_client(instance, call))


@wrap_errors
async def fahm_correct_text(
    text: str, description: str, instance: str | None = None
) -> dict[str, Any]:
    """Correct and edit a piece of text following a free-form instruction.

    Fahm (تصحیح و ویرایش متن) edits the supplied ``text`` according to
    ``description`` — for example "fix spelling and grammar" (اصلاح غلط‌های
    املایی یا نگارشی).

    Persian purpose: تصحیح و ویرایش یک متن بر اساس توضیحات داده‌شده.

    Args:
        text: The text to edit/correct.
        description: A description of the kind of editing to perform (e.g.
            ``"لطفاً متن را تصحیح کنید"``).
        instance: Optional named instance to target; defaults to the configured
            default instance.

    Returns:
        The parsed Fahm response: ``result`` (the corrected text) and the
        conversation ``chat_id``.
    """
    body_text = validate_non_empty_text(text, "text")
    body_description = validate_non_empty_text(description, "description")

    async def call(client: RoshanClient) -> Any:
        return await client.post(
            "/api/text-correction/",
            {"text": body_text, "description": body_description},
        )

    return trim(await run_with_client(instance, call))


def register_tools(mcp: FastMCP) -> None:
    """Register the text-generation tools on ``mcp``."""
    register(mcp, fahm_generate_letter)
    register(mcp, fahm_correct_text)
