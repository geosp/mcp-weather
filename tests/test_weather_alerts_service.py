import asyncio
import json
import logging
from datetime import UTC, datetime

import pytest
from aiohttp import ClientError, ClientTimeout
from fastmcp import Client
from fastmcp.exceptions import ToolError
from key_value.aio.stores.memory import MemoryStore
from key_value.aio.stores.null import NullStore

import mcp_weather.weather_alerts_service as alerts_module
from mcp_weather.config import AppConfig, WeatherAPIConfig, WeatherServerConfig
from mcp_weather.features.weather_alerts.models import (
    ALERT_COVERAGE_SCOPE,
    AlertCoverage,
    WeatherAlertsResponse,
)
from mcp_weather.geocoding_service import GeocodingService
from mcp_weather.location_data import LocationData
from mcp_weather.server import WeatherMCPServer, WeatherMCPService
from mcp_weather.shared.correlation import request_context
from mcp_weather.shared.http_utils import MalformedProviderPayloadError
from mcp_weather.weather_alerts_service import WeatherAlertsService

NOW = datetime(2026, 12, 22, 17, 0, tzinfo=UTC)
CAP_BYTES = 2 * 1024 * 1024


def make_location(
    *,
    name: str = "Tallahassee",
    country: str = "United States",
    country_code: str | None = "US",
    timezone: str = "America/New_York",
) -> LocationData:
    return LocationData(
        latitude=30.4383,
        longitude=-84.2807,
        name=name,
        country=country,
        country_code=country_code,
        timezone=timezone,
    )


def points_feature(
    *,
    cwa: object = "TAE",
    forecast_zone: object = "FLZ017",
    county: object = "FLC073",
    time_zone: object = "America/New_York",
    feature_type: object = "Feature",
    properties: object = None,
) -> dict[str, object]:
    if properties is None:
        properties = {
            "cwa": cwa,
            "forecastZone": forecast_zone,
            "county": county,
            "timeZone": time_zone,
        }
    return {"type": feature_type, "properties": properties}


def alert_feature(
    *,
    properties_id: str | None = "alert-prop-id",
    feature_id: str | None = None,
    geometry: object = None,
    **overrides: object,
) -> dict[str, object]:
    properties: dict[str, object] = {
        "id": properties_id,
        "event": "Flood Watch",
        "severity": "Severe",
        "urgency": "Future",
        "certainty": "Possible",
        "headline": "Flood Watch issued for example area",
        "description": "Official provider description.",
        "instruction": "Official provider instructions.",
        "areaDesc": "Example County",
        "status": "Actual",
        "messageType": "Alert",
        "sent": "2026-12-22T12:00:00-05:00",
        "effective": "2026-12-22T12:00:00-05:00",
        "onset": "2026-12-23T06:00:00-05:00",
        "ends": "2026-12-24T06:00:00-05:00",
        "expires": "2026-12-23T12:00:00-05:00",
        "senderName": "NWS Tallahassee FL",
        "web": "https://api.weather.gov/alerts/alert-prop-id",
        "@id": "urn:oid:alert-prop-id",
    }
    if properties_id is None:
        properties.pop("id")
    properties.update(overrides)
    feature: dict[str, object] = {"type": "Feature", "properties": properties}
    if feature_id is not None:
        feature["id"] = feature_id
    if geometry is not None:
        feature["geometry"] = geometry
    return feature


def alerts_collection(features: list[object]) -> dict[str, object]:
    return {"type": "FeatureCollection", "features": features}


def problem_payload(status: object, problem_type: object = None) -> dict[str, object]:
    return {
        "type": problem_type or alerts_module.INVALID_POINT_PROBLEM_TYPE,
        "status": status,
        "title": "Invalid Point",
        "detail": "The requested point is not supported.",
    }


class FakeContent:
    def __init__(self, chunks: list[bytes]):
        self._chunks = list(chunks)

    async def read(self, n: int = -1) -> bytes:
        if not self._chunks:
            return b""
        chunk = self._chunks[0]
        if n is not None and n >= 0 and len(chunk) > n:
            self._chunks[0] = chunk[n:]
            return chunk[:n]
        return self._chunks.pop(0)


class FailingContent:
    def __init__(self, error: Exception):
        self._error = error

    async def read(self, n: int = -1) -> bytes:
        raise self._error


class OversizeContent:
    def __init__(self, total: int):
        self._remaining = total

    async def read(self, n: int = -1) -> bytes:
        if self._remaining <= 0:
            return b""
        size = min(n if n > 0 else 65536, self._remaining)
        self._remaining -= size
        return b"x" * size


class FakeNWSResponse:
    def __init__(
        self,
        *,
        status: int = 200,
        payload: object = None,
        raw: bytes | None = None,
        headers: dict[str, str] | None = None,
        chunks: list[bytes] | None = None,
        content: object | None = None,
        delay: float = 0.0,
    ):
        self.status = status
        self.headers = headers or {}
        self.delay = delay
        if content is not None:
            self.content = content
        elif chunks is not None:
            self.content = FakeContent(chunks)
        elif raw is not None:
            self.content = FakeContent([raw])
        elif payload is not None:
            self.content = FakeContent([json.dumps(payload).encode()])
        else:
            self.content = FakeContent([b"{}"])

    async def __aenter__(self) -> "FakeNWSResponse":
        if self.delay:
            await asyncio.sleep(self.delay)
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False


