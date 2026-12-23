import importlib.metadata as metadata
import tomllib
from pathlib import Path

from packaging.version import Version


def test_mcp_service_kit_version() -> None:
    assert metadata.version("mcp-service-kit") == "0.4.1"


def test_fastmcp_within_kit_supported_range() -> None:
    version = Version(metadata.version("fastmcp"))
    assert Version("4.1.3") <= version < Version("4.3")


def test_pyproject_pins_kit_v0_4_1_and_keeps_redis_extra() -> None:
    pyproject = tomllib.loads(
        (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text()
    )
    deps = pyproject["project"]["dependencies"]
    redis = pyproject["project"]["optional-dependencies"]["redis"]
    assert "mcp-service-kit @ git+https://github.com/geosp/mcp-service-kit@v0.4.1" in deps
    assert "mcp-service-kit[redis] @ git+https://github.com/geosp/mcp-service-kit@v0.4.1" in redis


def test_mcp_weather_version() -> None:
    assert metadata.version("mcp-weather") == "0.5.0"


def test_tzdata_dependency_and_zoneinfo_are_available() -> None:
    pyproject = tomllib.loads(
        (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text()
    )
    assert "tzdata>=2024.1" in pyproject["project"]["dependencies"]
    assert metadata.version("tzdata")
    from zoneinfo import ZoneInfo

    assert ZoneInfo("America/New_York") is not None
    assert ZoneInfo("Asia/Kolkata") is not None
