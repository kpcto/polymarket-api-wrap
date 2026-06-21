# polymarket-api-wrap

Небольшая Python-обертка над публичными API Polymarket.

Да, у Polymarket есть бесплатные публичные API без ключа для чтения данных:

- **Gamma API** (`https://gamma-api.polymarket.com`) — рынки, события, поиск и метаданные.
- **CLOB read API** (`https://clob.polymarket.com`) — цены, стаканы, спреды и история цен.
- **Data API** (`https://data-api.polymarket.com`) — позиции, сделки и аналитика по публичным адресам.

Торговые операции CLOB (создание и отмена ордеров) требуют аутентификации и в эту обертку пока не входят.

## Установка

```bash
pip install polymarket-api-wrap
```

Для разработки из репозитория:

```bash
pip install -e '.[dev]'
```

## Быстрый старт

```python
from polymarket_api_wrap import PolymarketClient

with PolymarketClient() as client:
    markets = client.get_markets(active=True, closed=False, limit=3)
    print(markets[0]["question"])

    token_id = markets[0]["clobTokenIds"][0]
    price = client.get_price(token_id, side="BUY")
    print(price.price)
```

## Async

```python
import asyncio
from polymarket_api_wrap import AsyncPolymarketClient

async def main():
    async with AsyncPolymarketClient() as client:
        markets = await client.get_markets(active=True, closed=False, limit=3)
        print(markets[0]["question"])

asyncio.run(main())
```

## Что уже поддержано

- `get_markets(**params)` — список рынков.
- `get_market(market_id)` — один рынок.
- `get_events(**params)` — список событий.
- `search(query, **params)` — публичный поиск.
- `get_price(token_id, side="BUY")` — цена токена.
- `get_order_book(token_id)` — стакан заявок.
- `get_price_history(token_id, **params)` — история цен.
- `get_positions(user, **params)` — публичные позиции кошелька.

## Примечание о лимитах

Polymarket применяет rate limits через Cloudflare. Если запросов слишком много, ответы могут задерживаться или ограничиваться.

## Локальный Streamlit-фид

В репозитории есть легкое локальное приложение для поиска сделок в рынках, которые скоро закрываются и проходят заданные минимумы по ликвидности, объему и размеру сделки.

```bash
pip install -e '.[app]'
streamlit run app/streamlit_app.py
```

В сайдбаре можно настроить:

- окно закрытия рынка в часах;
- сколько активных событий загрузить;
- сколько последних сделок подтягивать на рынок;
- минимальную ликвидность рынка;
- минимальный объем рынка;
- минимальный размер сделки/ставки.
