#!/bin/bash
# run-server.sh - Run the Weather MCP Server over HTTP with uv
#
# Usage: ./run-server.sh [--port 3000] [--log-level DEBUG]

set -e

echo "🚀 Starting Weather MCP Server (HTTP transport)..."
uv run mcp-weather --mode http --no-auth "$@"
