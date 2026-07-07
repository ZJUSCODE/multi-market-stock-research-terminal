export type MarketCode = "US" | "HK" | "CN";
export type SignalAction = "strong_buy" | "buy" | "hold" | "sell" | "strong_sell";
export type RiskLevel = "low" | "medium" | "high" | "blocked";

export interface MarketStatus {
  market: MarketCode;
  market_name: string;
  timezone: string;
  phase: string;
  is_trading: boolean;
  last_signal_refresh_at: string;
  next_refresh_at: string;
  next_session_open_at: string | null;
  next_session_close_at: string | null;
  data_freshness_seconds: number;
  notes: string[];
}

export interface MarketStatusResponse {
  generated_at: string;
  statuses: MarketStatus[];
}

export interface UniverseInstrument {
  symbol: string;
  market: MarketCode;
  name: string;
  kind: "stock" | "etf";
  sector: string;
  tags: string[];
  liquidity_tier: "high" | "core" | "watch";
  average_turnover_million: number;
  is_whitelisted: boolean;
  is_blacklisted: boolean;
  watchlisted: boolean;
}

export interface UniverseResponse {
  generated_at: string;
  instruments: UniverseInstrument[];
}

export interface SignalCard {
  id: string;
  symbol: string;
  instrument_name: string;
  market: MarketCode;
  horizon: "15m" | "60m" | "rest_of_day";
  action: SignalAction;
  confidence: number;
  expected_move_bp: number;
  risk_level: RiskLevel;
  stop_loss_bp: number;
  take_profit_bp: number;
  price: number;
  price_change_pct: number;
  updated_at: string;
  top_reasons: string[];
  event_summary: string;
  blockers: string[];
  watchlisted: boolean;
}

export interface BacktestStat {
  hit_rate: number;
  precision_top_decile: number;
  net_return_pct: number;
  max_drawdown_pct: number;
}

export interface FactorContribution {
  factor: string;
  direction: "positive" | "negative" | "neutral";
  impact: number;
  commentary: string;
}

export interface NewsItem {
  headline: string;
  source: string;
  published_at: string;
  sentiment: "positive" | "neutral" | "negative";
}

export interface SignalDetail extends SignalCard {
  feature_contributions: FactorContribution[];
  related_news: NewsItem[];
  invalidation_conditions: string[];
  risk_advice: string;
  backtest_stats: BacktestStat;
  active_alerts: number;
}

export interface PricePoint {
  timestamp: string;
  value: number;
}

export interface CandlePoint {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface HistoricalSignal {
  timestamp: string;
  action: SignalAction;
  realized_move_bp: number;
  was_correct: boolean;
}

export interface FundamentalSnapshot {
  pe_ttm: number | null;
  pb?: number | null;
  revenue_growth_pct: number | null;
  gross_margin_pct: number | null;
  debt_to_equity: number | null;
  total_market_value_million?: number | null;
  currency?: string | null;
  quality_note: string;
}

export interface InstrumentDetail {
  symbol: string;
  market: MarketCode;
  name: string;
  sector: string;
  description: string;
  tags: string[];
  last_price: number;
  price_change_pct: number;
  intraday_series: PricePoint[];
  candle_series: CandlePoint[];
  historical_signals: HistoricalSignal[];
  related_signals: SignalCard[];
  news: NewsItem[];
  fundamentals: FundamentalSnapshot;
  paper_position_hint: string;
}

export interface Watchlist {
  id: string;
  name: string;
  note: string;
  symbols: string[];
  created_at: string;
  updated_at: string;
}

export interface Alert {
  id: string;
  symbol: string;
  market: MarketCode;
  rule_type: "signal_change" | "price_breakout" | "risk_escalation";
  threshold: string;
  enabled: boolean;
  created_at: string;
  last_triggered_at: string | null;
}

export interface PaperOrder {
  id: string;
  symbol: string;
  market: MarketCode;
  side: "buy" | "sell";
  quantity: number;
  submitted_at: string;
  filled_at: string;
  fill_price: number;
  slip_bp: number;
  fees: number;
  note: string;
  status: "accepted" | "rejected";
}

export interface PaperPosition {
  symbol: string;
  market: MarketCode;
  quantity: number;
  average_cost: number;
  mark_price: number;
  unrealized_pnl: number;
  unrealized_pnl_pct: number;
}

export interface EquityPoint {
  timestamp: string;
  equity: number;
}

export interface PaperPortfolio {
  cash: number;
  market_value: number;
  total_equity: number;
  total_return_pct: number;
  win_rate: number;
  positions: PaperPosition[];
  orders: PaperOrder[];
  equity_curve: EquityPoint[];
}

export interface StrategySlice {
  market: MarketCode;
  horizon: "15m" | "60m" | "rest_of_day";
  hit_rate: number;
  precision_top_decile: number;
  net_return_pct: number;
  max_drawdown_pct: number;
  sample_size: number;
}

export interface ResearchOverview {
  generated_at: string;
  strategy_slices: StrategySlice[];
  cumulative_return_curve: EquityPoint[];
  drawdown_curve: PricePoint[];
  cohort_breakdown: Array<{ label: string; net_return_pct: number; hit_rate: number }>;
}

export interface SignalFilters {
  market?: string;
  symbol?: string;
  horizon?: string;
  action?: string;
  risk_level?: string;
}
