import { useEffect, useState } from "react";
import type { CSSProperties } from "react";
import { API_BASE, errorText, fetchJson, formatPercent, formatUsd } from "../api";
import type { Spread, SpreadPayload } from "../types";

interface Props {
  defaultSize: number;
}

const LIMIT = 40;

export default function SpreadTable({ defaultSize }: Props) {
  const [size, setSize] = useState(String(defaultSize));
  const [openOnly, setOpenOnly] = useState(false);
  const [rows, setRows] = useState<Spread[]>([]);
  const [count, setCount] = useState(0);
  const [floor, setFloor] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const query =
      `size=${encodeURIComponent(String(defaultSize))}` +
      `&limit=${LIMIT}`;

    setBusy(true);

    fetchJson<SpreadPayload>(
      `${API_BASE}/api/spreads?${query}`,
      controller.signal,
    )
      .then((payload) => {
        setRows(payload.rows);
        setCount(payload.count);
        setFloor(payload.slippage_floor);
        setError("");
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setError(errorText(cause));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setBusy(false);
        }
      });

    return () => controller.abort();
  }, [defaultSize]);

  async function scan() {
    setBusy(true);
    setError("");

    const query =
      `size=${encodeURIComponent(size)}` +
      `&limit=${LIMIT}` +
      (openOnly ? "&open_only=1" : "");

    try {
      const payload = await fetchJson<SpreadPayload>(
        `${API_BASE}/api/spreads?${query}`,
      );
      setRows(payload.rows);
      setCount(payload.count);
      setFloor(payload.slippage_floor);
    } catch (cause: unknown) {
      setError(errorText(cause));
      setRows([]);
    } finally {
      setBusy(false);
    }
  }

  const positive = rows.filter((row) => row.net_spread > 0).length;

  return (
    <section style={styles.section}>
      <div style={styles.toolbar}>
        <label style={styles.field}>
          <span style={styles.label}>Order size (USD)</span>
          <input
            style={styles.input}
            value={size}
            onChange={(event) => setSize(event.target.value)}
            inputMode="numeric"
          />
        </label>

        <label style={styles.checkField}>
          <input
            type="checkbox"
            style={styles.check}
            checked={openOnly}
            onChange={(event) => setOpenOnly(event.target.checked)}
          />
          <span style={styles.checkText}>Open withdrawal only</span>
        </label>

        <button
          type="button"
          style={styles.primary}
          onClick={scan}
          disabled={busy}
        >
          {busy ? "Scanning..." : "Scan spreads"}
        </button>

        <span style={styles.summary}>
          {count} routes · {positive} above zero in view · fee floor{" "}
          {formatPercent(floor, 3)}
        </span>
      </div>

      {error !== "" && <p style={styles.error}>{error}</p>}

      <article style={styles.panel}>
        <div style={styles.tableHead}>
          <span style={styles.headCell}>Pair</span>
          <span style={styles.headCell}>Buy</span>
          <span style={styles.headCell}>Sell</span>
          <span style={styles.headCell}>Net spread</span>
          <span style={styles.headCell}>24h volume</span>
          <span style={styles.headCell}>Withdrawal</span>
        </div>

        {rows.map((row) => (
          <div
            key={`${row.symbol}-${row.buy_exchange}-${row.sell_exchange}`}
            style={styles.row}
          >
            <span style={styles.symbol}>{row.symbol}</span>
            <span style={styles.venue}>{row.buy_exchange}</span>
            <span style={styles.venue}>{row.sell_exchange}</span>
            <span
              style={
                row.net_spread > 0 ? styles.netPositive : styles.netNegative
              }
            >
              {formatPercent(row.net_spread, 3)}
            </span>
            <span style={styles.volume}>{formatUsd(row.volume)}</span>
            <span style={row.withdrawal_open ? styles.openTag : styles.closedTag}>
              {row.withdrawal_open ? "open" : "closed"}
            </span>
          </div>
        ))}

        {rows.length === 0 && error === "" && (
          <p style={styles.empty}>
            No routes yet. Raise the size, lower the filter or start the
            backend in live mode.
          </p>
        )}
      </article>

      <p style={styles.note}>
        Net spread is the gross gap between the two quotes minus the taker fee
        of each venue and the slippage reserve. A closed withdrawal means the
        route cannot be settled right now, so treat the row as a reference.
      </p>
    </section>
  );
}