class FakeNWSSession:
    def __init__(self, responses: list[object]):
        self._responses = list(responses)
        self.calls: list[dict[str, object]] = []

    async def __aenter__(self) -> "FakeNWSSession":
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False

    def get(
        self,
        url: str,
        *,
        params: object = None,
        headers: object = None,
        timeout: object = None,
        **kwargs: object,
    ) -> object:
        self.calls.append({"url": url, "params": params, "headers": headers, "timeout": timeout})
        if not self._responses:
            return FakeNWSResponse(status=500)
        item = self._responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def make_api_config(**overrides: object) -> WeatherAPIConfig:
    values: dict[str, object] = {
        "nws_alerts_url": "https://alerts.example/active",
        "nws_points_url": "https://points.example/points",
        "nws_user_agent": "weather-tests/1.0 (https://example.test)",
    }
    values.update(overrides)
    return WeatherAPIConfig(**values)  # type: ignore[arg-type]


def make_service(
    monkeypatch: pytest.MonkeyPatch,
    *,
    geocode_result: LocationData | None = None,
    geocode_error: Exception | None = None,
    geocode_calls: list[tuple[str, bool]] | None = None,
    store: object | None = None,
    api_config: WeatherAPIConfig | None = None,
) -> WeatherAlertsService:
    records = geocode_calls if geocode_calls is not None else []
    geocoding = GeocodingService(
        "https://geocoding.example/search",
        store if store is not None else NullStore(),  # type: ignore[arg-type]
    )

    async def fake_geocode(session: object, label: str) -> LocationData:
        records.append((label, True))
        if geocode_error is not None:
            raise geocode_error
        return geocode_result or make_location()

    monkeypatch.setattr(geocoding, "geocode_location", fake_geocode)
    return WeatherAlertsService(
        api_config or make_api_config(),
        geocoding,
        clock=lambda: NOW,
    )


def success_session(**alert_overrides: object) -> FakeNWSSession:
    return FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection([alert_feature(**alert_overrides)])),
        ]
    )


async def test_alerts_success_maps_fields_preserves_text_and_ignores_geometry(
    monkeypatch,
) -> None:
    long_description = "D" * 6000
    long_instruction = "I" * 6000
    polygon = {
        "type": "Polygon",
        "coordinates": [[[-84.4, 30.3], [-84.2, 30.3], [-84.2, 30.5], [-84.4, 30.3]]],
    }
    first = alert_feature(
        properties_id="prop-id-a",
        geometry=None,
        event="Flood Watch",
        severity="Severe",
        urgency="Future",
        certainty="Possible",
        headline="Headline A",
        description=long_description,
        instruction=long_instruction,
        areaDesc="Area A",
        status="Actual",
        messageType="Alert",
        sent="2026-12-22T12:00:00-05:00",
        effective="2026-12-22T12:05:00-05:00",
        onset="2026-12-23T06:00:00-05:00",
        ends="2026-12-24T06:00:00-05:00",
        expires="2026-12-23T12:00:00-05:00",
        senderName="NWS A",
        web="https://example.test/alerts/a",
        **{"@id": "urn:oid:a"},
    )
    second = alert_feature(
        properties_id=None,
        feature_id="feature-only-b",
        geometry=polygon,
        event="Tornado Warning",
        severity="Extreme",
        urgency="Immediate",
        certainty="Observed",
        headline="Headline B",
        description="Description B",
        instruction="Take shelter now.",
        areaDesc="Area B",
        status="Actual",
        messageType="Alert",
        sent="2026-12-22T12:10:00-05:00",
        effective="2026-12-22T12:10:00-05:00",
        onset=None,
        ends=None,
        expires="2026-12-22T14:00:00-05:00",
        senderName="NWS B",
        **{"web": None, "@id": None},
    )
    session = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection([first, second])),
        ]
    )
    geocode_calls: list[tuple[str, bool]] = []
    service = make_service(monkeypatch, geocode_calls=geocode_calls)

    response = await service.get_weather_alerts(session, "Tallahassee")

    assert isinstance(response, WeatherAlertsResponse)
    assert response.status == "success"
    assert response.provider == "NWS"
    assert response.coverage == AlertCoverage(
        provider="NWS",
        scope=ALERT_COVERAGE_SCOPE,
        supported=True,
        office="TAE",
        forecast_zone="FLZ017",
        county="FLC073",
    )
    assert response.timezone == "America/New_York"
    assert response.retrieved_at == "2026-12-22T17:00:00Z"
    assert response.request_id
    assert geocode_calls == [("Tallahassee", True)]
    assert len(session.calls) == 2
    assert session.calls[0]["url"] == "https://points.example/points/30.4383,-84.2807"
    assert session.calls[1]["url"] == "https://alerts.example/active"
    assert session.calls[1]["params"] == {"point": "30.4383,-84.2807"}

    alerts = response.alerts
    assert alerts is not None
    assert [alert.id for alert in alerts] == ["feature-only-b", "prop-id-a"]
    extreme, flood = alerts
    assert extreme.id == "feature-only-b"
    assert extreme.event == "Tornado Warning"
    assert extreme.severity == "Extreme"
    assert extreme.urgency == "Immediate"
    assert extreme.certainty == "Observed"
    assert extreme.headline == "Headline B"
    assert extreme.description == "Description B"
    assert extreme.instruction == "Take shelter now."
    assert extreme.area_desc == "Area B"
    assert extreme.status == "Actual"
    assert extreme.message_type == "Alert"
    assert extreme.sent == "2026-12-22T12:10:00-05:00"
    assert extreme.effective == "2026-12-22T12:10:00-05:00"
    assert extreme.sender_name == "NWS B"
    assert extreme.source_id == "feature-only-b"
    assert extreme.source_url is None
    assert extreme.onset is None and extreme.ends is None
    assert extreme.expires == "2026-12-22T14:00:00-05:00"
    assert flood.id == "prop-id-a"
    assert flood.event == "Flood Watch"
    assert flood.severity == "Severe"
    assert flood.urgency == "Future"
    assert flood.certainty == "Possible"
    assert flood.headline == "Headline A"
    assert flood.source_id == "urn:oid:a"
    assert flood.source_url == "https://example.test/alerts/a"
    assert flood.description == long_description
    assert flood.instruction == long_instruction
    assert flood.area_desc == "Area A"
    assert flood.status == "Actual"
    assert flood.message_type == "Alert"
    assert flood.sent == "2026-12-22T12:00:00-05:00"
    assert flood.effective == "2026-12-22T12:05:00-05:00"
    assert flood.sender_name == "NWS A"
    assert flood.onset == "2026-12-23T06:00:00-05:00"
    assert flood.ends == "2026-12-24T06:00:00-05:00"
    assert flood.expires == "2026-12-23T12:00:00-05:00"
    dumped = response.model_dump()
    assert "geometry" not in json.dumps(dumped)


