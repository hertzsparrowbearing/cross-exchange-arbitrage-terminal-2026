"""Local API and command line entry point for the arbitrage terminal.

The terminal is read-only. It compares public quotes, subtracts the taker fees
of the two venues and a slippage reserve, and lists the funding rates of the
perp markets. It never signs a request, never stores a key and never places an
order.

Run the API against the demo snapshot:
    python src/backend/main.py

Run the API against public tickers:
    python src/backend/main.py --live

Print a data summary:
    python src/backend/main.py --summary
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

try:
    from .exchange_config import (
        SLIPPAGE_CEILING,
        SLIPPAGE_FLOOR,
        closed_venues,
        fee_table,
        venue_rows,
    )
    from .funding_scanner import FundingScanner
    from .spread_scanner import (
        BASE_ASSETS,
        QUOTE_ASSETS,
        SYMBOLS,
        MarketDataError,
        PublicMarketClient,
        SpreadScanner,
    )
except ImportError:
    # Running as a script: python src/backend/main.py
    from exchange_config import (
        SLIPPAGE_CEILING,
        SLIPPAGE_FLOOR,
        closed_venues,
        fee_table,
        venue_rows,
    )
    from funding_scanner import FundingScanner
    from spread_scanner import (
        BASE_ASSETS,
        QUOTE_ASSETS,
        SYMBOLS,
        MarketDataError,
        PublicMarketClient,
        SpreadScanner,
    )

HOST = "127.0.0.1"
DEFAULT_PORT = 8843
DEFAULT_SIZE_USD = 10_000.0
VERSION = "2.1.0"

CORS_HEADERS = (
    ("Access-Control-Allow-Origin", "*"),
    ("Access-Control-Allow-Methods", "GET, OPTIONS"),
    ("Access-Control-Allow-Headers", "Content-Type"),
)


class TerminalHandler(BaseHTTPRequestHandler):
    """Small JSON API for the React window."""

    server_version = "ArbTerminal/2.1"

    def do_OPTIONS(self) -> None:
        self._send_empty(204)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query, keep_blank_values=True)

        if path == "/api/health":
            self._send_json(self._health())
            return

        if path == "/api/meta":
            self._send_json(self._meta())
            return

        if path == "/api/exchanges":
            self._send_json(venue_rows())
            return

        if path == "/api/spreads":
            self._handle_spreads(query)
            return

        if path == "/api/funding":
            self._handle_funding(query)
            return

        self._send_json({"error": "not found"}, 404)

    def _health(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "version": VERSION,
            "mode": self.server.mode,
        }

    def _meta(self) -> dict[str, Any]:
        return {
            "version": VERSION,
            "mode": self.server.mode,
            "exchanges": len(venue_rows()),
            "symbols": len(SYMBOLS),
            "funding_rows": len(SYMBOLS) * len(venue_rows()),
            "default_size_usd": DEFAULT_SIZE_USD,
            "base_assets": list(BASE_ASSETS),
            "quote_assets": list(QUOTE_ASSETS),
            "closed_venues": closed_venues(),
            "taker_fees": fee_table(),
            "slippage_floor": SLIPPAGE_FLOOR,
            "slippage_ceiling": SLIPPAGE_CEILING,
        }

    def _handle_spreads(self, query: dict[str, list[str]]) -> None:
        try:
            size = self._float(query, "size", DEFAULT_SIZE_USD)
            limit = self._int(query, "limit", 40, 1, 500)
            min_net = self._float(query, "min_net", -1.0)
            open_only = self._bool(query, "open_only", False)
        except ValueError as error:
            self._send_json({"error": str(error)}, 400)
            return

        if size <= 0:
            self._send_json({"error": "size must be greater than zero"}, 400)
            return

        if size > 100_000_000:
            self._send_json({"error": "size is above the supported range"}, 400)
            return

        symbol = self._text(query, "symbol", "")

        try:
            rows = self.server.scanner.scan_spreads(size)
        except MarketDataError as error:
            self._send_json({"error": str(error), "mode": self.server.mode}, 503)
            return

        if symbol != "":
            rows = [row for row in rows if row.symbol.lower() == symbol.lower()]

        if open_only:
            rows = [row for row in rows if row.withdrawal_open]

        rows = [row for row in rows if row.net_spread >= min_net]

        self._send_json(
            {
                "mode": self.server.mode,
                "size_usd": size,
                "count": len(rows),
                "rows": [asdict(row) for row in rows[:limit]],
                "slippage_floor": SLIPPAGE_FLOOR,
            }
        )

    def _handle_funding(self, query: dict[str, list[str]]) -> None:
        try:
            limit = self._int(query, "limit", 40, 1, 500)
        except ValueError as error:
            self._send_json({"error": str(error)}, 400)
            return

        venue = self._text(query, "exchange", "")
        rows = self.server.funding.scan_funding()

        if venue != "":
            rows = [row for row in rows if row.exchange.lower() == venue.lower()]

        self._send_json(
            {
                "mode": self.server.funding.mode,
                "count": len(rows),
                "rows": [asdict(row) for row in rows[:limit]],
            }
        )

    def _float(self, query: dict[str, list[str]], key: str, fallback: float) -> float:
        values = query.get(key)

        if not values or values[0].strip() == "":
            return fallback

        raw = values[0].strip()

        try:
            value = float(raw)
        except ValueError:
            raise ValueError(key + " must be a number: " + raw) from None

        if not math.isfinite(value):
            raise ValueError(key + " must be a finite number")

        return value

    def _int(
        self,
        query: dict[str, list[str]],
        key: str,
        fallback: int,
        low: int,
        high: int,
    ) -> int:
        value = self._float(query, key, float(fallback))

        if value != int(value):
            raise ValueError(key + " must be a whole number")

        number = int(value)

        if number < low or number > high:
            raise ValueError(
                key + " must be between " + str(low) + " and " + str(high)
            )

        return number

    def _bool(
        self,
        query: dict[str, list[str]],
        key: str,
        fallback: bool,
    ) -> bool:
        values = query.get(key)

        if not values or values[0].strip() == "":
            return fallback

        raw = values[0].strip().lower()

        if raw in ("1", "true", "yes", "on"):
            return True

        if raw in ("0", "false", "no", "off"):
            return False

        raise ValueError(key + " must be true or false")

    @staticmethod
    def _text(query: dict[str, list[str]], key: str, fallback: str) -> str:
        values = query.get(key)

        if not values:
            return fallback

        return values[0].strip()

    def log_message(self, format: str, *args: Any) -> None:
        print("[api] " + (format % args))

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_empty(self, status: int) -> None:
        self.send_response(status)
        self._send_cors()
        self.end_headers()

    def _send_cors(self) -> None:
        for name, value in CORS_HEADERS:
            self.send_header(name, value)


def run_server(port: int, live: bool) -> None:
    """Start the local API on the loopback interface."""
    client = PublicMarketClient() if live else None
    server = ThreadingHTTPServer((HOST, port), TerminalHandler)
    server.scanner = SpreadScanner(client=client)
    server.funding = FundingScanner()
    server.mode = "live" if live else "demo"

    print(
        "Arbitrage terminal API listening on http://"
        + HOST
        + ":"
        + str(port)
        + " ("
        + server.mode
        + " mode)"
    )

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping the arbitrage terminal API.")
    finally:
        server.server_close()


def run_summary() -> None:
    """Print a short data summary for a terminal check."""
    scanner = SpreadScanner()
    funding = FundingScanner()
    size = DEFAULT_SIZE_USD
    spreads = scanner.scan_spreads(size)
    rates = funding.scan_funding()
    best = spreads[0] if spreads else None
    best_rate = rates[0] if rates else None

    print("Cross-Exchange Arbitrage Terminal")
    print("  Version        : " + VERSION)
    print("  Venues         : " + str(len(venue_rows())))
    print("  Closed venues  : " + ", ".join(closed_venues()))
    print("  Pairs          : " + str(len(SYMBOLS)))
    print("  Default size   : " + str(int(size)))
    print(
        "  Slippage model : "
        + str(round(SLIPPAGE_FLOOR * 10000, 1))
        + " bps plus half of size over volume, cap "
        + str(round(SLIPPAGE_CEILING * 10000, 1))
        + " bps"
    )
    print("  Spread routes  : " + str(len(spreads)))
    print(
        "  Positive routes: "
        + str(len([row for row in spreads if row.net_spread > 0]))
    )

    if best is not None:
        print(
            "  Best net       : "
            + best.symbol
            + " buy "
            + best.buy_exchange
            + " sell "
            + best.sell_exchange
            + " "
            + str(round(best.net_spread * 100, 3))
            + "%"
        )

    print("  Funding rows   : " + str(len(rates)))

    if best_rate is not None:
        print(
            "  Top funding    : "
            + best_rate.exchange
            + " "
            + best_rate.symbol
            + " "
            + str(round(best_rate.rate * 100, 4))
            + "% per interval"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="arb-terminal",
        description="Local API and CLI for the arbitrage terminal.",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="print the data summary and exit",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="read public tickers instead of the demo snapshot",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help="port for the local API (default: 8843)",
    )

    args = parser.parse_args()

    if args.summary:
        run_summary()
        return

    run_server(args.port, args.live)


if __name__ == "__main__":
    main()
