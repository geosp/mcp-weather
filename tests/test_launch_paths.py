from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent


def read(path: str) -> str:
    return (ROOT / path).read_text()


def load_yaml(relative_path: str) -> Any:
    return yaml.safe_load(read(relative_path))


def walk(node: Any) -> Iterator[dict[str, Any]]:
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from walk(item)


def container_with_http_args(document: Any) -> dict[str, Any]:
    matches = [
        node
        for node in walk(document)
        if isinstance(node.get("args"), list)
        and "--mode" in node["args"]
        and "http" in node["args"]
    ]
    assert len(matches) == 1
    return matches[0]


def test_k8s_deployments_pass_no_auth_and_eager_discovery_env() -> None:
    for path in [
        "examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml",
        "examples/kubernetes/weather-mcp-mcp.yml",
    ]:
        container = container_with_http_args(load_yaml(path))
        args = container["args"]
        assert "--no-auth" in args, path
        assert "--tool-discovery" not in args, path
        env_entries = container["env"]
        discovery_entries = [
            entry for entry in env_entries if entry.get("name") == "MCP_TOOL_DISCOVERY"
        ]
        assert discovery_entries == [{"name": "MCP_TOOL_DISCOVERY", "value": "eager"}], path


def test_compose_command_and_env() -> None:
    compose = load_yaml("compose.yaml")
    service = compose["services"]["mcp-weather"]
    command = service["command"]
    assert "--no-auth" in command
    assert "--tool-discovery" not in command
    assert service["environment"]["MCP_TOOL_DISCOVERY"] == "${MCP_TOOL_DISCOVERY:-eager}"
    assert service["ports"] == ["${MCP_PUBLISH_ADDR:-127.0.0.1}:${MCP_PORT:-3001}:3000"]
    assert "http://localhost:3001/mcp" in read("compose.yaml")
    assert "http://localhost:3001/mcp/" not in read("compose.yaml")


def test_run_server_script_passes_no_auth() -> None:
    lines = [line.strip() for line in read("run-server.sh").splitlines()]
    assert 'uv run mcp-weather --mode http --no-auth "$@"' in lines
    assert "--tool-discovery" not in read("run-server.sh")


def test_launch_paths_contain_no_trailing_slash_mcp_urls() -> None:
    for path in [
        "compose.yaml",
        "run-server.sh",
        ".vscode/mcp.json",
        "examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml",
        "examples/kubernetes/weather-mcp-mcp.yml",
    ]:
        assert "/mcp/" not in read(path), path


def test_vscode_config_is_url_only_and_uses_mcp_endpoint() -> None:
    text = read(".vscode/mcp.json")
    assert '"url": "http://localhost:3000/mcp"' in text
    assert "uv run mcp-weather --mode http --no-auth" in text
    http_block = text.split('"weather-http":', 1)[1]
    assert '"command"' not in http_block
    assert '"args"' not in http_block


def test_embedded_vscode_http_url_ends_in_mcp() -> None:
    text = read("examples/kubernetes/weather-mcp-mcp.yml")
    assert '"url": "http://agentgateway.mixwarecs-home.net/weather-mcp-dynamic/mcp"' in text
    assert '"url": "http://agentgateway.mixwarecs-home.net/weather-mcp-dynamic/"' not in text