const styles = {
  section: {
    display: "flex",
    flexDirection: "column",
    gap: "14px",
  },
  toolbar: {
    display: "flex",
    flexWrap: "wrap",
    alignItems: "flex-end",
    gap: "14px",
  },
  field: {
    display: "flex",
    flexDirection: "column",
    gap: "6px",
  },
  label: {
    fontSize: "11px",
    letterSpacing: "1.2px",
    textTransform: "uppercase",
    color: "#93a1ae",
  },
  input: {
    width: "150px",
    padding: "8px 12px",
    borderRadius: "8px",
    border: "1px solid #2f3a46",
    background: "#0f151c",
    color: "#e8edf2",
    fontSize: "14px",
  },
  checkField: {
    display: "flex",
    alignItems: "center",
    gap: "8px",
    padding: "8px 0",
  },
  check: {
    width: "15px",
    height: "15px",
    accentColor: "#4fa3d1",
    cursor: "pointer",
  },
  checkText: {
    fontSize: "13px",
    color: "#b9c5d0",
  },
  primary: {
    padding: "9px 18px",
    borderRadius: "8px",
    border: "1px solid #2b5b7a",
    background: "#12222c",
    color: "#a8d2ec",
    fontSize: "13px",
    cursor: "pointer",
  },
  summary: {
    fontSize: "12px",
    color: "#6f7d8a",
  },
  error: {
    margin: 0,
    padding: "10px 12px",
    borderRadius: "8px",
    border: "1px solid #6b3a2a",
    background: "#241713",
    color: "#e8b49b",
    fontSize: "13px",
  },
  panel: {
    padding: "8px 18px 14px",
    borderRadius: "12px",
    border: "1px solid #26303b",
    background: "#161c24",
  },
  tableHead: {
    display: "grid",
    gridTemplateColumns: "1.05fr 1fr 1fr 0.9fr 0.9fr 0.8fr",
    gap: "12px",
    padding: "10px 0",
    boxShadow: "inset 0 -1px 0 #26303b",
  },
  headCell: {
    fontSize: "11px",
    letterSpacing: "1.1px",
    textTransform: "uppercase",
    color: "#93a1ae",
  },
  row: {
    display: "grid",
    gridTemplateColumns: "1.05fr 1fr 1fr 0.9fr 0.9fr 0.8fr",
    gap: "12px",
    alignItems: "center",
    padding: "9px 0",
    boxShadow: "inset 0 -1px 0 #1f2831",
    fontSize: "13px",
  },
  symbol: {
    color: "#e8edf2",
  },
  venue: {
    color: "#b9c5d0",
  },
  netPositive: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#6fd6a6",
  },
  netNegative: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#8b98a5",
  },
  volume: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#93a1ae",
  },
  openTag: {
    padding: "2px 8px",
    borderRadius: "999px",
    border: "1px solid #2a5a44",
    color: "#7fd6a8",
    fontSize: "11px",
    justifySelf: "start",
  },
  closedTag: {
    padding: "2px 8px",
    borderRadius: "999px",
    border: "1px solid #6b3a2a",
    background: "#241713",
    color: "#e8a08c",
    fontSize: "11px",
    justifySelf: "start",
  },
  empty: {
    margin: "14px 0 0",
    fontSize: "13px",
    color: "#93a1ae",
  },
  note: {
    margin: 0,
    fontSize: "12px",
    lineHeight: 1.5,
    color: "#6f7d8a",
  },
} satisfies Record<string, CSSProperties>;
