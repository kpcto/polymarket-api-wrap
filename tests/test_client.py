from decimal import Decimal

import httpx
import pytest

from polymarket_api_wrap import AsyncPolymarketClient, PolymarketAPIError, PolymarketClient


def test_get_markets_passes_query_params() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://gamma.test/markets?active=true&limit=1"
        return httpx.Response(200, json=[{"id": "1", "question": "Will it work?"}])

    client = PolymarketClient(
        gamma_base_url="https://gamma.test",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    assert client.get_markets(active="true", closed=None, limit=1)[0]["id"] == "1"


def test_get_price_returns_typed_decimal() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://clob.test/price?token_id=abc&side=BUY"
        return httpx.Response(200, json={"price": "0.42"})

    client = PolymarketClient(
        clob_base_url="https://clob.test",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    price = client.get_price("abc")

    assert price.token_id == "abc"
    assert price.price == Decimal("0.42")


def test_api_error_contains_status_and_payload() -> None:
    client = PolymarketClient(
        gamma_base_url="https://gamma.test",
        client=httpx.Client(
            transport=httpx.MockTransport(lambda _request: httpx.Response(429, json={"error": "slow down"}))
        ),
    )

    with pytest.raises(PolymarketAPIError) as error:
        client.get_markets()

    assert error.value.status_code == 429
    assert error.value.payload == {"error": "slow down"}


@pytest.mark.asyncio
async def test_async_get_price() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://clob.test/price?token_id=abc&side=SELL"
        return httpx.Response(200, json={"price": "0.58"})

    client = AsyncPolymarketClient(
        clob_base_url="https://clob.test",
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )

    price = await client.get_price("abc", side="SELL")
    await client.aclose()

    assert price.price == Decimal("0.58")


def test_get_trades_uses_data_api() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://data.test/trades?market=cond&limit=2"
        return httpx.Response(200, json=[{"id": "trade-1", "size": "5"}])

    client = PolymarketClient(
        data_base_url="https://data.test",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    assert client.get_trades(market="cond", limit=2)[0]["id"] == "trade-1"
