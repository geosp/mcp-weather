from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LAUNCH_FILES = [
    "compose.yaml",
    "run-server.sh",
    "examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml",
    "examples/kubernetes/weather-mcp-mcp.yml",
]

SERVER_ENV_FILES = [
    "compose.yaml",
    "examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml",
    "examples/kubernetes/weather-mcp-mcp.yml",
]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_http_launch_paths_pass_no_auth_and_do_not_hardcode_discovery_flag() -> None:
    for path in LAUNCH_FILES:
        text = read(path)
        assert "--no-auth" in text, path
        assert "--tool-discovery" not in text, path


def test_http_launch_paths_set_eager_discovery_env() -> None:
    for path in SERVER_ENV_FILES:
        text = read(path)
        assert "MCP_TOOL_DISCOVERY" in text, path
        assert '"eager"' in text or "-eager" in text, path


def test_launch_paths_use_mcp_endpoint_without_trailing_slash() -> None:
    launch_text = {path: read(path) for path in LAUNCH_FILES}
    launch_text[".vscode/mcp.json"] = read(".vscode/mcp.json")
    for path, text in launch_text.items():
        assert "/mcp/" not in text, path

    assert "http://localhost:3001/mcp" in launch_text["compose.yaml"]
    assert '"url": "http://localhost:3000/mcp"' in launch_text[".vscode/mcp.json"]
    assert (
        "http://agentgateway.mixwarecs-home.net/weather-mcp-dynamic/mcp"
        in launch_text["examples/kubernetes/weather-mcp-mcp.yml"]
    )


def test_compose_keeps_loopback_publish_default() -> None:
    assert "${MCP_PUBLISH_ADDR:-127.0.0.1}" in read("compose.yaml")
