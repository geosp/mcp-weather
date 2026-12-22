import importlib

import pytest
from conftest import OutboundHttpBlockedError


@pytest.mark.parametrize(
    "module_name",
    [
        "mcp_weather.weather_service",
        "mcp_weather.geocoding_service",
        "mcp_weather.features.geocoding.tool",
    ],
)
def test_outbound_guard_blocks_sync_requests_for_all_bindings(module_name: str) -> None:
    module = importlib.import_module(module_name)
    session = module.ClientSession()

    with pytest.raises(OutboundHttpBlockedError, match="blocked outbound HTTP"):
        session.get("https://example.invalid")


async def test_outbound_guard_blocks_async_requests_but_allows_context_entry() -> None:
    from mcp_weather.features.geocoding import tool

    async with tool.ClientSession() as session:
        with pytest.raises(OutboundHttpBlockedError, match="blocked outbound HTTP"):
            await session._request("GET", "https://example.invalid")
