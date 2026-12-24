"""Unit selection, validation, and display-unit mapping for Open-Meteo."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from mcp_weather.shared.http_utils import MalformedProviderPayloadError
from mcp_weather.shared.models import UnitChoice, UnitSystem

_RAW_UNITS: dict[UnitSystem, dict[str, str]] = {
    "metric": {
        "temperature_2m": "°C",
        "apparent_temperature": "°C",
        "relative_humidity_2m": "%",
        "precipitation": "mm",
        "rain": "mm",
        "showers": "mm",
        "snowfall": "cm",
        "snow_depth": "m",
        "precipitation_probability": "%",
        "wind_speed_10m": "km/h",
        "wind_gusts_10m": "km/h",
        "wind_direction_10m": "°",
        "cloud_cover": "%",
        "uv_index": "",
    },
    "imperial": {
        "temperature_2m": "°F",
        "apparent_temperature": "°F",
        "relative_humidity_2m": "%",
        "precipitation": "inch",
        "rain": "inch",
        "showers": "inch",
        "snowfall": "inch",
        "snow_depth": "ft",
        "precipitation_probability": "%",
        "wind_speed_10m": "mp/h",
        "wind_gusts_10m": "mp/h",
        "wind_direction_10m": "°",
        "cloud_cover": "%",
        "uv_index": "",
    },
}

_SECTION_KEYS: dict[str, tuple[str, ...]] = {
    "current": (
        "temperature_2m",
        "apparent_temperature",
        "relative_humidity_2m",
        "precipitation",
        "rain",
        "showers",
        "snowfall",
        "wind_speed_10m",
        "wind_gusts_10m",
        "wind_direction_10m",
        "cloud_cover",
        "uv_index",
    ),
    "hourly": (
        "temperature_2m",
        "apparent_temperature",
        "relative_humidity_2m",
        "precipitation_probability",
        "precipitation",
        "rain",
        "showers",
        "snowfall",
        "snow_depth",
        "wind_speed_10m",
        "wind_gusts_10m",
        "wind_direction_10m",
        "cloud_cover",
        "uv_index",
    ),
}

_US_COUNTRY_NAMES = {"united states", "united states of america", "usa"}


def normalize_country_code(value: object) -> str | None:
    """Normalize a two-letter ISO 3166-1 alpha-2 country code, else None."""
    if not isinstance(value, str):
        return None
    code = value.strip().upper()
    if len(code) == 2 and code.isalpha():
        return code
    return None


def resolve_unit_system(
    units: UnitChoice,
    country_code: object = None,
    country: str = "",
) -> UnitSystem:
    """Resolve explicit metric/imperial or explicit auto by location country."""
    if units == "auto":
        if normalize_country_code(country_code) == "US" or (
            country.strip().casefold() in _US_COUNTRY_NAMES
        ):
            return "imperial"
        return "metric"
    if units not in ("metric", "imperial"):
        raise ValueError("Invalid units")
    return units


@dataclass(frozen=True)
class UnitProfile:
    """Canonical display units for a resolved system."""

    system: UnitSystem
    temperature: str
    wind_speed: str
    precipitation: str
    snowfall: str
    snow_depth: str


def unit_profile(system: UnitSystem) -> UnitProfile:
    """Return canonical display units for metric or imperial output."""
    if system == "imperial":
        return UnitProfile(
            system=system,
            temperature="°F",
            wind_speed="mph",
            precipitation="in",
            snowfall="in",
            snow_depth="ft",
        )
    return UnitProfile(
        system=system,
        temperature="°C",
        wind_speed="km/h",
        precipitation="mm",
        snowfall="cm",
        snow_depth="m",
    )


def request_unit_params(system: UnitSystem) -> dict[str, str]:
    """Open-Meteo request parameters for the selected unit system."""
    if system == "imperial":
        return {
            "temperature_unit": "fahrenheit",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
        }
    return {
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }


def validate_provider_units(
    data: Mapping[str, Any],
    system: UnitSystem,
    sections: tuple[str, ...] = ("current", "hourly"),
) -> None:
    """Validate Open-Meteo unit metadata for the requested unit system."""
    expected = _RAW_UNITS[system]
    required_keys = {
        "temperature_2m",
        "apparent_temperature",
        "precipitation",
        "rain",
        "showers",
        "snowfall",
        "snow_depth",
        "wind_speed_10m",
        "wind_gusts_10m",
    }
    for section in sections:
        units = data.get(f"{section}_units")
        if not isinstance(units, Mapping):
            raise MalformedProviderPayloadError(f"missing {section}_units metadata")
        for key in _SECTION_KEYS[section]:
            expected_unit = expected[key]
            if key in required_keys or key in units:
                actual = units.get(key)
                if actual != expected_unit:
                    raise MalformedProviderPayloadError(
                        f"unexpected {section} unit metadata for {key}"
                    )
