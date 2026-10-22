#!/bin/bash
# test-mcp.sh - Run the MCP test client against a running HTTP server
#
# Usage: ./test-mcp.sh [LOCATION]
#   MCP_URL    MCP endpoint (default: http://localhost:3000/mcp/)
#   MCP_TOKEN  Optional Bearer token, e.g. when going through a gateway

set -e

echo "🧪 Running Weather MCP client test..."
uv run python tools/test_weather_mcp_client.py "$@"
