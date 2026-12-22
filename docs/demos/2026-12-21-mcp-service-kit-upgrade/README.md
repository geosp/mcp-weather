# Manual HTTP smoke check · Upgrade mcp-service-kit to v0.4.1

- **Result:** pass
- **Machine:** AMD Ryzen 9 8945HS with Radeon 780M Graphics, 16 logical CPUs; Linux x86_64 (Fedora kernel 7.3.9-300.fc45); no discrete GPU used.
- **Versions:** commit `b69d110`; Python 3.13.9; uv 0.9.4 (runtime) and uv 0.13.5 (lock check); mcp-service-kit 0.4.1; FastMCP 4.1.3; mcp-weather 0.4.0.
- **Who ran it:** Kilo agent, delegated by the owner.

## Commands

Auth refusal without `--no-auth`:

```bash
uv run mcp-weather --mode http --port 3999
```

Started the server on loopback for the smoke check:

```bash
uv run mcp-weather --mode http --host 127.0.0.1 --port 3998 --no-auth
```

Client success call and structured error call:

```bash
uv run python tools/test_weather_mcp_client.py --url http://127.0.0.1:3998/mcp "Tallahassee, FL"
uv run python tools/test_weather_mcp_client.py --url http://127.0.0.1:3998/mcp "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```

The second input is a 101-character string, used to exercise the semantic location-length failure.

## Observations

- Without `--no-auth`, the process logged `Configuration error: HTTP transport has auth enabled,
  but create_auth_provider() returned None...` and exited before serving.
- With `--no-auth`, the server listened on `127.0.0.1:3998` and the client connected to
  `http://127.0.0.1:3998/mcp`.
- Eager tool discovery listed `get_hourly_weather` and `geocode_location` directly.
- The valid location call succeeded against Open-Meteo: Tallahassee, United States, 6.5°C, feels
  like 3.6°C, clear sky, humidity 81.0%, wind 9.4 km/h NE, and a 3-hour forecast was displayed from
  typed `structuredContent`.
- The 101-character location returned `❌ Tool error [tool_error]: Invalid location` with no raw
  echo beyond the client's own input line.
- `geocode_location` and dynamic discovery were covered by automated contract tests, not by this
  manual smoke check.
