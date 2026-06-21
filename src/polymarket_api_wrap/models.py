"""Small typed containers for common Polymarket API responses."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class MarketPrice:
    """A token price returned by the CLOB price endpoints."""

    token_id: str
    side: str
    price: Decimal
    raw: dict[str, Any]


@dataclass(frozen=True)
class PriceHistoryPoint:
    """One historical price observation."""

    timestamp: int
    price: Decimal
    raw: dict[str, Any]


@dataclass(frozen=True)
class OrderBook:
    """Order book snapshot for a CLOB token."""

    token_id: str
    bids: list[dict[str, Any]]
    asks: list[dict[str, Any]]
    raw: dict[str, Any]
