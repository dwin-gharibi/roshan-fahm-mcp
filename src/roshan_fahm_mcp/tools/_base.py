from __future__ import annotations

import functools
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RoshanError
from ..guardrails import ValidationError, redact_text

logger = logging.getLogger("roshan_fahm_mcp.tools")

ToolFn = Callable[..., Awaitable[Any]]


def wrap_errors(func: ToolFn) -> ToolFn:
    """Decorate a tool coroutine to return structured errors instead of raising.

    The wrapper preserves the wrapped function's signature (via
    :func:`functools.wraps`) so FastMCP still exposes every parameter — including
    ``instance`` — in the tool's input schema.
    """

    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return await func(*args, **kwargs)
        except ValidationError as exc:
            return {"error": "validation_error", "message": str(exc)}
        except KeyError as exc:
            return {"error": "unknown_instance", "message": str(exc).strip('"')}
        except RoshanError as exc:
            return {
                "error": "api_error",
                "status_code": exc.status_code,
                "message": str(exc),
            }
        except Exception as exc:
            logger.exception("Unexpected error in tool %s", func.__name__)
            return {"error": "internal_error", "message": redact_text(str(exc))}

    return wrapper


def register(mcp: FastMCP, func: ToolFn) -> ToolFn:
    """Register an (already error-wrapped) tool function on ``mcp``."""
    mcp.tool(name=func.__name__, description=func.__doc__)(func)
    return func
