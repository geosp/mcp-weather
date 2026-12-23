# Shared Components

This directory contains shared components used across multiple features in the MCP Weather service.

## Components

- `models.py` - Shared data models: `Measurement`, `WindData`, `Coordinates`, `LocationRequest`, `WindDirection`, unit choices
- `time_utils.py` - UTC clock, IANA timezone parsing, RFC 3339/offset-aware formatting, provider date labels
- `units.py` - metric/imperial/auto unit profiles and provider unit metadata validation
- `correlation.py` - per-call request ID context and correlation middleware/log helper
- `http_utils.py` - bounded 2 MiB provider JSON reader with malformed-payload errors

Provider-facing tools raise FastMCP `ToolError`s for expected provider/location failures; alerts
use typed `unavailable`/`unsupported` results so outages are not confused with no active alerts.

## Future Components

Future shared components might include:
- `validation.py` - Shared validation logic
- `config.py` - Common configuration models

## Usage Guidelines

When deciding where to place code, follow these guidelines:

1. If a model is used in multiple features, place it in `shared/models.py`
2. If a model is specific to a feature, place it in `features/<feature>/models.py`
3. If a utility function is used in multiple features, place it in `shared/utils.py` (future)
4. If a utility is specific to a feature, place it in the feature's directory