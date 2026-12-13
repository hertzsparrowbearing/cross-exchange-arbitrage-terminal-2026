import { useEffect, useState } from "react";
import type { CSSProperties } from "react";
import SpreadTable from "./components/SpreadTable";
import FundingTable from "./components/FundingTable";
import { API_BASE, errorText, fetchJson } from "./api";
import type { Meta } from "./types";

type TabId = "spreads" | "funding";

const TABS: ReadonlyArray<{ id: TabId; label: string }> = [
  { id: "spreads", label: "Spreads" },
  { id: "funding", label: "Funding" },
];

export default function App() {
  const [tab, setTab] = useState<TabId>("spreads");
  const [meta, setMeta] = useState<Meta | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    fetchJson<Meta>(`${API_BASE}/api/meta`, controller.signal)
      .then((data) => {
        setMeta(data);
        setError("");
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setError(errorText(cause));
        }
      });

    return () => controller.abort();
  }, []);

  const mode = meta?.mode ?? "demo";

  return (
    <div style={styles.app}>
      <header style={styles.header}>
        <div>
          <h1 style={styles.title}>Cross-Exchange Arbitrage Terminal</h1>
          <p style={styles.subtitle}>
            Net spread after taker fees and slippage reserve
          </p>
        </div>

        <div style={styles.badges}>
          <span style={mode === "live" ? styles.live : styles.demo}>
            {mode} data
          </span>
          <span style={styles.badge}>Read-only</span>
        </div>
      </header>

      {error !== "" && (
        <div style={styles.error}>
          Backend is not reachable ({error}). Start it with{" "}
          <code style={styles.code}>python src/backend/main.py</code>.
        </div>
      )}

      <nav style={styles.tabs}>
        {TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id)}
            style={tab === item.id ? styles.tabActive : styles.tab}
          >
            {item.label}
          </button>
        ))}
      </nav>

      <main style={styles.content}>
        {tab === "spreads" && (
          <SpreadTable defaultSize={meta?.default_size_usd ?? 10000} />
        )}
        {tab === "funding" && <FundingTable />}
      </main>

      <footer style={styles.footer}>
        No API keys · no order routing · public quotes only
        {meta !== null ? ` · v${meta.version}` : ""}
        {meta !== null ? ` · ${meta.exchanges} venues` : ""}
      </footer>
    </div>
  );
}

const styles = {
  app: {
    display: "flex",
    flexDirection: "column",
    minHeight: "100%",
    padding: "26px 30px",
    boxSizing: "border-box",
    gap: "14px",
  },
  header: {
    display: "flex",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: "16px",
  },
  title: {
    margin: 0,
    fontSize: "24px",
    letterSpacing: "0.3px",
    color: "#eef3f8",
  },
  subtitle: {
    margin: "6px 0 0",
    fontSize: "13px",
    color: "#93a1ae",
  },
  badges: {
    display: "flex",
    gap: "8px",
    alignItems: "center",
  },
  badge: {
    padding: "4px 10px",
    borderRadius: "999px",
    border: "1px solid #2b4a5e",
    color: "#7fb8d8",
    fontSize: "12px",
    whiteSpace: "nowrap",
  },
  demo: {
    padding: "4px 10px",
    borderRadius: "999px",
    border: "1px solid #5a4a24",
    background: "#241f14",
    color: "#e8c47a",
    fontSize: "12px",
    whiteSpace: "nowrap",
  },
  live: {
    padding: "4px 10px",
    borderRadius: "999px",
    border: "1px solid #2a5a44",
    background: "#14241c",
    color: "#7fd6a8",
    fontSize: "12px",
    whiteSpace: "nowrap",
  },
  error: {
    padding: "10px 12px",
    borderRadius: "8px",
    border: "1px solid #6b3a2a",
    background: "#241713",
    color: "#e8b49b",
    fontSize: "13px",
  },
  code: {
    fontFamily: "Consolas, ui-monospace, monospace",
    color: "#f0c9a8",
  },
  tabs: {
    display: "flex",
    gap: "8px",
    boxShadow: "inset 0 -1px 0 #26303b",
    padding: "0 0 10px 0",
  },
  tab: {
    padding: "8px 20px",
    borderRadius: "8px",
    border: "1px solid transparent",
    background: "transparent",
    color: "#93a1ae",
    fontSize: "14px",
    cursor: "pointer",
  },
  tabActive: {
    padding: "8px 20px",
    borderRadius: "8px",
    border: "1px solid #2b4a5e",
    background: "#152029",
    color: "#a8d2ec",
    fontSize: "14px",
    cursor: "pointer",
  },
  content: {
    flex: 1,
    minHeight: 0,
  },
  footer: {
    fontSize: "11px",
    color: "#6f7d8a",
  },
} satisfies Record<string, CSSProperties>;
