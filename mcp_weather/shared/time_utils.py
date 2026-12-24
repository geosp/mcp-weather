"""Timezone, epoch, and timestamp formatting helpers."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def utc_now() -> datetime:
    """Return the current aware UTC datetime."""
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Normalize a datetime to aware UTC (naive values are treated as UTC)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def parse_zoneinfo(name: object) -> ZoneInfo | None:
    """Return ZoneInfo for a valid IANA name, otherwise None."""
    if not isinstance(name, str) or not name or name == "auto":
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return None


def normalize_timezone_name(value: object) -> str:
    """Return a valid IANA name or 'auto' for cached location timezones."""
    if not isinstance(value, str):
        return "auto"
    if value == "auto":
        return "auto"
    return value if parse_zoneinfo(value) is not None else "auto"


def format_utc(value: datetime) -> str:
    """Format an aware datetime as RFC 3339 UTC with Z suffix."""
    return ensure_utc(value).isoformat().replace("+00:00", "Z")


def format_epoch_local(epoch: float, tz: ZoneInfo) -> str:
    """Format a Unix epoch as an offset-aware local ISO timestamp."""
    return datetime.fromtimestamp(epoch, UTC).astimezone(tz).isoformat()


def epoch_to_utc(epoch: object, field: str) -> datetime:
    """Parse a numeric Unix epoch into an aware UTC datetime."""
    if isinstance(epoch, bool) or not isinstance(epoch, (int, float)):
        raise ValueError(f"invalid {field} epoch")
    number = float(epoch)
    if not math.isfinite(number):
        raise ValueError(f"invalid {field} epoch")
    try:
        return datetime.fromtimestamp(number, UTC)
    except (OverflowError, OSError, ValueError):
        raise ValueError(f"invalid {field} epoch") from None


def format_fixed_offset_date(value: datetime, utc_offset_seconds: float) -> str:
    """Return the provider-intended local calendar date for a fixed-offset instant."""
    return (ensure_utc(value) + timedelta(seconds=utc_offset_seconds)).date().isoformat()


def next_local_hour_boundary(now_utc: datetime, tz: ZoneInfo) -> datetime:
    """Return the smallest absolute local-hour boundary at or after now_utc."""
    now = ensure_utc(now_utc)
    local = now.astimezone(tz)
    offset = local.utcoffset() or timedelta(0)
    floor_local = math.floor((now.timestamp() + offset.total_seconds()) / 3600) * 3600
    candidate = datetime.fromtimestamp(floor_local - offset.total_seconds(), UTC)
    if candidate < now:
        candidate += timedelta(hours=1)
    while True:
        local_candidate = candidate.astimezone(tz)
        if (
            local_candidate.minute == 0
            and local_candidate.second == 0
            and local_candidate.microsecond == 0
        ):
            return candidate
        candidate += timedelta(minutes=1)


def current_age_seconds(retrieved_at: datetime, current_time: datetime | None) -> int | None:
    """Return nonnegative whole seconds since the model current timestamp, or None."""
    if current_time is None:
        return None
    retrieved = ensure_utc(retrieved_at)
    current = ensure_utc(current_time)
    if current > retrieved:
        return None
    return int((retrieved - current).total_seconds())
