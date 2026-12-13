"""Funding rate scanner for the Cross-Exchange Arbitrage Terminal.

The scanner lists the current funding rate of a perpetual market next to the
spot market of the same pair, the next payout time and the spot to perp basis.
A positive rate means longs pay shorts, so a delta neutral position collects
when the perp trades above spot.

Read-only: the snapshot is built from the public funding table shipped in this
module. There is no account, no key and no position behind the numbers.

The demo snapshot is deterministic apart from the payout clock, which is
rounded up to the next settlement boundary of the venue.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Sequence

try:
    from .exchange_config import ExchangeConfig, all_exchanges
    from .spread_scanner import SYMBOLS
except ImportError:
    # Running as a script: python src/backend/main.py
    from exchange_config import ExchangeConfig, all_exchanges
    from spread_scanner import SYMBOLS

# Per interval bias in basis points for the demo snapshot. A positive number
# means longs pay shorts. Values are shaped after a calm week, not after a
# squeeze, so the table shows either sign without pretending to be a forecast.
_FUNDING_BIAS_BPS = {
    "Binance": 1.0,
    "Bybit": 1.4,
    "OKX": 0.8,
    "Gate": 2.6,
    "MEXC": 3.2,
    "KuCoin": 1.7,
    "Bitget": -1.5,
    "HTX": 2.1,
    "Bitfinex": -2.3,
    "Kraken": 0.6,
    "Crypto.com": 1.2,
}


@dataclass(frozen=True)
class FundingRate:
    """One perp market with its funding and basis snapshot."""

    symbol: str
    exchange: str
    rate: float
    next_payout: str
    spot_perp_basis: float


def _symbol_factor(symbol: str) -> float:
    """Return a stable factor in the range minus one to one for a pair."""
    return ((sum(ord(char) for char in symbol) % 17) - 8) / 8.0


def _next_payout(now: datetime, interval_hours: int) -> str:
    """Return the next settlement time for an interval, in ISO 8601 UTC."""
    step = timedelta(hours=interval_hours)
    midnight = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    elapsed = now - midnight
    slots = int(elapsed.total_seconds() // step.total_seconds()) + 1
    moment = midnight + step * slots

    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


class FundingScanner:
    """Read-only view over the public funding snapshot."""

    def __init__(
        self,
        exchanges: Sequence[ExchangeConfig] | None = None,
    ) -> None:
        self._exchanges = (
            list(exchanges) if exchanges is not None else all_exchanges()
        )

        if not self._exchanges:
            raise ValueError("at least one venue is needed for funding")

    @property
    def mode(self) -> str:
        """Funding comes from the bundled snapshot, so the mode is demo."""
        return "demo"

    def scan_funding(
        self,
        symbols: Sequence[str] | None = None,
    ) -> list[FundingRate]:
        """Return every venue and pair, largest absolute rate first."""
        now = datetime.now(timezone.utc)
        wanted = list(symbols) if symbols is not None else list(SYMBOLS)
        rows: list[FundingRate] = []

        for symbol in wanted:
            factor = _symbol_factor(symbol)

            for venue in self._exchanges:
                bias = _FUNDING_BIAS_BPS.get(venue.name, 1.0)
                rate = round(bias / 10000.0 * (1.0 + 0.35 * factor), 8)

                rows.append(
                    FundingRate(
                        symbol=symbol,
                        exchange=venue.name,
                        rate=rate,
                        next_payout=_next_payout(
                            now, venue.funding_interval_hours
                        ),
                        spot_perp_basis=round(rate * 2.4, 8),
                    )
                )

        rows.sort(key=lambda row: abs(row.rate), reverse=True)

        return rows

    def pairs(self) -> list[str]:
        """Return the pairs covered by the snapshot."""
        return list(SYMBOLS)

    def venue_count(self) -> int:
        """Return how many venues the snapshot covers."""
        return len(self._exchanges)
