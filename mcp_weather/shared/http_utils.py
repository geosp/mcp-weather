"""Bounded provider response reading and JSON decoding helpers."""

from __future__ import annotations

import json
from typing import Any, cast

MAX_PROVIDER_RESPONSE_BYTES = 2 * 1024 * 1024
_READ_CHUNK_SIZE = 64 * 1024


class MalformedProviderPayloadError(ValueError):
    """Raised when a provider returns a structurally invalid or oversized payload."""


async def _read_bounded(content: Any, max_bytes: int) -> bytes:
    """Read a stream to EOF, enforcing a hard byte cap without trusting one read()."""
    parts: list[bytes] = []
    total = 0
    while True:
        chunk = await content.read(_READ_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise MalformedProviderPayloadError("provider response exceeded size limit")
        parts.append(chunk)
    return b"".join(parts)


async def read_provider_json(
    response: Any,
    max_bytes: int = MAX_PROVIDER_RESPONSE_BYTES,
) -> dict[str, Any]:
    """Read a bounded response body to EOF and decode it as a JSON object.

    Network exceptions (aiohttp ClientError/TimeoutError) propagate so callers can map
    them to their existing provider-failure behavior. JSON decode and payload-shape
    errors raise MalformedProviderPayloadError.
    """
    content = getattr(response, "content", None)
    if content is not None and hasattr(content, "read"):
        raw = await _read_bounded(content, max_bytes)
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
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise MalformedProviderPayloadError("provider response is not valid JSON") from None
        serialized = json.dumps(data, separators=(",", ":")).encode()
        if len(serialized) > max_bytes:
            raise MalformedProviderPayloadError("provider response exceeded size limit")

    if not isinstance(data, dict):
        raise MalformedProviderPayloadError("provider response must be a JSON object")
    return cast(dict[str, Any], data)
