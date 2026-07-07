from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.adapters.base import DataBundle, TerminalDataProvider
from app.config import WorkerSettings
from app.instrument_catalog import select_profiles
from app.market_clock import resolve_market_status


class MockTerminalDataProvider(TerminalDataProvider):
    def __init__(self, settings: WorkerSettings) -> None:
        self.settings = settings
        self.profiles = select_profiles(settings)

    def collect(self) -> DataBundle:
        generated_at = datetime.now(UTC).replace(second=0, microsecond=0)
        market_statuses = [resolve_market_status(market, generated_at) for market in ("US", "HK", "CN")]
        universe: list[dict[str, object]] = []
        daily_bars: list[dict[str, object]] = []
        intraday_bars: list[dict[str, object]] = []
        fundamentals: list[dict[str, object]] = []

        for index, profile in enumerate(self.profiles):
            base_price = {
                "AAPL": 212.36,
                "NVDA": 129.64,
                "MSFT": 445.28,
                "0700.HK": 398.20,
                "9988.HK": 88.75,
                "0005.HK": 67.85,
                "600519.SH": 1678.00,
                "300750.SZ": 211.60,
                "601318.SH": 51.20,
            }[profile.symbol]
            daily_series = self._build_daily_series(profile.symbol, generated_at, base_price, index)
            intraday_series = self._build_intraday_series(profile.symbol, generated_at, daily_series[-1]["close"], index)
            last_bar = daily_series[-1]
            prev_bar = daily_series[-2]
            avg_amount = sum(float(row["amount"]) for row in daily_series[-5:]) / min(len(daily_series), 5)
            universe.append(
                {
                    "symbol": profile.symbol,
                    "market": profile.market,
                    "name": profile.name,
                    "kind": profile.kind,
                    "sector": profile.sector,
                    "tags": list(profile.tags),
                    "liquidity_tier": profile.liquidity_tier,
                    "average_turnover_million": round(avg_amount / 1_000_000, 2),
                    "last_price": round(float(last_bar["close"]), 2),
                    "price_change_pct": round(float(last_bar["pct_change"]), 2),
                    "description": profile.description,
                    "paper_position_hint": profile.paper_position_hint,
                }
            )
            daily_bars.extend(daily_series)
            intraday_bars.extend(intraday_series)
            fundamentals.append(
                {
                    "symbol": profile.symbol,
                    "market": profile.market,
                    "updated_at": last_bar["timestamp"],
                    "pe_ttm": round(8.5 + index * 4.2, 2),
                    "pb": round(1.1 + index * 0.35, 2),
                    "revenue_growth_pct": round(3.0 + index * 2.8, 2),
                    "gross_margin_pct": round(18.0 + index * 4.6, 2),
                    "debt_to_equity": round(0.22 + index * 0.11, 2),
                    "total_market_value_million": round(float(last_bar["close"]) * (35_000 + index * 5_000), 2),
                    "currency": profile.currency,
                    "quality_note": "Mock模式下生成的基本面快照，用于验证 worker/API 读写链路。",
                    "source": "mock",
                }
            )

        return DataBundle(
            generated_at=generated_at,
            provider_name="mock",
            source_mode="mock",
            market_statuses=market_statuses,
            universe=universe,
            daily_bars=daily_bars,
            intraday_bars=intraday_bars,
            fundamentals=fundamentals,
        )

    def _build_daily_series(
        self,
        symbol: str,
        generated_at: datetime,
        base_price: float,
        seed: int,
    ) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        for offset in range(self.settings.daily_history_days):
            day = generated_at - timedelta(days=self.settings.daily_history_days - offset - 1)
            drift = (offset - self.settings.daily_history_days / 2) * 0.0018
            wobble = ((offset + seed) % 5 - 2) * 0.003
            close = round(base_price * (1 + drift + wobble), 2)
            open_price = round(close * (1 - 0.004 + ((offset + seed) % 3) * 0.002), 2)
            high = round(max(open_price, close) * 1.006, 2)
            low = round(min(open_price, close) * 0.994, 2)
            pre_close = round(rows[-1]["close"], 2) if rows else round(close * 0.992, 2)
            pct_change = round(((close - pre_close) / pre_close) * 100, 2) if pre_close else 0.0
            volume = 1_400_000 + offset * 75_000 + seed * 125_000
            amount = close * volume
            rows.append(
                {
                    "symbol": symbol,
                    "timestamp": day.replace(hour=15, minute=0, second=0, microsecond=0).isoformat(),
                    "trade_date": day.strftime("%Y%m%d"),
                    "open": open_price,
                    "high": high,
                    "low": low,
                    "close": close,
                    "pre_close": pre_close,
                    "change": round(close - pre_close, 2),
                    "pct_change": pct_change,
                    "volume": int(volume),
                    "amount": round(amount, 2),
                    "turnover_rate": round(0.8 + seed * 0.2 + offset * 0.03, 2),
                    "pe": round(10 + seed * 3.5, 2),
                    "pb": round(1.2 + seed * 0.2, 2),
                    "total_market_value_million": round(close * (35_000 + seed * 5_000), 2),
                }
            )
        return rows

    def _build_intraday_series(
        self,
        symbol: str,
        generated_at: datetime,
        base_price: float,
        seed: int,
    ) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        for offset in range(self.settings.intraday_history_bars):
            point = generated_at - timedelta(minutes=(self.settings.intraday_history_bars - offset - 1) * 5)
            wobble = ((offset + seed) % 4 - 1.5) * 0.0018
            close = round(base_price * (1 - 0.004 + offset * 0.0004 + wobble), 2)
            open_price = round(close * (1 - 0.0015), 2)
            rows.append(
                {
                    "symbol": symbol,
                    "timestamp": point.isoformat(),
                    "open": open_price,
                    "high": round(close * 1.0018, 2),
                    "low": round(close * 0.9982, 2),
                    "close": close,
                    "volume": int(80_000 + offset * 4_200 + seed * 6_500),
                    "amount": round(close * (80_000 + offset * 4_200 + seed * 6_500), 2),
                }
            )
        return rows

