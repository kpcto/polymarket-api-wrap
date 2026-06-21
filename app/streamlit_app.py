"""Local Streamlit dashboard for soon-ending Polymarket trade flow."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import streamlit as st

from polymarket_api_wrap import PolymarketAPIError, PolymarketClient
from polymarket_api_wrap.feed import decimal_or_zero, fetch_soon_ending_trade_feed

st.set_page_config(page_title="Polymarket Soon-Ending Trade Feed", layout="wide")


def _decimal_input(label: str, default: str) -> Decimal:
    value = st.sidebar.text_input(label, value=default)
    return decimal_or_zero(value)


def _trade_timestamp(trade: dict[str, Any]) -> str:
    return str(trade.get("timestamp") or trade.get("createdAt") or trade.get("created_at") or "—")


st.title("Polymarket: сделки в рынках, которые скоро закрываются")
st.caption(
    "Локальный read-only дашборд: берет активные события Gamma, выбирает рынки с близким "
    "endDate и подтягивает последние публичные сделки из Data API."
)

with st.sidebar:
    st.header("Фильтры")
    hours = st.slider("Закрываются в ближайшие N часов", min_value=1, max_value=168, value=24)
    markets_limit = st.slider("Сколько событий загрузить", min_value=10, max_value=500, value=100, step=10)
    trades_per_market = st.slider("Сделок на рынок", min_value=1, max_value=100, value=10)
    min_liquidity = _decimal_input("Минимальная ликвидность рынка", "0")
    min_volume = _decimal_input("Минимальный объем рынка", "0")
    min_trade_size = _decimal_input("Минимальный размер сделки/ставки", "0")
    refresh = st.button("Обновить фид", type="primary")

if refresh or "feed" not in st.session_state:
    try:
        with st.spinner("Загружаю данные Polymarket…"):
            with PolymarketClient() as client:
                st.session_state.feed = fetch_soon_ending_trade_feed(
                    client,
                    max_hours_to_close=hours,
                    min_liquidity=min_liquidity,
                    min_volume=min_volume,
                    min_trade_size=min_trade_size,
                    markets_limit=markets_limit,
                    trades_per_market=trades_per_market,
                )
    except PolymarketAPIError as error:
        st.error(f"Polymarket API вернул ошибку: {error}")
        st.stop()

feed = st.session_state.feed
st.metric("Найдено сделок", len(feed))

if not feed:
    st.info("По текущим фильтрам сделок не найдено. Попробуйте увеличить окно времени или снизить минимумы.")
    st.stop()

for item in feed:
    market = item["market"]
    trade = item["trade"]
    question = market.get("question") or market.get("title") or "Без названия"
    end_date = market.get("endDate") or "—"
    side = trade.get("side") or trade.get("outcome") or "—"
    price = trade.get("price") or "—"

    with st.container(border=True):
        cols = st.columns([4, 1, 1, 1])
        cols[0].markdown(f"**{question}**")
        cols[1].metric("Сторона", str(side))
        cols[2].metric("Цена", str(price))
        cols[3].metric("Размер", str(item["tradeSize"]))
        st.write(f"Закрытие: `{end_date}` · Сделка: `{_trade_timestamp(trade)}`")
        if market.get("slug"):
            st.link_button("Открыть на Polymarket", f"https://polymarket.com/event/{market['slug']}")
        with st.expander("Raw trade / market"):
            st.json({"trade": trade, "market": market})
