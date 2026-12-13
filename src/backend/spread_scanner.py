"""Spread scanner for the Cross-Exchange Arbitrage Terminal.

The scanner pairs the cheapest ask on one venue with the bid on another venue
for the same market, then subtracts the two taker fees and a slippage reserve.
What is left is the net spread a round trip would keep when the two legs fill
at the quoted size.

Read-only: the live path calls public ticker endpoints only, never a private
endpoint, and never needs a key or a signature. Without a network the demo
snapshot is used, which keeps the window and the tests reproducible.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Sequence
from urllib.parse import urlencode
from urllib.request import Request, urlopen

try:
    from .exchange_config import (
        SLIPPAGE_CEILING,
        SLIPPAGE_FLOOR,
        SLIPPAGE_VOLUME_FACTOR,
        ExchangeConfig,
        all_exchanges,
        get_exchange,
    )
except ImportError:
    # Running as a script: python src/backend/main.py
    from exchange_config import (
        SLIPPAGE_CEILING,
        SLIPPAGE_FLOOR,
        SLIPPAGE_VOLUME_FACTOR,
        ExchangeConfig,
        all_exchanges,
        get_exchange,
    )

try:
    import requests
except ImportError:  # optional, the urllib path covers the two fast venues
    requests = None

try:
    import ccxt
except ImportError:  # live mode needs ccxt, the demo snapshot does not
    ccxt = None

QUOTE_ASSETS = ("USDT", "USDC")
BASE_ASSETS = ("BTC", "ETH", "SOL", "XRP", "DOGE", "TON", "AVAX", "LINK")
SYMBOLS = tuple(
    base + "/" + quote for base in BASE_ASSETS for quote in QUOTE_ASSETS
)

# Demo snapshot inputs. They are not market data: they only shape a stable,
# believable book so the window has something to render without a network.
_BASE_PRICES = {
    "BTC": 96250.0,
    "ETH": 3180.0,
    "SOL": 188.4,
    "XRP": 2.18,
    "DOGE": 0.318,
    "TON": 5.24,
    "AVAX": 33.8,
    "LINK": 21.6,
}

_VENUE_SKEW_BPS = {
    "Binance": 0.0,
    "Bybit": 5.0,
    "OKX": -2.0,
    "Gate": 14.0,
    "MEXC": -11.0,
    "KuCoin": 6.0,
    "Bitget": -6.0,
    "HTX": 10.0,
    "Bitfinex": -4.0,
    "Kraken": 7.0,
    "Crypto.com": -8.0,
}

_VENUE_VOLUME = {
    "Binance": 1.0,
    "Bybit": 0.72,
    "OKX": 0.64,
    "Gate": 0.38,
    "MEXC": 0.55,
    "KuCoin": 0.41,
    "Bitget": 0.47,
    "HTX": 0.33,
    "Bitfinex": 0.18,
    "Kraken": 0.29,
    "Crypto.com": 0.24,
}

_VOLUME_BASE = {
    "BTC": 640_000_000.0,
    "ETH": 310_000_000.0,
    "SOL": 145_000_000.0,
    "XRP": 88_000_000.0,
    "DOGE": 52_000_000.0,
    "TON": 24_000_000.0,
    "AVAX": 31_000_000.0,
    "LINK": 19_000_000.0,
}

USDC_PREMIUM = 1.0002


@dataclass(frozen=True)
class Spread:
    """One route after fees and the slippage reserve."""

    symbol: str
    buy_exchange: str
    sell_exchange: str
    net_spread: float
    volume: float
    withdrawal_open: bool


@dataclass(frozen=True)
class Quote:
    """Top of book for one market on one venue."""

    symbol: str
    exchange: str
    bid: float
    ask: float
    volume_usd: float


class MarketDataError(RuntimeError):
    """Raised when the public read path cannot return a quote."""


def slippage_reserve(size_usd: float, volume_usd: float) -> float:
    """Return the fraction held back for slippage at a given order size.

    The model is a floor of five basis points plus half of the ratio between
    the order size and the 24 hour quote volume, capped at forty basis points.
    It is deliberately blunt: the goal is to stop a thin book from looking like
    free money, not to price the book exactly.
    """
    if size_usd <= 0:
        return 0.0

    if volume_usd <= 0:
        return SLIPPAGE_CEILING

    scaled = SLIPPAGE_FLOOR + SLIPPAGE_VOLUME_FACTOR * (size_usd / volume_usd)

    return min(SLIPPAGE_CEILING, scaled)


def _positive(value: float, label: str) -> float:
    """Return a positive finite float or raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(label + " must be a number")

    number = float(value)

    if not math.isfinite(number) or number <= 0:
        raise ValueError(label + " must be a positive number")

    return number


