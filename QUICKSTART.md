# Weather MCP Server

An MCP server providing weather data via the Open-Meteo API, built on
[mcp-service-kit](https://github.com/geosp/mcp-service-kit).

## Features

- FastMCP integration for AI tool access
- Tools: `get_hourly_weather(location)` and `geocode_location(location)`
- Caching of geocoding results (in memory by default; Redis optional)
- Free Open-Meteo API (no API key required)
- Support for stdio and HTTP transports

## Quick Start

This project uses `uv` for Python package management and requires Python 3.11+.

### Setup

```bash
# Set up the development environment
./setup-dev.sh
```

### Run the Server

```bash
# stdio transport (for local MCP clients)
uv run mcp-weather

# HTTP transport on port 3000
./run-server.sh

# Extra arguments are passed through to mcp-weather
./run-server.sh --port 3001 --log-level DEBUG

# Or in Docker, on port 3000 (see README.md#run-with-docker-compose)
docker compose up -d
```

In HTTP mode the MCP endpoint is **http://localhost:3000/mcp/**. It is served without
authentication; put it behind a gateway (e.g. agentgateway) when exposing it.

Configuration comes from environment variables or a `.env` file (`MCP_HOST`, `MCP_PORT`,
`WEATHER_CACHE_BACKEND`, ...). See [README.md](README.md#environment-variables-reference) for the full list.

### Testing

With the HTTP server running, in another terminal:

```bash
# Default location (Tallahassee, FL, USA)
./test-mcp.sh

# Specific location
./test-mcp.sh "Vancouver, Canada"

# Different endpoint, e.g. through a gateway that requires a token
MCP_URL=http://your-gateway/weather/mcp/ MCP_TOKEN=... ./test-mcp.sh
```

### VS Code

`.vscode/mcp.json` defines a `weather` (stdio) server and a `weather-http` server pointing at
`http://localhost:3000/mcp/`.

## Development

The server is built on [mcp-service-kit](https://github.com/geosp/mcp-service-kit). If you want
to build your own MCP server, start from that repository.

## License

MIT
