from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from ..client import RoshanClient
from ..config import get_settings


async def run_with_client(
    instance: str | None,
    func: Callable[[RoshanClient], Awaitable[Any]],
) -> Any:
    """Resolve ``instance``, build a client, run ``func``, and always close it.

    ``func`` receives the live :class:`RoshanClient` and returns the parsed
    result that should be handed back to the MCP caller.
    """
    config = get_settings().resolve(instance)
    client = RoshanClient(config)
    try:
        return await func(client)
    finally:
        await client.aclose()


def trim(value: Any, *, max_len: int = 20000) -> Any:
    """Recursively cap very long strings so tool output stays manageable.

    Long ``result`` payloads (e.g. a full document translation) are truncated
    with an explicit marker rather than flooding the model's context.
    """
    if isinstance(value, str):
        if len(value) > max_len:
            return value[:max_len] + f"\n…[truncated {len(value) - max_len} chars]"
        return value
    if isinstance(value, dict):
        return {k: trim(v, max_len=max_len) for k, v in value.items()}
    if isinstance(value, list):
        return [trim(v, max_len=max_len) for v in value]
    return value
