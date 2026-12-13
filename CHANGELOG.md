# Changelog

All notable changes to the Cross-Exchange Arbitrage Terminal are listed here.
The format follows keep-a-changelog conventions, and version numbers follow
semantic versioning.

## v2.1.0 - 2026-12-13

Initial public release.

### Added

- Spread scanner with `scan_spreads(size_usd)` returning `Spread { symbol,
  buy_exchange, sell_exchange, net_spread, volume, withdrawal_open }`. The buy
  leg is the cheapest ask on the pair; every other venue is tried as the sell
  leg. Rows are sorted by net spread.
- Net spread math with taker fees from the venue registry (0.1% standard,
  MEXC 0.05%) and a slippage reserve of five basis points plus half of the
  order size over the 24 hour quote volume, capped at forty basis points.
- Funding scanner with `scan_funding()` returning `FundingRate { symbol,
  exchange, rate, next_payout, spot_perp_basis }`, sorted by absolute rate.
- Venue registry with 11 venues: Binance, Bybit, OKX, Gate, MEXC, KuCoin,
  Bitget, HTX, Bitfinex, Kraken and Crypto.com. Taker and maker fees, the
  funding interval and the withdrawal state are stored per venue. Closed
  withdrawals are flagged on the spread rows.
- Local JSON API on `127.0.0.1:8843` with `/api/health`, `/api/meta`,
  `/api/exchanges`, `/api/spreads` and `/api/funding`. Filters: `size`,
  `limit`, `min_net`, `open_only`, `symbol`, `exchange`.
- React window with two tabs: Spreads and Funding. Dark terminal palette, a
  live or demo badge, a size field, an open withdrawal filter and a venue
  filter on the funding tab.
- Demo snapshot with a deterministic book, so the window renders before any
  network call. `--live` switches the spread table to public tickers through
  ccxt, with a plain HTTP path for Binance and Bybit.
- `python src/backend/main.py --summary` prints the venue count, the closed
  list, the route count and the best net spread for a terminal check.

### Notes

- Read-only: public market data only, no key, no signature, no order path.
- Public quotes can lag; the slippage reserve is a model, not a fill
  simulation.
- The funding table is a bundled snapshot. In live mode only the spread table
  reads the network.