def _pair_jitter_bps(symbol: str, exchange: str) -> float:
    """Return a deterministic per pair and venue skew in whole bps.

    The jitter keeps the snapshot from lining up every venue in the same order
    on every market. It is a fixed function of the names, so two runs produce
    the same book.
    """
    seed = sum(ord(char) for char in symbol) * 31
    seed += sum(ord(char) for char in exchange) * 17

    return float((seed % 9) - 4)


class PublicMarketClient:
    """Read-only client over public ticker endpoints.

    ccxt is used when it is installed, because it already knows the symbol
    format of every venue. Binance and Bybit also work through a small plain
    HTTP path, which keeps a live check possible with the light dependency set.
    """

    def __init__(self, timeout: float = 6.0) -> None:
        self.timeout = timeout

    def fetch_quotes(
        self,
        symbols: Sequence[str],
        exchanges: Sequence[ExchangeConfig],
    ) -> list[Quote]:
        """Return the quotes that answered, or raise MarketDataError."""
        quotes: list[Quote] = []
        errors: list[str] = []

        for venue in exchanges:
            for symbol in symbols:
                try:
                    quotes.append(self.fetch_quote(venue, symbol))
                except MarketDataError as error:
                    errors.append(str(error))

        if not quotes:
            detail = "; ".join(sorted(set(errors))[:3])
            raise MarketDataError("no public quotes available: " + detail)

        return quotes

    def fetch_quote(self, venue: ExchangeConfig, symbol: str) -> Quote:
        """Return one top of book row from the public read path."""
        if ccxt is not None:
            return self._via_ccxt(venue, symbol)

        return self._via_fast_path(venue, symbol)

    def _via_ccxt(self, venue: ExchangeConfig, symbol: str) -> Quote:
        adapter = getattr(ccxt, venue.slug, None)

        if adapter is None:
            raise MarketDataError("ccxt has no adapter for " + venue.name)

        client = adapter(
            {"enableRateLimit": True, "timeout": int(self.timeout * 1000)}
        )

        try:
            ticker = client.fetch_ticker(symbol)
        except Exception as error:  # the ccxt error family is broad by design
            raise MarketDataError(
                venue.name + " ticker failed: " + str(error)
            ) from None

        bid = ticker.get("bid")
        ask = ticker.get("ask")

        if bid is None or ask is None:
            raise MarketDataError(
                venue.name + " returned no bid or ask for " + symbol
            )

        volume = ticker.get("quoteVolume") or 0.0

        return Quote(symbol, venue.name, float(bid), float(ask), float(volume))

    def _via_fast_path(self, venue: ExchangeConfig, symbol: str) -> Quote:
        pair = symbol.replace("/", "")

        if venue.slug == "binance":
            payload = self._json(
                "https://api.binance.com/api/v3/ticker/24hr?"
                + urlencode({"symbol": pair})
            )
            return Quote(
                symbol,
                venue.name,
                float(payload["bidPrice"]),
                float(payload["askPrice"]),
                float(payload["quoteVolume"]),
            )

        if venue.slug == "bybit":
            payload = self._json(
                "https://api.bybit.com/v5/market/tickers?"
                + urlencode({"category": "spot", "symbol": pair})
            )
            row = payload["result"]["list"][0]
            return Quote(
                symbol,
                venue.name,
                float(row["bid1Price"]),
                float(row["ask1Price"]),
                float(row["turnover24h"]),
            )

        raise MarketDataError(
            venue.name + " needs ccxt for a live quote; demo mode still works"
        )

    def _json(self, url: str) -> dict:
        """Read one JSON document, preferring requests when it is installed."""
        headers = {"User-Agent": "arb-terminal/2.1"}

        if requests is not None:
            try:
                response = requests.get(url, timeout=self.timeout, headers=headers)
                response.raise_for_status()
                return response.json()
            except Exception as error:
                raise MarketDataError(
                    "request failed for " + url + ": " + str(error)
                ) from None

        try:
            request = Request(url, headers=headers)

            with urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as error:
            raise MarketDataError(
                "request failed for " + url + ": " + str(error)
            ) from None