async def test_alert_id_and_source_id_precedence_when_both_exist(monkeypatch) -> None:
    first = alert_feature(
        properties_id="prop-id",
        feature_id="feature-id",
        **{"@id": "urn:prop"},
    )
    second = alert_feature(
        properties_id="prop-id-2",
        feature_id="feature-id-2",
        **{"@id": ""},
    )
    session = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection([first, second])),
        ]
    )
    service = make_service(monkeypatch)

    response = await service.get_weather_alerts(session, "Tallahassee")

    assert response.alerts is not None
    by_id = {alert.id: alert for alert in response.alerts}
    assert set(by_id) == {"prop-id", "prop-id-2"}
    assert by_id["prop-id"].source_id == "urn:prop"
    assert by_id["prop-id-2"].source_id == "feature-id-2"


async def test_alerts_empty_success_and_optional_metadata(monkeypatch) -> None:
    session = FakeNWSSession(
        [
            FakeNWSResponse(
                payload=points_feature(
                    cwa=123, forecast_zone=None, county="", time_zone="Not/A_Zone"
                )
            ),
            FakeNWSResponse(payload=alerts_collection([])),
        ]
    )
    service = make_service(monkeypatch, geocode_result=make_location(timezone="Europe/Paris"))

    response = await service.get_weather_alerts(session, "Tallahassee")

    assert response.status == "success"
    assert response.alerts == []
    assert response.coverage.supported is True
    assert response.coverage.office is None
    assert response.coverage.forecast_zone is None
    assert response.coverage.county is None
    assert response.timezone == "Europe/Paris"

    no_timezone_session = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature(time_zone=None)),
            FakeNWSResponse(payload=alerts_collection([])),
        ]
    )
    no_timezone_service = make_service(monkeypatch, geocode_result=make_location(timezone="auto"))
    no_timezone = await no_timezone_service.get_weather_alerts(no_timezone_session, "Tallahassee")
    assert no_timezone.status == "success"
    assert no_timezone.alerts == []
    assert no_timezone.timezone is None


