from key_value.aio.stores.null import NullStore

from mcp_weather.geocoding_service import GeocodingService


def make_service() -> GeocodingService:
    return GeocodingService("https://geocoding-api.open-meteo.com/v1/search", NullStore())


def test_parse_city_country() -> None:
    assert make_service()._parse_location("Vancouver, Canada") == (
        "Vancouver",
        None,
        "Canada",
    )


def test_parse_city_with_us_state_abbreviation() -> None:
    assert make_service()._parse_location("Cleveland, GA") == (
        "Cleveland",
        "GA",
        "United States",
    )


def test_parse_city_with_full_us_state_name() -> None:
    assert make_service()._parse_location("Atlanta, Georgia") == (
        "Atlanta",
        "GA",
        "United States",
    )


def test_parse_three_part_location_normalizes_country_variant() -> None:
    assert make_service()._parse_location("New York, NY, USA") == (
        "New York",
        "NY",
        "United States",
    )


def test_parse_location_preserves_non_variant_country() -> None:
    assert make_service()._parse_location("Toronto, Ontario, Canada") == (
        "Toronto",
        "Ontario",
        "Canada",
    )