class SpreadScanner:
    """Read-only scan over a book of public quotes."""

    def __init__(
        self,
        exchanges: Sequence[ExchangeConfig] | None = None,
        client: PublicMarketClient | None = None,
    ) -> None:
        self._exchanges = (
            list(exchanges) if exchanges is not None else all_exchanges()
        )

        if len(self._exchanges) < 2:
            raise ValueError("at least two venues are needed for a spread")

        self._client = client

    @property
    def mode(self) -> str:
        """Return demo when the snapshot is used, live when the network is."""
        return "demo" if self._client is None else "live"

    def scan_spreads(self, size_usd: float) -> list[Spread]:
        """Return every route for the book, best net spread first.

        The buy leg is the venue with the cheapest ask. Each other venue is
        tried as the sell leg, so one symbol yields one route per venue minus
        one. Routes without a gross edge are dropped, because the fee line
        cannot turn a negative gross spread into a positive net one.
        """
        size = _positive(size_usd, "size_usd")
        book = self._load_book()
        rows: list[Spread] = []

        for symbol in sorted(book):
            quotes = book[symbol]

            if len(quotes) < 2:
                continue

            buy = min(quotes.values(), key=lambda quote: quote.ask)
            buy_venue = get_exchange(buy.exchange)

            for quote in quotes.values():
                if quote.exchange == buy.exchange:
                    continue

                gross = (quote.bid - buy.ask) / buy.ask

                if gross <= 0:
                    continue

                sell_venue = get_exchange(quote.exchange)
                volume = min(buy.volume_usd, quote.volume_usd)
                reserve = slippage_reserve(size, volume)
                net = (
                    gross
                    - buy_venue.taker_fee
                    - sell_venue.taker_fee
                    - reserve
                )

                rows.append(
                    Spread(
                        symbol=symbol,
                        buy_exchange=buy.exchange,
                        sell_exchange=quote.exchange,
                        net_spread=round(net, 6),
                        volume=round(volume, 2),
                        withdrawal_open=(
                            buy_venue.withdrawal_open
                            and sell_venue.withdrawal_open
                        ),
                    )
                )

        rows.sort(key=lambda row: row.net_spread, reverse=True)

        return rows

    def _load_book(self) -> dict[str, dict[str, Quote]]:
        """Return symbol to venue to quote for the active mode."""
        if self._client is None:
            return self._demo_book()

        quotes = self._client.fetch_quotes(SYMBOLS, self._exchanges)
        book: dict[str, dict[str, Quote]] = {}

        for quote in quotes:
            book.setdefault(quote.symbol, {})[quote.exchange] = quote

        return book

    def _demo_book(self) -> dict[str, dict[str, Quote]]:
        """Build the deterministic snapshot used when no client is set."""
        book: dict[str, dict[str, Quote]] = {}

        for symbol in SYMBOLS:
            base, quote_asset = symbol.split("/")
            mid = _BASE_PRICES[base]

            if quote_asset == "USDC":
                mid *= USDC_PREMIUM

            rows: dict[str, Quote] = {}

            for venue in self._exchanges:
                skew = _VENUE_SKEW_BPS.get(venue.name, 0.0)
                skew += _pair_jitter_bps(symbol, venue.name)
                price = mid * (1.0 + skew / 10000.0)
                half = price * 0.0001
                volume = _VOLUME_BASE[base] * _VENUE_VOLUME.get(venue.name, 0.4)

                rows[venue.name] = Quote(
                    symbol=symbol,
                    exchange=venue.name,
                    bid=round(price - half, 8),
                    ask=round(price + half, 8),
                    volume_usd=round(volume, 2),
                )

            book[symbol] = rows

        return book
