/**
 * Shared data shapes for the arbitrage terminal.
 * The shapes match the JSON served by the Python backend.
 */

export interface ExchangeConfig {
  name: string;
  slug: string;
  taker_fee: number;
  maker_fee: number;
  funding_interval_hours: number;
  withdrawal_open: boolean;
  withdrawal_note: string;
}

export interface Spread {
  symbol: string;
  buy_exchange: string;
  sell_exchange: string;
  net_spread: number;
  volume: number;
  withdrawal_open: boolean;
}

export interface SpreadPayload {
  mode: string;
  size_usd: number;
  count: number;
  rows: Spread[];
  slippage_floor: number;
}

export interface FundingRate {
  symbol: string;
  exchange: string;
  rate: number;
  next_payout: string;
  spot_perp_basis: number;
}

export interface FundingPayload {
  mode: string;
  count: number;
  rows: FundingRate[];
}

export interface Meta {
  version: string;
  mode: string;
  exchanges: number;
  symbols: number;
  funding_rows: number;
  default_size_usd: number;
  base_assets: string[];
  quote_assets: string[];
  closed_venues: string[];
  taker_fees: Record<string, number>;
  slippage_floor: number;
  slippage_ceiling: number;
}