async def test_alert_sorting_known_unknown_case_and_ties(monkeypatch) -> None:
    features = [
        alert_feature(properties_id="z", severity="severe", urgency="future"),
        alert_feature(properties_id="a", severity="Severe", urgency="Future"),
        alert_feature(properties_id="B", severity="Severe", urgency="future"),
        alert_feature(properties_id="moderate", severity="Moderate", urgency="Expected"),
        alert_feature(properties_id="moderate-future", severity="Moderate", urgency="Future"),
        alert_feature(properties_id="moderate-unknown", severity="Moderate", urgency="Unknown"),
        alert_feature(properties_id="unknown-sev", severity=None, urgency="Immediate"),
        alert_feature(properties_id="literal-unknown", severity="UNKNOWN", urgency="Past"),
        alert_feature(properties_id="empty-sev", severity="", urgency=None),
        alert_feature(properties_id="special", severity="Special", urgency="Past"),
        alert_feature(properties_id="dup", severity="Minor", urgency="Past", event="first"),
        alert_feature(properties_id="dup", severity="Minor", urgency="Past", event="second"),
        alert_feature(properties_id="extreme", severity="extreme", urgency="immediate"),
    ]
    session = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection(features)),
        ]
    )
    service = make_service(monkeypatch)

    response = await service.get_weather_alerts(session, "Tallahassee")

    assert response.alerts is not None
    ordered = response.alerts
    assert [alert.id for alert in ordered] == [
        "extreme",
        "a",
        "B",
        "z",
        "moderate",
        "moderate-future",
        "moderate-unknown",
        "dup",
        "dup",
        "unknown-sev",
        "literal-unknown",
        "empty-sev",
        "special",
    ]
    assert [alert.event for alert in ordered[7:9]] == ["first", "second"]


@pytest.mark.parametrize("http_status", [400, 404])
@pytest.mark.parametrize(
    ("location_timezone", "expected_timezone"),
    [("Europe/Paris", "Europe/Paris"), ("auto", None)],
)
async def test_invalid_point_problem_details_returns_unsupported(
    monkeypatch,
    http_status: int,
    location_timezone: str,
    expected_timezone: str | None,
) -> None:
    session = FakeNWSSession(
        [
            FakeNWSResponse(
                status=http_status,
                headers={"Content-Type": "Application/Problem+JSON; Charset=UTF-8"},
                payload=problem_payload(http_status),
            )
        ]
    )
    service = make_service(monkeypatch, geocode_result=make_location(timezone=location_timezone))

    response = await service.get_weather_alerts(session, "Tallahassee")

    assert response.status == "unsupported"
    assert response.alerts is None
    assert response.coverage == AlertCoverage(
        provider="NWS",
        scope=ALERT_COVERAGE_SCOPE,
        supported=False,
        office=None,
        forecast_zone=None,
        county=None,
    )
    assert response.timezone == expected_timezone
    assert response.request_id
    assert response.retrieved_at == "2026-12-22T17:00:00Z"
    assert len(session.calls) == 1


@pytest.mark.parametrize(
    ("status", "headers", "payload", "raw"),
    [
        (400, {"Content-Type": "application/json"}, problem_payload(400), None),
        (
            404,
            {"Content-Type": "application/problem+json"},
            problem_payload(404, "https://api.weather.gov/problems/Other"),
            None,
        ),
        (
            404,
            {"Content-Type": "application/problem+json"},
            problem_payload(400),
            None,
        ),
        (
            404,
            {"Content-Type": "application/problem+json"},
            problem_payload("404"),
            None,
        ),
        (
            404,
            {"Content-Type": "application/problem+json"},
            problem_payload(True),
            None,
        ),
        (404, {"Content-Type": "text/html"}, None, b"<html>gateway</html>"),
        (400, {"Content-Type": "application/problem+json"}, None, b"{bad"),
        (400, {}, problem_payload(400), None),
        (404, {"Content-Type": "application/problem+json"}, None, b"[]"),
    ],
)
async def test_invalid_point_requires_exact_problem_details(
    monkeypatch, status: int, headers: dict[str, str], payload: object, raw: bytes | None
) -> None:
    session = FakeNWSSession(
        [FakeNWSResponse(status=status, headers=headers, payload=payload, raw=raw)]
    )
    service = make_service(monkeypatch)

    response = await service.get_weather_alerts(session, "Tallahassee")

    assert response.status == "unavailable"
    assert response.alerts is None
    assert response.coverage.supported is None
    assert response.timezone == "America/New_York"
    assert response.request_id


@pytest.mark.parametrize(
    "response",
    [
        FakeNWSResponse(status=401),
        FakeNWSResponse(status=429),
        FakeNWSResponse(status=500, payload={"secret": "SECRET_POINTS_BODY"}),
        FakeNWSResponse(status=503),
        FakeNWSResponse(payload=points_feature(feature_type="NotFeature")),
        FakeNWSResponse(payload={"type": "Feature"}),
        FakeNWSResponse(payload=points_feature(properties=[])),
        FakeNWSResponse(raw=b"SECRET_BAD_JSON"),
        FakeNWSResponse(raw=b"[]"),
        ClientError("SECRET_TRANSPORT"),
        TimeoutError("SECRET_TIMEOUT"),
        FakeNWSResponse(content=FailingContent(ClientError("SECRET_BODY_READ"))),
        FakeNWSResponse(content=OversizeContent(CAP_BYTES + 1)),
    ],
)
async def test_points_failures_return_unavailable_with_unknown_support(
    monkeypatch, response: object
) -> None:
    session = FakeNWSSession([response])
    service = make_service(monkeypatch)

    result = await service.get_weather_alerts(session, "Tallahassee")

    assert result.status == "unavailable"
    assert result.alerts is None
    assert result.coverage.supported is None
    assert result.coverage.office is None
    assert result.coverage.forecast_zone is None
    assert result.coverage.county is None
    assert result.timezone == "America/New_York"
    assert result.request_id
    assert len(session.calls) == 1


