"""Shared test setup: block accidental outbound HTTP requests."""

from typing import Any

import pytest


class OutboundHttpBlockedError(BaseException):
    """Raised when test code attempts an outbound HTTP request."""


class BlockedClientSession:
    """Stand-in for aiohttp.ClientSession that blocks outbound requests."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    async def __aenter__(self) -> "BlockedClientSession":
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False

    def get(self, *args: Any, **kwargs: Any) -> Any:
        raise OutboundHttpBlockedError("blocked outbound HTTP request in tests")

    def post(self, *args: Any, **kwargs: Any) -> Any:
        raise OutboundHttpBlockedError("blocked outbound HTTP request in tests")

    async def _request(self, *args: Any, **kwargs: Any) -> Any:
        raise OutboundHttpBlockedError("blocked outbound HTTP request in tests")


OUTBOUND_GUARD_TARGETS = [
    "mcp_weather.weather_service.ClientSession",
    "mcp_weather.geocoding_service.ClientSession",
    "mcp_weather.features.geocoding.tool.ClientSession",
    "mcp_weather.weather_alerts_service.ClientSession",
    "mcp_weather.features.weather_alerts.tool.ClientSession",
]


@pytest.fixture(autouse=True)
def block_outbound_http(monkeypatch: pytest.MonkeyPatch) -> None:
    for target in OUTBOUND_GUARD_TARGETS:
        monkeypatch.setattr(target, BlockedClientSession)
