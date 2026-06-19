from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

TRANSLATE_TARGETS = ("fa", "en")
SUMMARY_TYPES = ("word", "bullet")

_SENSITIVE_KEYS = (
    "authorization",
    "token",
    "password",
    "access_token",
    "refresh_token",
    "id_token",
    "alefba_token",
    "harf_token",
)

_REDACTED = "***REDACTED***"


class ValidationError(ValueError):
    """Raised when a tool argument fails validation."""


def clamp_translate_target(to: str) -> str:
    """Validate and normalise the ``to`` language for translation/related tools.

    Fahm only supports Persian (``fa``) or English (``en``) as a *target*.
    """
    if to is None:
        raise ValidationError("`to` is required and must be one of: fa, en.")
    normalized = str(to).strip().lower()
    if normalized not in TRANSLATE_TARGETS:
        raise ValidationError(
            f"`to` must be one of {TRANSLATE_TARGETS!r}, got {to!r}."
        )
    return normalized


def validate_non_empty_text(value: str, field: str = "content") -> str:
    """Ensure ``value`` is a non-empty string and return it trimmed of edges."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"`{field}` must be a non-empty string.")
    return value


def validate_document_urls(urls: list[str]) -> list[str]:
    """Validate a list of Alefba document URLs.

    Each entry must be a non-empty ``http(s)`` URL. Returns a cleaned list.
    """
    if not isinstance(urls, list) or not urls:
        raise ValidationError("`document_urls` must be a non-empty list of URLs.")
    cleaned: list[str] = []
    for raw in urls:
        if not isinstance(raw, str) or not raw.strip():
            raise ValidationError("Each entry in `document_urls` must be a non-empty string.")
        url = raw.strip()
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValidationError(
                f"Invalid document URL {url!r}: must be an absolute http(s) URL."
            )
        cleaned.append(url)
    return cleaned


def validate_optional_urls(urls: list[str] | None, field: str) -> list[str] | None:
    """Validate an *optional* list of http(s) URLs (e.g. chat document/media URLs).

    Returns ``None`` when ``urls`` is ``None``/empty (the field is simply
    omitted), or a cleaned list otherwise. Raises :class:`ValidationError` for
    malformed entries.
    """
    if not urls:
        return None
    if not isinstance(urls, list):
        raise ValidationError(f"`{field}` must be a list of http(s) URLs.")
    cleaned: list[str] = []
    for raw in urls:
        if not isinstance(raw, str) or not raw.strip():
            raise ValidationError(f"Each entry in `{field}` must be a non-empty string.")
        url = raw.strip()
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValidationError(
                f"Invalid URL {url!r} in `{field}`: must be an absolute http(s) URL."
            )
        cleaned.append(url)
    return cleaned


def clamp_summary_type(summary_type: str | None) -> str:
    """Validate/normalise the summarization ``type`` (``word`` or ``bullet``).

    ``word`` produces a flowing prose summary (متنی); ``bullet`` produces a
    bullet/list summary (فهرست‌وار). Defaults to ``word`` when omitted.
    """
    if summary_type is None:
        return "word"
    normalized = str(summary_type).strip().lower()
    if normalized not in SUMMARY_TYPES:
        raise ValidationError(
            f"`type` must be one of {SUMMARY_TYPES!r}, got {summary_type!r}."
        )
    return normalized


def validate_tags(tags: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Validate classification ``tags`` (each a ``{title, description}`` object).

    Returns a cleaned list of dicts with string ``title``/``description``.
    """
    if not isinstance(tags, list) or not tags:
        raise ValidationError(
            "`tags` must be a non-empty list of {title, description} objects."
        )
    cleaned: list[dict[str, str]] = []
    for raw in tags:
        if not isinstance(raw, dict):
            raise ValidationError("Each tag must be an object with title/description.")
        title = raw.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("Each tag requires a non-empty `title`.")
        description = raw.get("description", "")
        if description is None:
            description = ""
        if not isinstance(description, str):
            raise ValidationError("A tag `description` must be a string.")
        cleaned.append({"title": title.strip(), "description": description})
    return cleaned


def validate_questions(questions: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Validate information-extraction ``questions``.

    Each question is a ``{title, text, type}`` object; ``type`` defaults to
    ``"str"`` when omitted. Returns a cleaned list.
    """
    if not isinstance(questions, list) or not questions:
        raise ValidationError(
            "`questions` must be a non-empty list of {title, text, type} objects."
        )
    cleaned: list[dict[str, str]] = []
    for raw in questions:
        if not isinstance(raw, dict):
            raise ValidationError(
                "Each question must be an object with title/text/type."
            )
        title = raw.get("title")
        text = raw.get("text")
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("Each question requires a non-empty `title`.")
        if not isinstance(text, str) or not text.strip():
            raise ValidationError("Each question requires a non-empty `text`.")
        qtype = raw.get("type") or "str"
        if not isinstance(qtype, str) or not qtype.strip():
            raise ValidationError("A question `type` must be a non-empty string.")
        cleaned.append(
            {"title": title.strip(), "text": text.strip(), "type": qtype.strip()}
        )
    return cleaned


def redact_headers(headers: dict[str, Any] | None) -> dict[str, Any]:
    """Return a copy of ``headers`` with sensitive values masked."""
    if not headers:
        return {}
    redacted: dict[str, Any] = {}
    for key, value in headers.items():
        if key.lower() in _SENSITIVE_KEYS:
            redacted[key] = _REDACTED
        else:
            redacted[key] = value
    return redacted


def redact(value: Any) -> Any:
    """Return a deep copy of ``value`` with secret-like values redacted.

    Dict keys whose lowercase name is in :data:`_SENSITIVE_KEYS` have their
    values replaced with ``"<redacted>"``. Lists are processed element-wise.
    Useful for sanitising arbitrary API payloads before returning them.
    """
    if isinstance(value, dict):
        result: dict[Any, Any] = {}
        for key, item in value.items():
            if isinstance(key, str) and key.lower() in _SENSITIVE_KEYS:
                result[key] = "<redacted>"
            else:
                result[key] = redact(item)
        return result
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def redact_text(text: str) -> str:
    """Best-effort scrub of token/password material from a free-form string.

    Used to sanitise exception messages before they reach an MCP client.
    """
    if not text:
        return text
    text = re.sub(
        r"(?i)\b(Bearer|Token)\s+[A-Za-z0-9._\-]+", r"\1 " + _REDACTED, text
    )
    text = re.sub(
        r"(?i)\bAuthorization\b\s*[:=]\s*\S+", "Authorization: " + _REDACTED, text
    )
    for key in (
        "token",
        "password",
        "access_token",
        "refresh_token",
        "id_token",
        "alefba_token",
        "harf_token",
    ):
        text = re.sub(
            rf'(?i)("{key}"\s*:\s*)"[^"]*"', rf'\1"{_REDACTED}"', text
        )
    return text
