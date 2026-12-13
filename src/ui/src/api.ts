/**
 * Local API client for the arbitrage terminal.
 * The helpers keep the fetch and the display logic in one place.
 */

export const API_BASE = "http://127.0.0.1:8843";

async function readError(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { error?: string };

    if (typeof payload.error === "string" && payload.error !== "") {
      return payload.error;
    }
  } catch {
    // Fall through to the status line.
  }

  return `Request failed with status ${response.status}`;
}

export async function fetchJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal });

  if (!response.ok) {
    throw new Error(await readError(response));
  }

  return (await response.json()) as T;
}

/** Format a fraction as a percent with a fixed number of digits. */
export function formatPercent(value: number, digits = 3): string {
  if (!Number.isFinite(value)) {
    return "n/a";
  }

  const sign = value > 0 ? "+" : "";
  return `${sign}${(value * 100).toFixed(digits)}%`;
}

/** Format a quote volume in dollars with a short suffix. */
export function formatUsd(value: number): string {
  if (!Number.isFinite(value)) {
    return "n/a";
  }

  if (value >= 1_000_000_000) {
    return `$${(value / 1_000_000_000).toFixed(2)}B`;
  }

  if (value >= 1_000_000) {
    return `$${(value / 1_000_000).toFixed(2)}M`;
  }

  if (value >= 1_000) {
    return `$${(value / 1_000).toFixed(1)}K`;
  }

  return `$${value.toFixed(0)}`;
}

/** Turn an unknown error into a short line for the panel. */
export function errorText(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }

  return "Unknown error";
}
