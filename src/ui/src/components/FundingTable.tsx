import { useEffect, useMemo, useState } from "react";
import type { CSSProperties } from "react";
import { API_BASE, errorText, fetchJson, formatPercent } from "../api";
import type { FundingPayload, FundingRate } from "../types";

const LIMIT = 200;
const INTERVALS_PER_YEAR = 3 * 365;

function payoutLabel(value: string): string {
  return value.replace("T", " ").replace("Z", " UTC");
}

export default function FundingTable() {
  const [rows, setRows] = useState<FundingRate[]>([]);
  const [venue, setVenue] = useState("all");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();

    setBusy(true);

    fetchJson<FundingPayload>(
      `${API_BASE}/api/funding?limit=${LIMIT}`,
      controller.signal,
    )
      .then((payload) => {
        setRows(payload.rows);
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
  }, []);

  const venues = useMemo(() => {
    const names = new Set(rows.map((row) => row.exchange));
    return Array.from(names).sort();
  }, [rows]);

  const visible = useMemo(() => {
    if (venue === "all") {
      return rows;
    }

    return rows.filter((row) => row.exchange === venue);
  }, [rows, venue]);

  const positive = visible.filter((row) => row.rate > 0).length;
  const negative = visible.length - positive;

  return (
    <section style={styles.section}>
      <div style={styles.toolbar}>
        <label style={styles.field}>
          <span style={styles.label}>Venue</span>
          <select
            style={styles.select}
            value={venue}
            onChange={(event) => setVenue(event.target.value)}
          >
            <option value="all">All venues</option>
            {venues.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>

        <span style={styles.summary}>
          {visible.length} markets · {positive} positive · {negative} negative
          {busy ? " · loading" : ""}
        </span>
      </div>

      {error !== "" && <p style={styles.error}>{error}</p>}

      <article style={styles.panel}>
        <div style={styles.tableHead}>
          <span style={styles.headCell}>Pair</span>
          <span style={styles.headCell}>Venue</span>
          <span style={styles.headCell}>Rate per interval</span>
          <span style={styles.headCell}>Annualized</span>
          <span style={styles.headCell}>Next payout</span>
          <span style={styles.headCell}>Spot/perp basis</span>
        </div>

        {visible.map((row) => (
          <div key={`${row.exchange}-${row.symbol}`} style={styles.row}>
            <span style={styles.symbol}>{row.symbol}</span>
            <span style={styles.venue}>{row.exchange}</span>
            <span style={row.rate >= 0 ? styles.ratePositive : styles.rateNegative}>
              {formatPercent(row.rate, 4)}
            </span>
            <span style={styles.annualized}>
              {formatPercent(row.rate * INTERVALS_PER_YEAR, 1)}
            </span>
            <span style={styles.time}>{payoutLabel(row.next_payout)}</span>
            <span style={styles.basis}>
              {formatPercent(row.spot_perp_basis, 3)}
            </span>
          </div>
        ))}

        {visible.length === 0 && error === "" && (
          <p style={styles.empty}>
            No funding rows for this venue. Pick another venue or restart the
            backend.
          </p>
        )}
      </article>

      <p style={styles.note}>
        A positive rate means longs pay shorts, so a delta neutral position
        collects while the perp trades above spot. Annualized is the interval
        rate times three payouts a day times 365 days; it assumes the rate
        holds, which it rarely does.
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
    justifyContent: "space-between",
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
  select: {
    padding: "8px 12px",
    borderRadius: "8px",
    border: "1px solid #2f3a46",
    background: "#0f151c",
    color: "#e8edf2",
    fontSize: "14px",
  },
  summary: {
    fontSize: "12px",
    color: "#6f7d8a",
    padding: "0 0 8px 0",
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
    gridTemplateColumns: "1fr 0.9fr 1fr 0.9fr 1.2fr 1fr",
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
    gridTemplateColumns: "1fr 0.9fr 1fr 0.9fr 1.2fr 1fr",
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
  ratePositive: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#6fd6a6",
  },
  rateNegative: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#e8a08c",
  },
  annualized: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#b9c5d0",
  },
  time: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#93a1ae",
    fontSize: "12px",
  },
  basis: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#93a1ae",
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