@pytest.mark.parametrize(
    "second_response",
    [
        FakeNWSResponse(status=500),
        FakeNWSResponse(
            status=404,
            headers={"Content-Type": "application/problem+json"},
            payload=problem_payload(404),
        ),
        ClientError("SECRET_TRANSPORT"),
        TimeoutError("SECRET_TIMEOUT"),
        FakeNWSResponse(content=FailingContent(ClientError("SECRET_BODY_READ"))),
        FakeNWSResponse(raw=b"SECRET_BAD_JSON"),
        FakeNWSResponse(raw=b"[]"),
        FakeNWSResponse(payload={}),
        FakeNWSResponse(payload={"type": "UnexpectedResponse", "features": []}),
        FakeNWSResponse(payload={"type": "FeatureCollection"}),
        FakeNWSResponse(payload={"type": "FeatureCollection", "features": "not-a-list"}),
        FakeNWSResponse(
            payload={
                "type": "FeatureCollection",
                "features": [{"properties": {"id": "missing-feature-type"}}],
            }
        ),
        FakeNWSResponse(
            payload={
                "type": "FeatureCollection",
                "features": [
                    {"type": "UnexpectedFeature", "properties": {"id": "bad-feature-type"}}
                ],
            }
        ),
        FakeNWSResponse(payload={"type": "FeatureCollection", "features": [123]}),
        FakeNWSResponse(
            payload={
                "type": "FeatureCollection",
                "features": [{"type": "Feature", "properties": {}}],
            }
        ),
        FakeNWSResponse(
            payload={
                "type": "FeatureCollection",
                "features": [{"type": "Feature", "id": "ok", "properties": []}],
            }
        ),
        FakeNWSResponse(
            payload={
                "type": "FeatureCollection",
                "features": [{"type": "Feature", "id": 123, "properties": {}}],
            }
        ),
        FakeNWSResponse(
            payload={
                "type": "FeatureCollection",
                "features": [{"type": "Feature", "id": "ok", "properties": {"event": 5}}],
            }
        ),
        FakeNWSResponse(
            payload={
                "type": "FeatureCollection",
                "features": [
                    {"type": "Feature", "id": "ok", "properties": {"id": "x", "headline": 5}}
                ],
            }
        ),
        FakeNWSResponse(content=OversizeContent(CAP_BYTES + 1)),
    ],
)
async def test_alerts_endpoint_failures_return_unavailable_with_supported_true(
    monkeypatch, second_response: object
) -> None:
    session = FakeNWSSession([FakeNWSResponse(payload=points_feature()), second_response])
    service = make_service(monkeypatch)

    result = await service.get_weather_alerts(session, "Tallahassee")

    assert result.status == "unavailable"
    assert result.alerts is None
    assert result.coverage.supported is True
    assert result.coverage.office == "TAE"
    assert result.coverage.forecast_zone == "FLZ017"
    assert result.coverage.county == "FLC073"
    assert result.timezone == "America/New_York"
    assert result.request_id
    assert len(session.calls) == 2


async def test_alerts_ignores_geometry_and_missing_id_is_unavailable(monkeypatch) -> None:
    feature = alert_feature(properties_id=None, feature_id=None)
    session = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection([feature])),
        ]
    )
    service = make_service(monkeypatch)

    result = await service.get_weather_alerts(session, "Tallahassee")

    assert result.status == "unavailable"
    assert result.alerts is None
    assert result.coverage.supported is True


@pytest.mark.parametrize(
    ("points_time_zone", "location_time_zone", "expected"),
    [
        ("America/Chicago", "America/New_York", "America/Chicago"),
        ("Not/A_Zone", "Europe/Paris", "Europe/Paris"),
        ("A" * 300, "Europe/Paris", "Europe/Paris"),
        ("A" * 300, "auto", None),
        ("", "Asia/Tokyo", "Asia/Tokyo"),
        (123, "auto", None),
        ("America/New_York", "auto", "America/New_York"),
    ],
)
async def test_alert_timezone_precedence_and_invalid_optional_fields(
    monkeypatch, points_time_zone: object, location_time_zone: str, expected: str | None
) -> None:
    session = FakeNWSSession(
        [
            FakeNWSResponse(
                payload=points_feature(
                    cwa=["not-a-string"],
                    forecast_zone=123,
                    county=None,
                    time_zone=points_time_zone,
                )
            ),
            FakeNWSResponse(payload=alerts_collection([])),
        ]
    )
    service = make_service(monkeypatch, geocode_result=make_location(timezone=location_time_zone))

    result = await service.get_weather_alerts(session, "Tallahassee")

    assert result.status == "success"
    assert result.coverage.supported is True
    assert result.coverage.office is None
    assert result.coverage.forecast_zone is None
    assert result.coverage.county is None
    assert result.timezone == expected


