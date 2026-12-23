import ast
import importlib
from pathlib import Path

import pytest
from conftest import OUTBOUND_GUARD_TARGETS, OutboundHttpBlockedError


@pytest.mark.parametrize(
    "module_name",
    [
        "mcp_weather.weather_service",
        "mcp_weather.geocoding_service",
        "mcp_weather.features.geocoding.tool",
        "mcp_weather.weather_alerts_service",
        "mcp_weather.features.weather_alerts.tool",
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


def test_outbound_guard_covers_every_client_session_binding() -> None:
    package_root = Path(__file__).resolve().parent.parent / "mcp_weather"
    bindings: set[str] = set()
    for path in package_root.rglob("*.py"):
        tree = ast.parse(path.read_text())
        relative = path.relative_to(package_root.parent).with_suffix("")
        module_name = ".".join(relative.parts)
        if module_name.endswith(".__init__"):
            module_name = module_name[: -len(".__init__")]
        imports_session = any(
            isinstance(node, ast.ImportFrom)
            and node.module is not None
            and (node.module == "aiohttp" or node.module.startswith("aiohttp."))
            and any(alias.name == "ClientSession" for alias in node.names)
            for node in ast.walk(tree)
        )
        if imports_session:
            bindings.add(f"{module_name}.ClientSession")
    assert bindings == set(OUTBOUND_GUARD_TARGETS)
