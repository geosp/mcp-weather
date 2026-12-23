"""Bounded provider response reading and JSON decoding helpers."""

from __future__ import annotations

import json
from typing import Any, cast

MAX_PROVIDER_RESPONSE_BYTES = 2_000_000


class MalformedProviderPayloadError(ValueError):
    """Raised when a provider returns a structurally invalid or oversized payload."""


async def read_provider_json(
    response: Any,
    max_bytes: int = MAX_PROVIDER_RESPONSE_BYTES,
) -> dict[str, Any]:
    """Read a bounded response body and decode it as a JSON object.

    Network exceptions (aiohttp ClientError/TimeoutError) propagate so callers can map
    them to their existing provider-failure behavior. JSON decode and payload-shape
    errors raise MalformedProviderPayloadError so callers can map them to internal_error
    or typed alert unavailability.
    """
    content = getattr(response, "content", None)
    if content is not None and hasattr(content, "read"):
        raw = await content.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise MalformedProviderPayloadError("provider response exceeded size limit")
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise MalformedProviderPayloadError("provider response is not valid JSON") from None
    else:
        from aiohttp import ContentTypeError

        try:
            data = await response.json()
        except ContentTypeError:
            raise MalformedProviderPayloadError("provider response is not JSON") from None

    if not isinstance(data, dict):
        raise MalformedProviderPayloadError("provider response must be a JSON object")
    return cast(dict[str, Any], data)