async def test_nws_headers_timeouts_urls_and_response_cap(monkeypatch) -> None:
    config = make_api_config(
        nws_points_url="https://points.example/points/",
        nws_alerts_url="https://alerts.example/active",
        nws_user_agent="custom-agent/9.9 (https://example.test)",
    )
    session = success_session()
    service = make_service(monkeypatch, api_config=config)

    await service.get_weather_alerts(session, "Tallahassee")

    assert len(session.calls) == 2
    for call in session.calls:
        assert call["headers"] == {
            "User-Agent": "custom-agent/9.9 (https://example.test)",
            "Accept": "application/geo+json",
        }
        timeout = call["timeout"]
        assert isinstance(timeout, ClientTimeout)
        assert timeout.total == 10.0
        assert timeout.connect == 5.0
    assert session.calls[0]["url"] == "https://points.example/points/30.4383,-84.2807"
    assert session.calls[0]["params"] is None
    assert session.calls[1]["url"] == "https://alerts.example/active"
    assert session.calls[1]["params"] == {"point": "30.4383,-84.2807"}

    base = alerts_collection([alert_feature(properties_id="big", description="")])
    base_raw = json.dumps(base).encode()
    filler = "x" * (CAP_BYTES - len(base_raw))
    fitted = alerts_collection([alert_feature(properties_id="big", description=filler)])
    fitted_raw = json.dumps(fitted).encode()
    assert len(fitted_raw) == CAP_BYTES
    exact_cap_session = FakeNWSSession(
        [FakeNWSResponse(payload=points_feature()), FakeNWSResponse(raw=fitted_raw)]
    )
    exact_cap = await service.get_weather_alerts(exact_cap_session, "Tallahassee")
    assert exact_cap.status == "success"
    assert exact_cap.alerts is not None
    assert exact_cap.alerts[0].description == filler

    over_filler = "x" * (CAP_BYTES + 1 - len(base_raw))
    over = alerts_collection([alert_feature(properties_id="big", description=over_filler)])
    over_raw = json.dumps(over).encode()
    assert len(over_raw) == CAP_BYTES + 1
    over_session = FakeNWSSession(
        [FakeNWSResponse(payload=points_feature()), FakeNWSResponse(raw=over_raw)]
    )
    oversized = await service.get_weather_alerts(over_session, "Tallahassee")
    assert oversized.status == "unavailable"
    assert oversized.alerts is None
    assert oversized.coverage.supported is True


def test_nws_request_constants_match_contract() -> None:
    assert alerts_module.NWS_REQUEST_TOTAL_TIMEOUT == 10.0
    assert alerts_module.NWS_REQUEST_CONNECT_TIMEOUT == 5.0
    assert alerts_module.NWS_OVERALL_DEADLINE_SECONDS == 15.0
    assert alerts_module.NWS_ACCEPT == "application/geo+json"


async def test_nws_overall_deadline_returns_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(alerts_module, "NWS_OVERALL_DEADLINE_SECONDS", 0.08)
    points_slow = FakeNWSSession([FakeNWSResponse(payload=points_feature(), delay=0.2)])
    service = make_service(monkeypatch)
    points_result = await service.get_weather_alerts(points_slow, "Tallahassee")
    assert points_result.status == "unavailable"
    assert points_result.coverage.supported is None
    assert points_result.alerts is None

    alerts_slow = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection([]), delay=0.2),
        ]
    )
    alerts_result = await make_service(monkeypatch).get_weather_alerts(alerts_slow, "Tallahassee")
    assert alerts_result.status == "unavailable"
    assert alerts_result.coverage.supported is True
    assert alerts_result.coverage.office == "TAE"
    assert alerts_result.alerts is None

    monkeypatch.setattr(alerts_module, "NWS_OVERALL_DEADLINE_SECONDS", 0.35)
    cumulative = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature(), delay=0.2),
            FakeNWSResponse(payload=alerts_collection([]), delay=0.2),
        ]
    )
    cumulative_result = await make_service(monkeypatch).get_weather_alerts(
        cumulative, "Tallahassee"
    )
    assert cumulative_result.status == "unavailable"
    assert cumulative_result.coverage.supported is True
    assert cumulative_result.alerts is None


async def test_alerts_bypass_geocoding_cache_and_are_not_cached(monkeypatch) -> None:
    store = MemoryStore()
    seeded = make_location(name="Cached Tallahassee").to_dict()
    await store.put("tallahassee", seeded)
    geocode_calls: list[tuple[str, bool]] = []
    service = make_service(
        monkeypatch,
        geocode_result=make_location(name="Fresh Tallahassee"),
        geocode_calls=geocode_calls,
        store=store,
    )
    session = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection([])),
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection([])),
        ]
    )

    first = await service.get_weather_alerts(session, "Tallahassee")
    second = await service.get_weather_alerts(session, "Tallahassee")

    assert first.request_id != second.request_id
    assert len(geocode_calls) == 2
    assert len(session.calls) == 4
    assert await store.get("tallahassee") == seeded


