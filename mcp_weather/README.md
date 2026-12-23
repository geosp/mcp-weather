# MCP Weather Service - Feature-Based Architecture

## Overview

The MCP Weather service uses a feature-based architecture: the codebase is organized by
features rather than by technical layers, making it easier to maintain and extend. Server
infrastructure (base classes, CLI, config, cache) comes from
[mcp-service-kit](https://github.com/geosp/mcp-service-kit).

Release 0.5.0 provides four tools with typed outputs: rolling hourly forecasts, daily forecasts,
authoritative US NWS weather alerts with typed status/coverage, and geocoding. Forecast tools
support explicit `metric`/`imperial`/`auto` units, offset-aware timestamps, provenance, and
per-call `request_id`; alerts bypass the geocoding cache and are never cached.

## Architecture

```
mcp_weather/
├── features/                 # Feature modules
│   ├── __init__.py          # Exports all features
│   ├── README.md            # Documentation for feature-based structure
│   ├── hourly_weather/      # get_hourly_weather tool
│   │   ├── models.py        # Feature-specific models
│   │   ├── instructions.md  # Tool description for the AI
│   │   └── tool.py          # MCP tool registration
│   ├── daily_weather/       # get_daily_weather tool
│   │   ├── models.py
│   │   ├── instructions.md
│   │   └── tool.py
│   ├── weather_alerts/      # get_weather_alerts tool
│   │   ├── models.py
│   │   ├── instructions.md
│   │   └── tool.py
│   └── geocoding/           # geocode_location tool
│       ├── models.py
│       ├── instructions.md
│       └── tool.py
├── shared/                  # Shared components
│   ├── README.md
│   ├── models.py            # Shared models
│   ├── time_utils.py        # Timezone, UTC clock, RFC 3339 formatting
│   ├── units.py             # Unit profiles and provider metadata validation
│   ├── correlation.py       # Per-call request correlation
│   └── http_utils.py        # Bounded provider JSON reading
└── ...                      # config, services (weather, alerts, geocoding), server
```

## Key Components

### Features

Each feature is self-contained with its own:
- Models: Feature-specific data structures
- Tool: MCP tool implementation
- Instructions: The tool's docstring, loaded from `instructions.md`

### Enhanced Location Handling

The service includes built-in enhanced location handling capabilities:
- **City, Country format support**: Better handling of locations like "Paris, France" vs "Paris, Texas"
- **State/Province handling**: Support for formats like "Cleveland, GA" to distinguish from "Cleveland, OH"
- **Special character support**: Properly handles names with accents like "São Paulo" or "München"
- **Smart caching**: Prevents cache collisions between similarly named cities in different regions

This is implemented in `GeocodingService` and `WeatherService`, which cache resolved
coordinates (in memory by default, or in Redis with `WEATHER_CACHE_BACKEND=redis`).

### Shared Components

Common code used across features:
- Models: Measurements, wind data, coordinates

## Benefits

- **Cohesion**: Related code is kept together
- **Isolation**: Features are isolated, reducing dependencies
- **Maintainability**: Easier to understand and maintain
- **Scalability**: Easier to add new features
- **Testability**: Features can be tested in isolation

## Adding New Features

1. Create a directory in `features/`
2. Add `models.py`, `instructions.md` and `tool.py` (with a `register_tool(mcp, service)` function)
3. Export the feature in `features/__init__.py`
4. Call its `register_tool` from `WeatherMCPService.register_mcp_tools` in `server.py`

## Future Enhancements

- Feature-specific configuration
- Feature testing framework
- Additional weather features (historical data, etc.)
