from __future__ import annotations
from typing import TypedDict

DOCS_BASE = "https://docs.roshan-ai.ir"


class ToolDoc(TypedDict):
    """One row of tool metadata."""

    name: str
    endpoint: str
    method: str
    summary: str
    persian: str


SERVICE: dict[str, str] = {
    "name": "Fahm",
    "persian_name": "فهم",
    "vendor": "Roshan AI",
    "vendor_url": "https://www.roshan-ai.ir",
    "docs_url": DOCS_BASE,
    "default_base_url": "https://fahm.roshan-ai.ir",
    "auth": (
        "SSO/Bearer: username/password are exchanged for an access_token via "
        "POST /auth/glogin/ (or a static Bearer token is used directly); the "
        "token is then sent as `Authorization: Bearer <access_token>` on every "
        "call, cached in memory, and refreshed by re-login on a 401."
    ),
    "summary": (
        "Native Persian language service: chat over documents/media, translation "
        "(to fa/en), summarization (prose or bullet), text generation (letters), "
        "text correction, document classification, and information extraction "
        "over Alefba documents."
    ),
}

TOOLS: dict[str, ToolDoc] = {
    "fahm_chat": {
        "name": "fahm_chat",
        "endpoint": "/api/chat/",
        "method": "POST",
        "summary": (
            "Chat with Fahm's LLM, optionally grounded on documents/media, with "
            "deep research and search_mode (e.g. alefba)."
        ),
        "persian": "گفتگو با مدل زبانی فهم، مبتنی بر اسناد و رسانه.",
    },
    "fahm_list_chats": {
        "name": "fahm_list_chats",
        "endpoint": "/api/chat/list/",
        "method": "GET",
        "summary": (
            "List chats/service history, or fetch the history of one chat by id."
        ),
        "persian": "فهرست گفتگوها یا تاریخچه یک گفتگو.",
    },
    "fahm_translate_text": {
        "name": "fahm_translate_text",
        "endpoint": "/api/translation/",
        "method": "POST",
        "summary": "Translate text from any language into Persian (fa) or English (en).",
        "persian": "ترجمه متن به فارسی یا انگلیسی.",
    },
    "fahm_translate_documents": {
        "name": "fahm_translate_documents",
        "endpoint": "/api/translation/",
        "method": "POST",
        "summary": "Translate one or more Alefba documents into Persian (fa) or English (en).",
        "persian": "ترجمه اسناد الفبا به فارسی یا انگلیسی.",
    },
    "fahm_translate": {
        "name": "fahm_translate",
        "endpoint": "/api/translation/",
        "method": "POST",
        "summary": (
            "Ergonomic wrapper: translate text OR documents into Persian/English."
        ),
        "persian": "ترجمه متن یا اسناد (نقطه ورود ساده).",
    },
    "fahm_summarize": {
        "name": "fahm_summarize",
        "endpoint": "/api/summarization/",
        "method": "POST",
        "summary": (
            "Summarize text or Alefba documents as prose (word) or a bullet list "
            "(bullet)."
        ),
        "persian": "خلاصه‌سازی متن یا اسناد (متنی یا فهرست‌وار).",
    },
    "fahm_summarize_document": {
        "name": "fahm_summarize_document",
        "endpoint": "/api/summarization/",
        "method": "POST",
        "summary": "Ergonomic wrapper: summarize Alefba documents (word or bullet).",
        "persian": "خلاصه‌سازی اسناد الفبا (نقطه ورود ساده).",
    },
    "fahm_generate_letter": {
        "name": "fahm_generate_letter",
        "endpoint": "/api/letter/",
        "method": "POST",
        "summary": "Generate a piece of text (e.g. a letter) from a topic/instruction.",
        "persian": "تولید متن (مثلاً نامه) بر اساس موضوع.",
    },
    "fahm_correct_text": {
        "name": "fahm_correct_text",
        "endpoint": "/api/text-correction/",
        "method": "POST",
        "summary": "Correct/edit text according to a free-form instruction.",
        "persian": "تصحیح و ویرایش متن.",
    },
    "fahm_classify": {
        "name": "fahm_classify",
        "endpoint": "/api/classification/",
        "method": "POST",
        "summary": "Classify Alefba documents into one of a supplied set of labels.",
        "persian": "دسته‌بندی چند سند بر اساس برچسب‌ها.",
    },
    "fahm_extract_information": {
        "name": "fahm_extract_information",
        "endpoint": "/api/information-extraction/",
        "method": "POST",
        "summary": "Answer a list of questions against each of several Alefba documents.",
        "persian": "پاسخ به سوالات روی چند سند.",
    },
    "healthcheck": {
        "name": "healthcheck",
        "endpoint": "/api/healthcheck",
        "method": "GET",
        "summary": "Probe connectivity/health of a configured instance.",
        "persian": "بررسی سلامت ای‌پی‌آی.",
    },
    "list_instances": {
        "name": "list_instances",
        "endpoint": "(local)",
        "method": "-",
        "summary": "List configured instance names and base URLs (no secrets).",
        "persian": "فهرست نمونه‌های پیکربندی‌شده.",
    },
    "roshan_fahm_docs": {
        "name": "roshan_fahm_docs",
        "endpoint": "(local)",
        "method": "-",
        "summary": "Return documentation about Fahm and this server's tools.",
        "persian": "مستندات فهم و ابزارهای این سرور.",
    },
}


def tool_names() -> list[str]:
    """Return the names of all catalogued tools."""
    return list(TOOLS)


def describe_service() -> dict[str, str]:
    """Return the service metadata dictionary."""
    return dict(SERVICE)
