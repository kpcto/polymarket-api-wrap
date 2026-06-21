from datetime import datetime, timezone
from decimal import Decimal

from polymarket_api_wrap.feed import (
    decimal_or_zero,
    extract_markets_from_events,
    filter_soon_ending_markets,
    parse_datetime,
)


def test_parse_datetime_normalizes_utc() -> None:
    assert parse_datetime("2026-06-21T12:00:00Z") == datetime(2026, 6, 21, 12, tzinfo=timezone.utc)


def test_decimal_or_zero_handles_bad_values() -> None:
    assert decimal_or_zero("10.5") == Decimal("10.5")
    assert decimal_or_zero("not-a-number") == Decimal("0")


def test_extract_markets_preserves_event_context() -> None:
    markets = extract_markets_from_events(
        [{"id": "event-1", "title": "Event", "slug": "event", "markets": [{"id": "market-1"}]}]
    )

    assert markets == [
        {"id": "market-1", "eventId": "event-1", "eventTitle": "Event", "eventSlug": "event"}
    ]


def test_filter_soon_ending_markets_applies_thresholds() -> None:
    now = datetime(2026, 6, 21, 12, tzinfo=timezone.utc)
    markets = [
        {"id": "soon", "endDate": "2026-06-21T18:00:00Z", "liquidity": "100", "volume": "50"},
        {"id": "illiquid", "endDate": "2026-06-21T18:00:00Z", "liquidity": "1", "volume": "50"},
        {"id": "late", "endDate": "2026-06-25T18:00:00Z", "liquidity": "100", "volume": "50"},
    ]

    result = filter_soon_ending_markets(
        markets,
        max_hours_to_close=24,
        min_liquidity=Decimal("10"),
        min_volume=Decimal("10"),
        now=now,
    )

    assert [market["id"] for market in result] == ["soon"]
