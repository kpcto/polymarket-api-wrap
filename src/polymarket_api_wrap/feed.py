"""Helpers for finding soon-ending Polymarket markets and their recent trades."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable

from .client import PolymarketClient


def parse_datetime(value: str | None) -> datetime | None:
    """Parse Polymarket ISO datetimes into timezone-aware UTC datetimes."""

    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def decimal_or_zero(value: Any) -> Decimal:
    """Convert API string/number values to Decimal, defaulting invalid values to zero."""

    try:
        return Decimal(str(value or "0"))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def extract_markets_from_events(events: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flatten Gamma events into market dictionaries while preserving event context."""

    markets: list[dict[str, Any]] = []
    for event in events:
        event_markets = event.get("markets") or []
        for market in event_markets:
            enriched = dict(market)
            enriched.setdefault("eventId", event.get("id"))
            enriched.setdefault("eventTitle", event.get("title") or event.get("slug"))
            enriched.setdefault("eventSlug", event.get("slug"))
            markets.append(enriched)
    return markets


def filter_soon_ending_markets(
    markets: Iterable[dict[str, Any]],
    *,
    max_hours_to_close: int,
    min_liquidity: Decimal = Decimal("0"),
    min_volume: Decimal = Decimal("0"),
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Filter active markets by close window and minimum liquidity/volume thresholds."""

    current_time = now or datetime.now(timezone.utc)
    latest_end = current_time + timedelta(hours=max_hours_to_close)
    filtered: list[dict[str, Any]] = []

    for market in markets:
        end_date = parse_datetime(market.get("endDate") or market.get("end_date"))
        if end_date is None or not current_time <= end_date <= latest_end:
            continue
        if decimal_or_zero(market.get("liquidity")) < min_liquidity:
            continue
        if decimal_or_zero(market.get("volume")) < min_volume:
            continue
        enriched = dict(market)
        enriched["_endDateParsed"] = end_date
        filtered.append(enriched)

    return sorted(filtered, key=lambda item: item["_endDateParsed"])


def fetch_soon_ending_trade_feed(
    client: PolymarketClient,
    *,
    max_hours_to_close: int = 24,
    min_liquidity: Decimal = Decimal("0"),
    min_volume: Decimal = Decimal("0"),
    min_trade_size: Decimal = Decimal("0"),
    markets_limit: int = 50,
    trades_per_market: int = 10,
) -> list[dict[str, Any]]:
    """Fetch active events, find soon-ending markets, and attach recent qualifying trades."""

    events = client.get_events(active=True, closed=False, limit=markets_limit)
    markets = filter_soon_ending_markets(
        extract_markets_from_events(events),
        max_hours_to_close=max_hours_to_close,
        min_liquidity=min_liquidity,
        min_volume=min_volume,
    )

    feed: list[dict[str, Any]] = []
    for market in markets:
        condition_id = market.get("conditionId") or market.get("condition_id")
        if not condition_id:
            continue
        trades = client.get_trades(market=condition_id, limit=trades_per_market)
        for trade in trades:
            size = decimal_or_zero(trade.get("size") or trade.get("amount") or trade.get("matched_amount"))
            if size < min_trade_size:
                continue
            feed.append({"market": market, "trade": trade, "tradeSize": size})

    return feed
