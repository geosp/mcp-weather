# Feature-Based Architecture

This document explains the feature-based architecture implemented in the MCP Weather service.

## Overview

The feature-based architecture organizes code by features rather than by technical layers.
Each feature has its own models, tool implementation and tool instructions in a self-contained directory.

## Advantages

- **Cohesion**: Related code is kept together
- **Isolation**: Features are isolated from each other, reducing dependencies
- **Maintainability**: Easier to understand and maintain each feature
- **Scalability**: Makes it easier to add new features without modifying existing code
- **Testability**: Features can be tested in isolation

## Directory Structure

```
mcp_weather/
├── features/                 # Feature modules
│   ├── __init__.py          # Exports all features
│   ├── hourly_weather/      # get_hourly_weather tool
│   │   ├── __init__.py
│   │   ├── models.py        # Feature-specific models
│   │   ├── instructions.md  # Tool description for the AI
│   │   └── tool.py          # MCP tool registration
│   └── geocoding/           # geocode_location tool
│       ├── __init__.py
│       ├── models.py
│       ├── instructions.md
│       └── tool.py
├── shared/                  # Shared components
│   └── models.py            # Shared models
└── ...                      # Other modules
```

## Components

### Features

Each feature should have:

1. **models.py** - Feature-specific data models
2. **tool.py** - `register_tool(mcp, service)`, which registers the MCP tool
3. **instructions.md** - The tool docstring, injected with `inject_docstring` / `load_instruction` from `mcp_service_kit.utils`

### Shared Components

Common code used across features is placed in the `shared` directory:

1. **models.py** - Common data models (measurements, wind, coordinates)

## Adding a New Feature

1. Create a new directory in `features/`
2. Add the required components (models, tool, instructions)
3. Export the feature in `features/__init__.py`
4. Register it in `WeatherMCPService.register_mcp_tools` in `server.py`

## Integration

`server.py` registers each feature's tools in `WeatherMCPService.register_mcp_tools`, passing
in the service the tool needs (`WeatherService` or `GeocodingService`). Errors are raised as
FastMCP `ToolError`s.

## Future Enhancements

- Feature-specific configuration
- Feature testing framework
