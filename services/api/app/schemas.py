from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


SignalAction = Literal["strong_buy", "buy", "hold", "sell", "strong_sell"]
RiskLevel = Literal["low", "medium", "high", "blocked"]
MarketCode = Literal["US", "HK", "CN"]
InstrumentKind = Literal["stock", "etf"]
OrderSide = Literal["buy", "sell"]


class MarketStatus(BaseModel):
    market: MarketCode
    market_name: str
    timezone: str
    phase: str
    is_trading: bool
    last_signal_refresh_at: datetime
    next_refresh_at: datetime
    next_session_open_at: datetime | None = None
    next_session_close_at: datetime | None = None
    data_freshness_seconds: int
    notes: list[str] = Field(default_factory=list)


class MarketStatusResponse(BaseModel):
    generated_at: datetime
    statuses: list[MarketStatus]


class UniverseInstrument(BaseModel):
    symbol: str
    market: MarketCode
    name: str
    kind: InstrumentKind
    sector: str
    tags: list[str]
    liquidity_tier: Literal["high", "core", "watch"]
    average_turnover_million: float
    is_whitelisted: bool = True
    is_blacklisted: bool = False
    watchlisted: bool = False


class UniverseResponse(BaseModel):
    generated_at: datetime
    instruments: list[UniverseInstrument]


class SignalCard(BaseModel):
    id: str
    symbol: str
    instrument_name: str
    market: MarketCode
    horizon: Literal["15m", "60m", "rest_of_day"]
    action: SignalAction
    confidence: float = Field(ge=0, le=1)
    expected_move_bp: int
    risk_level: RiskLevel
    stop_loss_bp: int
    take_profit_bp: int
    price: float
    price_change_pct: float
    updated_at: datetime
    top_reasons: list[str]
    event_summary: str
    blockers: list[str]
    watchlisted: bool


class BacktestStat(BaseModel):
    hit_rate: float
    precision_top_decile: float
    net_return_pct: float
    max_drawdown_pct: float


class FactorContribution(BaseModel):
    factor: str
    direction: Literal["positive", "negative", "neutral"]
    impact: float
    commentary: str


class NewsItem(BaseModel):
    headline: str
    source: str
    published_at: datetime
    sentiment: Literal["positive", "neutral", "negative"]


class SignalDetail(SignalCard):
    feature_contributions: list[FactorContribution]
    related_news: list[NewsItem]
    invalidation_conditions: list[str]
    risk_advice: str
    backtest_stats: BacktestStat
    active_alerts: int = 0


class PricePoint(BaseModel):
    timestamp: datetime
    value: float


class CandlePoint(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


class HistoricalSignal(BaseModel):
    timestamp: datetime
    action: SignalAction
    realized_move_bp: int
    was_correct: bool


class FundamentalSnapshot(BaseModel):
    pe_ttm: float | None = None
    pb: float | None = None
    revenue_growth_pct: float | None = None
    gross_margin_pct: float | None = None
    debt_to_equity: float | None = None
    total_market_value_million: float | None = None
    currency: str | None = None
    quality_note: str


class InstrumentDetail(BaseModel):
    symbol: str
    market: MarketCode
    name: str
    sector: str
    description: str
    tags: list[str]
    last_price: float
    price_change_pct: float
    intraday_series: list[PricePoint]
    candle_series: list[CandlePoint]
    historical_signals: list[HistoricalSignal]
    related_signals: list[SignalCard]
    news: list[NewsItem]
    fundamentals: FundamentalSnapshot
    paper_position_hint: str


class Watchlist(BaseModel):
    id: str
    name: str
    note: str = ""
    symbols: list[str]
    created_at: datetime
    updated_at: datetime


class WatchlistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    note: str = Field(default="", max_length=120)
    symbols: list[str] = Field(default_factory=list, max_length=20)


class Alert(BaseModel):
    id: str
    symbol: str
    market: MarketCode
    rule_type: Literal["signal_change", "price_breakout", "risk_escalation"]
    threshold: str
    enabled: bool = True
    created_at: datetime
    last_triggered_at: datetime | None = None


class AlertCreate(BaseModel):
    symbol: str
    rule_type: Literal["signal_change", "price_breakout", "risk_escalation"]
    threshold: str


class PaperOrder(BaseModel):
    id: str
    symbol: str
    market: MarketCode
    side: OrderSide
    quantity: int
    submitted_at: datetime
    filled_at: datetime
    fill_price: float
    slip_bp: int
    fees: float
    note: str = ""
    status: Literal["accepted", "rejected"] = "accepted"


class PaperOrderCreate(BaseModel):
    symbol: str
    side: OrderSide
    quantity: int = Field(gt=0, le=100000)
    note: str = Field(default="", max_length=160)


class PaperPosition(BaseModel):
    symbol: str
    market: MarketCode
    quantity: int
    average_cost: float
    mark_price: float
    unrealized_pnl: float
    unrealized_pnl_pct: float


class EquityPoint(BaseModel):
    timestamp: datetime
    equity: float


class PaperPortfolio(BaseModel):
    cash: float
    market_value: float
    total_equity: float
    total_return_pct: float
    win_rate: float
    positions: list[PaperPosition]
    orders: list[PaperOrder]
    equity_curve: list[EquityPoint]


class StrategySlice(BaseModel):
    market: MarketCode
    horizon: Literal["15m", "60m", "rest_of_day"]
    hit_rate: float
    precision_top_decile: float
    net_return_pct: float
    max_drawdown_pct: float
    sample_size: int


class ResearchOverview(BaseModel):
    generated_at: datetime
    strategy_slices: list[StrategySlice]
    cumulative_return_curve: list[EquityPoint]
    drawdown_curve: list[PricePoint]
    cohort_breakdown: list[dict[str, str | float]]


class CreatedEnvelope(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    item: Watchlist | Alert | PaperOrder