@pytest.mark.parametrize(
    "geocode_error",
    [ToolError("Location not found"), ToolError("Geocoding service unavailable")],
)
async def test_geocoding_errors_make_no_nws_requests(monkeypatch, geocode_error: ToolError) -> None:
    session = FakeNWSSession([])
    service = make_service(monkeypatch, geocode_error=geocode_error)

    with pytest.raises(ToolError) as excinfo:
        await service.get_weather_alerts(session, "Nowhere")

    assert str(excinfo.value) == str(geocode_error)
    assert session.calls == []


async def test_invalid_location_makes_no_geocoding_or_nws_requests(monkeypatch) -> None:
    session = FakeNWSSession([])
    geocode_calls: list[tuple[str, bool]] = []
    service = make_service(monkeypatch, geocode_calls=geocode_calls)
    for location in ["", "   ", "x" * 101]:
        with pytest.raises(ToolError, match="Invalid location"):
            await service.get_weather_alerts(session, location)
    assert session.calls == []
    assert geocode_calls == []


@pytest.mark.parametrize(
    ("responses", "expected_count"),
    [
        ([FakeNWSResponse(status=500)], 1),
        (
            [
                FakeNWSResponse(
                    status=404,
                    headers={"Content-Type": "application/problem+json"},
                    payload=problem_payload(404),
                )
            ],
            1,
        ),
        (
            [FakeNWSResponse(payload=points_feature()), FakeNWSResponse(status=500)],
            2,
        ),
        (
            [
                FakeNWSResponse(payload=points_feature()),
                FakeNWSResponse(payload=alerts_collection([])),
            ],
            2,
        ),
    ],
)
async def test_upstream_request_counts(
    monkeypatch, responses: list[object], expected_count: int
) -> None:
    session = FakeNWSSession(responses)
    service = make_service(monkeypatch)
    await service.get_weather_alerts(session, "Tallahassee")
    assert len(session.calls) == expected_count


@pytest.mark.parametrize(
    "second_response",
    [
        FakeNWSResponse(status=500),
        TimeoutError("SECRET_TIMEOUT"),
        FakeNWSResponse(raw=b"{bad"),
        FakeNWSResponse(content=OversizeContent(CAP_BYTES + 1)),
    ],
)
async def test_alerts_failure_keeps_resolved_points_timezone(
    monkeypatch, second_response: object
) -> None:
    session = FakeNWSSession(
        [
            FakeNWSResponse(payload=points_feature(time_zone="America/Chicago")),
            second_response,
        ]
    )
    service = make_service(monkeypatch, geocode_result=make_location(timezone="auto"))

    result = await service.get_weather_alerts(session, "Tallahassee")

    assert result.status == "unavailable"
    assert result.coverage.supported is True
    assert result.coverage.office == "TAE"
    assert result.timezone == "America/Chicago"


async def test_malformed_geocoding_error_propagates_without_nws_calls(monkeypatch) -> None:
    session = FakeNWSSession([])
    service = make_service(
        monkeypatch, geocode_error=MalformedProviderPayloadError("SECRET_MALFORMED")
    )

    with pytest.raises(MalformedProviderPayloadError, match="SECRET_MALFORMED"):
        await service.get_weather_alerts(session, "Tallahassee")
    assert session.calls == []


async def test_alert_tool_malformed_geocoding_maps_to_internal_error(monkeypatch, caplog) -> None:
    caplog.set_level(logging.INFO, logger="mcp_weather")
    config = AppConfig(server=WeatherServerConfig(transport="stdio", auth_enabled=False))
    app_service = WeatherMCPService(config)
    app_service.initialize()
    assert app_service.alerts_service is not None

    async def fake_geocode(session: object, label: str) -> LocationData:
        raise MalformedProviderPayloadError("SECRET_GEOCODE_BAD")

    monkeypatch.setattr(
        app_service.alerts_service.geocoding_service, "geocode_location", fake_geocode
    )
    app = WeatherMCPServer(config.server, app_service).create_mcp_app()
    async with Client(app) as client:
        caplog.clear()
        result = await client.call_tool(
            "get_weather_alerts", {"location": "Tallahassee"}, raise_on_error=False
        )

    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "internal_error"
    assert "SECRET_GEOCODE_BAD" not in result.structured_content["error"]["message"]
    records = [r for r in caplog.records if r.name == "mcp_weather.features.weather_alerts.tool"]
    assert records
    assert all("SECRET_GEOCODE_BAD" not in r.getMessage() for r in records)
    assert all("SECRET_GEOCODE_BAD" not in repr(r.__dict__) for r in records)
    assert all(getattr(r, "request_id", None) for r in records)


