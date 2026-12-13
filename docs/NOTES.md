# Developer notes

The terminal is a read-only desk tool. It reads public tickers, runs a few
arithmetic steps and paints a table. There is no account, no key, no signature
and no order path anywhere in the tree.

## Read-only by construction

- The only outbound calls are public market data endpoints. The live client in
  `spread_scanner.py` asks for a ticker and nothing else.
- No module imports a signing library and no request carries a credential
  header. A reader can check the import list of the backend: `json`, `math`,
  `argparse`, `http.server`, `urllib`, plus `ccxt` or `requests` when the live
  path is used.
- There is no storage layer. The window holds the last payload in memory and
  drops it when it closes.
- The API listens on `127.0.0.1` only, so the surface is the local machine.

## Demo snapshot and live mode

The backend starts in demo mode. The demo book is built from `_BASE_PRICES`,
`_VENUE_SKEW_BPS` and a deterministic per pair jitter, which means two runs
produce the same numbers and a screenshot stays valid. Use it for layout work,
tests and a first look at the tables.

Live mode is a flag away:

```
python src/backend/main.py --live
```

In live mode the client asks ccxt for a ticker per venue and pair. ccxt knows
the symbol format of each venue, so the registry only stores the slug. If ccxt
is missing, Binance and Bybit still answer through the small plain HTTP path;
the other venues are skipped and the API reports a 503 with the reason when no
quote arrives at all. The UI shows the active mode next to the title.

## Updating the venue list

Every venue lives in one tuple in `src/backend/exchange_config.py`. To add a
venue:

1. Copy an existing `ExchangeConfig` block and set the display name, the ccxt
   slug, the taker and maker fee, the funding interval and the withdrawal
   state.
2. Keep the tuple in reading order. The hand chips, the funding table and the
   footer count all read from this tuple, so a new row shows up everywhere.
3. Add the new venue name to `_VENUE_SKEW_BPS` and `_VENUE_VOLUME` in
   `spread_scanner.py` if the demo mode should include it in the book. A venue
   missing from those maps still works in live mode; it just sits at the
   default skew in demo mode.
4. Add the name to `_FUNDING_BIAS_BPS` in `funding_scanner.py` for the demo
   funding table. A missing name falls back to one basis point.
5. Run `python src/backend/main.py --summary` and check the venue count, the
   closed list and the positive route count.

Removing a venue is the same steps in reverse. Keep at least two venues,
otherwise the scanner refuses to start with a clear error.

## Updating a fee

Fees change more often than venues are added. Edit the `taker_fee` and
`maker_fee` fields on the row, then run the summary again: the positive route
count will move, and that is the signal to sanity check the table. A venue with
a promo fee should carry the promo expiry in `withdrawal_note` or in a comment
above the row, so the next maintainer knows when to look again.

## The spread math

For one pair and one pair of venues:

```
gross  = (sell_bid - buy_ask) / buy_ask
net    = gross - buy_taker - sell_taker - reserve
```

`reserve` comes from `slippage_reserve(size_usd, volume_usd)`:

```
reserve = 0.0005 + 0.5 * (size_usd / volume_usd)   capped at 0.004
```

Five basis points cover the usual top of book gap on a liquid pair. The
proportional term grows with the order size relative to the 24 hour quote
volume, which is why a large order on a thin book loses its edge. The cap stops
the reserve from swallowing every route on a very small venue.

`volume` on a row is the smaller of the two quote volumes, because the round
trip is limited by the thinner leg. `withdrawal_open` is true only when the
venue registry has the withdrawal open on the buy leg and on the sell leg.

## The funding math

`rate` is the funding rate for one interval, as a fraction. `spot_perp_basis`
is the perp mid over the spot mid minus one, rounded to eight decimals.
`next_payout` is the next settlement boundary in ISO 8601 UTC, computed from
the interval in the registry and the current clock.

The demo funding table is a static bias per venue scaled by a stable per pair
factor. It is not a forecast and it does not stream. A real delta neutral desk
would read the funding endpoint of each venue, size the position against the
spot book and watch the basis drift; this table only shows the shape of that
job.

## Limits a reader should know

- Public data can lag. A ticker is a snapshot with its own timestamp, and the
  window does not interpolate between snapshots. A route that looks open for
  two seconds may be gone by the time a human reads the row.
- Taker fees are hand-maintained. A VIP tier, a promo or a maker rebate changes
  the answer, and the registry only carries the standard tier.
- The slippage reserve is a blunt model, not a fill simulation. It does not
  read depth, so a large order can still look better than it would fill.
- Withdrawal state is a point in time. A paused chain can reopen while the
  window is open; reload the table after a known maintenance window.
- The scanner does not model transfer time, chain fees, minimum withdrawal
  sizes or the price drift during the transfer. Those are the parts a reader
  has to judge.
- Funding is shown for the bundled snapshot. In live mode the spread table is
  live while the funding table stays a snapshot; the mode badge describes the
  process, not each row.

## Layout and ports

```
src/backend/main.py                 local API and CLI summary
src/backend/spread_scanner.py       book, fee math, slippage model
src/backend/funding_scanner.py      funding snapshot and payout clock
src/backend/exchange_config.py      venue registry, fees, withdrawal state
src/ui/src/App.tsx                  window shell with two tabs
src/ui/src/components/SpreadTable.tsx
src/ui/src/components/FundingTable.tsx
```

The API listens on `127.0.0.1:8843`. The Vite dev server listens on port 5176.
The React code calls the API directly, so the handler answers `OPTIONS` with
`Access-Control-Allow-Origin: *` for the loopback origin.

## Tests

The backend has no test framework dependency. A quick check is the summary
command plus a few curl calls:

```
python src/backend/main.py --summary
curl "http://127.0.0.1:8843/api/spreads?size=25000&limit=5"
curl "http://127.0.0.1:8843/api/funding?exchange=MEXC&limit=5"
```

Bad input is rejected with a 400 and a short message. A scan that cannot reach
the network in live mode returns 503 with the reason, which keeps the UI error
line useful.
