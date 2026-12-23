import importlib.util
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def load_client() -> Any:
    path = ROOT / "tools" / "test_weather_mcp_client.py"
    spec = importlib.util.spec_from_file_location("weather_test_client", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_parser_defaults_to_mcp_endpoint(monkeypatch) -> None:
    monkeypatch.delenv("MCP_URL", raising=False)

    args = load_client().build_parser().parse_args([])

    assert args.url == "http://localhost:3000/mcp"


def test_extract_structured_content_success() -> None:
    result = SimpleNamespace(is_error=False, structured_content={"location": "Tallahassee"})

    data, error = load_client().extract_structured_content(result)

    assert data == {"location": "Tallahassee"}
    assert error is None


def test_extract_structured_content_structured_error() -> None:
    result = SimpleNamespace(
        is_error=True,
        structured_content={"error": {"code": "tool_error", "message": "Invalid location"}},
    )

    data, error = load_client().extract_structured_content(result)

    assert data is None
    assert error == "Tool error [tool_error]: Invalid location"