async def test_alert_performs_one_fresh_geocoding_and_two_nws_http_requests(
    monkeypatch,
) -> None:
    geocoding = GeocodingService("https://geocoding.example/search", NullStore())
    service = WeatherAlertsService(make_api_config(), geocoding, clock=lambda: NOW)
    session = FakeNWSSession(
        [
            FakeNWSResponse(
                payload={
                    "results": [
                        {
                            "id": 4171584,
                            "name": "Tallahassee",
                            "latitude": 30.4383,
                            "longitude": -84.2807,
                            "country": "United States",
                            "country_code": "US",
                            "timezone": "America/New_York",
                        }
                    ]
                }
            ),
            FakeNWSResponse(payload=points_feature()),
            FakeNWSResponse(payload=alerts_collection([])),
        ]
    )

    result = await service.get_weather_alerts(session, "Tallahassee")

    assert result.status == "success"
    assert len(session.calls) == 3
    assert session.calls[0]["url"] == "https://geocoding.example/search"
    assert session.calls[0]["params"]["name"] == "Tallahassee"
    assert session.calls[1]["url"] == "https://points.example/points/30.4383,-84.2807"
    assert session.calls[2]["url"] == "https://alerts.example/active"


async def test_alert_logs_sanitized_and_correlated(monkeypatch, caplog) -> None:
    caplog.set_level(logging.INFO, logger="mcp_weather")
    service = make_service(monkeypatch)
    session = success_session(
        headline="SECRET_ALERT_BODY_SENTINEL",
        description="SECRET_ALERT_BODY_SENTINEL",
    )

    with request_context("outer-alert-id"):
        caplog.clear()
        response = await service.get_weather_alerts(session, "Tallahassee")

    assert response.request_id == "outer-alert-id"
    records = [r for r in caplog.records if r.name == "mcp_weather.weather_alerts_service"]
    assert records
    assert all(getattr(r, "request_id", None) == "outer-alert-id" for r in records)
    assert all("SECRET_ALERT_BODY_SENTINEL" not in r.getMessage() for r in records)
    assert all("SECRET_ALERT_BODY_SENTINEL" not in repr(r.__dict__) for r in records)

    failing = FakeNWSSession([ClientError("SECRET_ALERT_EXCEPTION_SENTINEL")])
    with request_context("outer-alert-error"):
        caplog.clear()
        failed = await service.get_weather_alerts(failing, "Tallahassee")
    assert failed.status == "unavailable"
    assert failed.request_id == "outer-alert-error"
    error_records = [r for r in caplog.records if r.name == "mcp_weather.weather_alerts_service"]
    assert error_records
    assert all(getattr(r, "request_id", None) == "outer-alert-error" for r in error_records)
    assert all("SECRET_ALERT_EXCEPTION_SENTINEL" not in r.getMessage() for r in error_records)
    assert all("SECRET_ALERT_EXCEPTION_SENTINEL" not in repr(r.__dict__) for r in error_records)


async def test_unexpected_geocoding_error_propagates(monkeypatch) -> None:
    session = FakeNWSSession([])
    service = make_service(monkeypatch, geocode_error=RuntimeError("SECRET_RUNTIME"))
    with pytest.raises(RuntimeError, match="SECRET_RUNTIME"):
        await service.get_weather_alerts(session, "Tallahassee")
    assert session.calls == []


async def test_alert_tool_end_to_end_uses_real_service(monkeypatch) -> None:
    for discovery in ("eager", "dynamic"):
        config = AppConfig(
            server=WeatherServerConfig(
                transport="stdio", auth_enabled=False, tool_discovery=discovery
            )
        )
        app_service = WeatherMCPService(config)
        app_service.initialize()
        assert app_service.alerts_service is not None
        assert app_service.geocoding_service is not None
        assert app_service.alerts_service.geocoding_service is app_service.geocoding_service

        async def fake_geocode(session: object, label: str) -> LocationData:
            return make_location()

        monkeypatch.setattr(
            app_service.alerts_service.geocoding_service, "geocode_location", fake_geocode
        )
        fake_session = success_session()
        monkeypatch.setattr(
            "mcp_weather.features.weather_alerts.tool.ClientSession",
            lambda s=fake_session: s,
        )
        app = WeatherMCPServer(config.server, app_service).create_mcp_app()
        async with Client(app) as client:
            if discovery == "eager":
                tools = {tool.name: tool for tool in await client.list_tools()}
                result = await client.call_tool(
                    "get_weather_alerts", {"location": "Tallahassee"}, raise_on_error=False
                )
            else:
                result = await client.call_tool(
                    "call_tool",
                    {"name": "get_weather_alerts", "arguments": {"location": "Tallahassee"}},
                    raise_on_error=False,
                )
            assert result.is_error is False
            assert result.structured_content is not None
            assert result.structured_content["status"] == "success"
            assert result.structured_content["provider"] == "NWS"
            assert result.structured_content["request_id"]
            assert result.structured_content["alerts"][0]["event"] == "Flood Watch"
            if discovery == "eager":
                schema = tools["get_weather_alerts"].output_schema
                assert schema is not None
                from jsonschema import validate

                validate(result.structured_content, schema)
