import pytest


def test_outbound_guard_blocks_sync_request_methods() -> None:
    from mcp_weather.features.geocoding import tool

    session = tool.ClientSession()

    with pytest.raises(AssertionError, match="blocked outbound HTTP"):
        session.get("https://example.invalid")


async def test_outbound_guard_blocks_async_requests_but_allows_context_entry() -> None:
    from mcp_weather.features.geocoding import tool

    async with tool.ClientSession() as session:
        with pytest.raises(AssertionError, match="blocked outbound HTTP"):
            await session._request("GET", "https://example.invalid")
