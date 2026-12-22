#!/bin/bash
# setup-dev.sh - Set up development environment using uv

# Exit on error
set -e

echo "Setting up Weather MCP development environment with uv"
echo "========================================================="

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "uv is not installed"
    echo "Please install uv with:"
    echo "curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Sync the locked environment (creates .venv and installs dev dependencies)
echo "Syncing locked environment with uv..."
uv sync --locked

echo ""
echo "Environment setup complete!"
echo ""
echo "To start the Weather MCP server:"
echo "   # stdio transport:"
echo "   uv run mcp-weather"
echo ""
echo "   # HTTP transport (MCP endpoint at http://localhost:3000/mcp):"
echo "   ./run-server.sh"
echo ""
echo "To test a running HTTP server with the MCP client:"
echo "   ./test-mcp.sh [LOCATION]"
