"""Venue registry for the Cross-Exchange Arbitrage Terminal.

The table below is a hand-maintained snapshot of public venue facts: the taker
fee used by the net spread math, the funding interval and the current state of
a withdrawal. The scanner never signs a request, so every row here is
something a visitor can read on a venue fee page without an account.

A venue is marked closed while its withdrawal page shows a maintenance notice.
A spread that cannot be settled is not a spread, so the UI flags those rows
instead of hiding them.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

DEFAULT_TAKER_FEE = 0.001
DEFAULT_FUNDING_HOURS = 8

# Slippage reserve model, shared with the scanner and quoted in the UI.
SLIPPAGE_FLOOR = 0.0005
SLIPPAGE_CEILING = 0.004
SLIPPAGE_VOLUME_FACTOR = 0.5


@dataclass(frozen=True)
class ExchangeConfig:
    """Public facts about one venue."""

    name: str
    slug: str
    taker_fee: float
    maker_fee: float
    funding_interval_hours: int
    withdrawal_open: bool
    withdrawal_note: str


EXCHANGES = (
    ExchangeConfig(
        name="Binance",
        slug="binance",
        taker_fee=0.001,
        maker_fee=0.001,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="USDT and USDC withdrawals open on the default networks.",
    ),
    ExchangeConfig(
        name="Bybit",
        slug="bybit",
        taker_fee=0.001,
        maker_fee=0.001,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="Spot withdrawals open; the chain list depends on the asset.",
    ),
    ExchangeConfig(
        name="OKX",
        slug="okx",
        taker_fee=0.001,
        maker_fee=0.0008,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="Withdrawals open on every supported chain.",
    ),
    ExchangeConfig(
        name="Gate",
        slug="gate",
        taker_fee=0.001,
        maker_fee=0.001,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="Withdrawals open; the ERC20 route is the cheapest.",
    ),
    ExchangeConfig(
        name="MEXC",
        slug="mexc",
        taker_fee=0.0005,
        maker_fee=0.0002,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="Promo taker fee; withdrawals open on the main networks.",
    ),
    ExchangeConfig(
        name="KuCoin",
        slug="kucoin",
        taker_fee=0.001,
        maker_fee=0.001,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="Withdrawals open; USDC routes depend on the chain.",
    ),
    ExchangeConfig(
        name="Bitget",
        slug="bitget",
        taker_fee=0.001,
        maker_fee=0.001,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="Withdrawals open on the listed networks.",
    ),
    ExchangeConfig(
        name="HTX",
        slug="htx",
        taker_fee=0.001,
        maker_fee=0.001,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="Withdrawals open after the morning settlement window.",
    ),
    ExchangeConfig(
        name="Bitfinex",
        slug="bitfinex",
        taker_fee=0.002,
        maker_fee=0.001,
        funding_interval_hours=8,
        withdrawal_open=False,
        withdrawal_note="USDC withdrawal paused while the bridge is repaired.",
    ),
    ExchangeConfig(
        name="Kraken",
        slug="kraken",
        taker_fee=0.0026,
        maker_fee=0.0016,
        funding_interval_hours=8,
        withdrawal_open=False,
        withdrawal_note="USDT withdrawal paused during a ledger migration.",
    ),
    ExchangeConfig(
        name="Crypto.com",
        slug="cryptocom",
        taker_fee=0.00075,
        maker_fee=0.00075,
        funding_interval_hours=8,
        withdrawal_open=True,
        withdrawal_note="Withdrawals open on the supported networks.",
    ),
)


def all_exchanges() -> list[ExchangeConfig]:
    """Return every venue in reading order."""
    return list(EXCHANGES)


def exchange_names() -> list[str]:
    """Return the venue names in reading order."""
    return [venue.name for venue in EXCHANGES]


def get_exchange(name: str) -> ExchangeConfig:
    """Return one venue by name or by slug, ignoring case."""
    key = name.strip().lower()

    for venue in EXCHANGES:
        if venue.name.lower() == key or venue.slug.lower() == key:
            return venue

    raise KeyError("unknown exchange: " + name.strip())


def taker_fee(name: str) -> float:
    """Return the taker fee for one venue."""
    return get_exchange(name).taker_fee


def closed_venues() -> list[str]:
    """Return the venues with a closed withdrawal right now."""
    return [venue.name for venue in EXCHANGES if not venue.withdrawal_open]


def fee_table() -> dict[str, float]:
    """Return a name to taker fee map for the UI header."""
    return {venue.name: venue.taker_fee for venue in EXCHANGES}


def venue_rows() -> list[dict]:
    """Return the venue table as plain dictionaries."""
    return [asdict(venue) for venue in EXCHANGES]
