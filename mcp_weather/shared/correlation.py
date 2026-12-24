"""Per-call request correlation helpers."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, Token
from typing import Any

from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools.base import ToolResult
from mcp_types import CallToolRequestParams

_REQUEST_ID: ContextVar[str | None] = ContextVar("weather_request_id", default=None)

logger = logging.getLogger(__name__)


def new_request_id() -> str:
    """Return a new opaque request correlation identifier."""
    return uuid.uuid4().hex


def get_request_id() -> str | None:
    """Return the active request correlation identifier, if any."""
    return _REQUEST_ID.get()


@contextmanager
def request_context(request_id: str | None = None) -> Iterator[str]:
    """Enter a request correlation scope, reusing an active ID when present."""
    current = request_id or get_request_id() or new_request_id()
    token: Token[str | None] = _REQUEST_ID.set(current)
    try:
        yield current
    finally:
        _REQUEST_ID.reset(token)


def correlation_log(
    target_logger: logging.Logger,
    level: int,
    message: str,
    *args: Any,
    **extra: Any,
) -> None:
    """Log a message with the active request ID and safe structured extra fields."""
    request_id = get_request_id()
    log_extra = dict(extra)
    prefix = ""
    if request_id is not None:
        log_extra["request_id"] = request_id
        prefix = f"[request_id={request_id}] "
    target_logger.log(level, prefix + message, *args, extra=log_extra)


class RequestCorrelationMiddleware(Middleware):
    """Bind one correlation ID to each top-level tool call."""

    async def on_call_tool(
        self,
        context: MiddlewareContext[CallToolRequestParams],
        call_next: CallNext[CallToolRequestParams, ToolResult],
    ) -> ToolResult:
        if get_request_id() is not None:
            return await call_next(context)
        with request_context():
            correlation_log(logger, logging.DEBUG, "MCP tool call started")
            return await call_next(context)
