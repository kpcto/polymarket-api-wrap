"""Clients for Polymarket's public Gamma, Data, and CLOB read APIs.

Polymarket exposes public endpoints for market discovery, analytics, order books,
and prices. This wrapper intentionally covers only those no-auth endpoints; trading
operations require CLOB authentication and are out of scope.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Mapping

import httpx

from .errors import PolymarketAPIError
from .models import MarketPrice, OrderBook, PriceHistoryPoint

GAMMA_BASE_URL = "https://gamma-api.polymarket.com"
CLOB_BASE_URL = "https://clob.polymarket.com"
DATA_BASE_URL = "https://data-api.polymarket.com"
DEFAULT_TIMEOUT = 20.0

Params = Mapping[str, Any] | None


class _ResponseMixin:
    @staticmethod
    def _parse_response(response: httpx.Response) -> Any:
        if response.is_success:
            if not response.content:
                return None
            return response.json()

        try:
            payload = response.json()
        except ValueError:
            payload = response.text
        message = payload.get("error") if isinstance(payload, dict) else str(payload)
        raise PolymarketAPIError(response.status_code, message or response.reason_phrase, payload)

    @staticmethod
    def _clean_params(params: Params) -> dict[str, Any]:
        return {key: value for key, value in (params or {}).items() if value is not None}


class PolymarketClient(_ResponseMixin):
    """Synchronous client for Polymarket public APIs.

    The client can be used as a context manager to close the underlying HTTP
    connection pool automatically.
    """

    def __init__(
        self,
        *,
        gamma_base_url: str = GAMMA_BASE_URL,
        clob_base_url: str = CLOB_BASE_URL,
        data_base_url: str = DATA_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        client: httpx.Client | None = None,
    ) -> None:
        self.gamma_base_url = gamma_base_url.rstrip("/")
        self.clob_base_url = clob_base_url.rstrip("/")
        self.data_base_url = data_base_url.rstrip("/")
        self._client = client or httpx.Client(timeout=timeout)
        self._owns_client = client is None

    def __enter__(self) -> "PolymarketClient":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def get_markets(self, **params: Any) -> list[dict[str, Any]]:
        """List markets from the public Gamma API."""

        return self._get(self.gamma_base_url, "/markets", params=params)

    def get_market(self, market_id: str | int) -> dict[str, Any]:
        """Get one market by Gamma market ID."""

        return self._get(self.gamma_base_url, f"/markets/{market_id}")

    def get_events(self, **params: Any) -> list[dict[str, Any]]:
        """List events from the public Gamma API."""

        return self._get(self.gamma_base_url, "/events", params=params)

    def search(self, query: str, **params: Any) -> Any:
        """Search public Polymarket events, markets, and profiles."""

        return self._get(self.gamma_base_url, "/public-search", params={"q": query, **params})

    def get_price(self, token_id: str, side: str = "BUY") -> MarketPrice:
        """Get a CLOB token price for a side (usually BUY or SELL)."""

        payload = self._get(self.clob_base_url, "/price", params={"token_id": token_id, "side": side})
        price = payload.get("price") if isinstance(payload, dict) else payload
        return MarketPrice(token_id=token_id, side=side, price=Decimal(str(price)), raw=payload)

    def get_order_book(self, token_id: str) -> OrderBook:
        """Get the public order book for a CLOB token ID."""

        payload = self._get(self.clob_base_url, "/book", params={"token_id": token_id})
        return OrderBook(
            token_id=str(payload.get("asset_id", token_id)),
            bids=list(payload.get("bids", [])),
            asks=list(payload.get("asks", [])),
            raw=payload,
        )

    def get_price_history(self, token_id: str, **params: Any) -> list[PriceHistoryPoint]:
        """Get historical CLOB token prices."""

        payload = self._get(self.clob_base_url, "/prices-history", params={"market": token_id, **params})
        return [
            PriceHistoryPoint(timestamp=int(point["t"]), price=Decimal(str(point["p"])), raw=point)
            for point in payload.get("history", [])
        ]

    def get_positions(self, user: str, **params: Any) -> Any:
        """Get public position data for a wallet address."""

        return self._get(self.data_base_url, "/positions", params={"user": user, **params})

    def get_trades(self, **params: Any) -> list[dict[str, Any]]:
        """Get public trade data, optionally filtered by user or market condition ID."""

        return self._get(self.data_base_url, "/trades", params=params)

    def _get(self, base_url: str, path: str, params: Params = None) -> Any:
        response = self._client.get(f"{base_url}{path}", params=self._clean_params(params))
        return self._parse_response(response)


class AsyncPolymarketClient(_ResponseMixin):
    """Asynchronous client for Polymarket public APIs."""

    def __init__(
        self,
        *,
        gamma_base_url: str = GAMMA_BASE_URL,
        clob_base_url: str = CLOB_BASE_URL,
        data_base_url: str = DATA_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.gamma_base_url = gamma_base_url.rstrip("/")
        self.clob_base_url = clob_base_url.rstrip("/")
        self.data_base_url = data_base_url.rstrip("/")
        self._client = client or httpx.AsyncClient(timeout=timeout)
        self._owns_client = client is None

    async def __aenter__(self) -> "AsyncPolymarketClient":
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def get_markets(self, **params: Any) -> list[dict[str, Any]]:
        return await self._get(self.gamma_base_url, "/markets", params=params)

    async def get_trades(self, **params: Any) -> list[dict[str, Any]]:
        """Get public trade data, optionally filtered by user or market condition ID."""

        return await self._get(self.data_base_url, "/trades", params=params)

    async def get_price(self, token_id: str, side: str = "BUY") -> MarketPrice:
        payload = await self._get(
            self.clob_base_url, "/price", params={"token_id": token_id, "side": side}
        )
        price = payload.get("price") if isinstance(payload, dict) else payload
        return MarketPrice(token_id=token_id, side=side, price=Decimal(str(price)), raw=payload)

    async def _get(self, base_url: str, path: str, params: Params = None) -> Any:
        response = await self._client.get(f"{base_url}{path}", params=self._clean_params(params))
        return self._parse_response(response)
