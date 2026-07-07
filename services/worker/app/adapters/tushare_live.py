from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pandas as pd
import tushare as ts

from app.adapters.base import DataBundle, TerminalDataProvider
from app.config import WorkerSettings
from app.instrument_catalog import InstrumentProfile, select_profiles
from app.market_clock import resolve_market_status


class TushareLiveProvider(TerminalDataProvider):
    def __init__(self, settings: WorkerSettings) -> None:
        if not settings.tushare_token:
            raise RuntimeError("TUSHARE_TOKEN is required when source mode is live.")
        self.settings = settings
        self.profiles = select_profiles(settings)
        ts.set_token(settings.tushare_token)
        self.pro = ts.pro_api(settings.tushare_token)

    def collect(self) -> DataBundle:
        generated_at = datetime.now(UTC).replace(second=0, microsecond=0)
        market_statuses = [resolve_market_status(market, generated_at) for market in ("US", "HK", "CN")]
        universe: list[dict[str, Any]] = []
        daily_bars: list[dict[str, Any]] = []
        intraday_bars: list[dict[str, Any]] = []
        fundamentals: list[dict[str, Any]] = []
        market_notes: dict[str, set[str]] = {"US": set(), "HK": set(), "CN": set()}

        for profile in self.profiles:
            basic_payload = self._fetch_basic(profile)
            daily_frame, daily_source = self._fetch_daily_frame(profile)
            daily_rows = self._normalize_daily_rows(profile, daily_frame)
            if not daily_rows:
                market_notes[profile.market].add(f"{profile.symbol} 未返回日线数据。")
                continue

            intraday_frame, intraday_source = self._fetch_intraday_frame(profile, daily_rows[-1]["trade_date"])
            intraday_rows = self._normalize_intraday_rows(profile, intraday_frame)
            if not intraday_rows:
                intraday_rows = self._synthesize_intraday_rows(profile, daily_rows)
                intraday_source = f"{intraday_source}+daily_proxy" if intraday_source else "daily_proxy"
                market_notes[profile.market].add(f"{profile.symbol} 未拿到分钟数据，分时图回退到日频代理。")

            fundamental_row = self._build_fundamental_row(profile, daily_rows, daily_source)
            if profile.market == "CN":
                fundamental_row = self._merge_cn_financials(profile, fundamental_row)
            elif profile.market == "HK":
                fundamental_row = self._merge_hk_financials(profile, fundamental_row, market_notes)
            elif profile.market == "US":
                fundamental_row = self._merge_us_financials(profile, fundamental_row, market_notes)

            last_bar = daily_rows[-1]
            avg_amount = sum(float(row["amount"]) for row in daily_rows[-5:]) / min(len(daily_rows), 5)
            universe.append(
                {
                    "symbol": profile.symbol,
                    "market": profile.market,
                    "name": str(basic_payload.get("name") or profile.name),
                    "kind": profile.kind,
                    "sector": str(basic_payload.get("sector") or profile.sector),
                    "tags": list(profile.tags),
                    "liquidity_tier": profile.liquidity_tier,
                    "average_turnover_million": round(avg_amount / 1_000_000, 2),
                    "last_price": round(float(last_bar["close"]), 2),
                    "price_change_pct": round(float(last_bar["pct_change"]), 2),
                    "description": profile.description,
                    "paper_position_hint": profile.paper_position_hint,
                    "data_source": daily_source,
                    "intraday_source": intraday_source,
                }
            )
            daily_bars.extend(daily_rows)
            intraday_bars.extend(intraday_rows)
            fundamentals.append(fundamental_row)

        if not universe:
            raise RuntimeError("Tushare returned no market data for the configured instrument universe.")

        for status in market_statuses:
            market = str(status["market"])
            status["last_signal_refresh_at"] = generated_at
            status["next_refresh_at"] = generated_at + timedelta(minutes=self.settings.refresh_interval_minutes)
            status["data_freshness_seconds"] = 0
            if market_notes[market]:
                status["notes"] = list(status["notes"]) + sorted(market_notes[market])

        return DataBundle(
            generated_at=generated_at,
            provider_name="tushare",
            source_mode="live",
            market_statuses=market_statuses,
            universe=universe,
            daily_bars=daily_bars,
            intraday_bars=intraday_bars,
            fundamentals=fundamentals,
        )

    def _fetch_basic(self, profile: InstrumentProfile) -> dict[str, Any]:
        try:
            if profile.market == "CN":
                df = self.pro.stock_basic(
                    ts_code=profile.vendor_symbol,
                    fields="ts_code,name,industry,list_date",
                )
                if df.empty:
                    return {}
                row = df.iloc[0].to_dict()
                return {"name": row.get("name"), "sector": row.get("industry")}
            if profile.market == "HK":
                df = self.pro.hk_basic(
                    ts_code=profile.vendor_symbol,
                    fields="ts_code,name,fullname,list_date,curr_type",
                )
                if df.empty:
                    return {}
                row = df.iloc[0].to_dict()
                return {"name": row.get("name")}
            df = self.pro.us_basic(
                ts_code=profile.vendor_symbol,
                fields="ts_code,name,classify,list_date",
            )
            if df.empty:
                return {}
            row = df.iloc[0].to_dict()
            return {"name": row.get("name")}
        except Exception:
            return {}

    def _fetch_daily_frame(self, profile: InstrumentProfile) -> tuple[pd.DataFrame, str]:
        start_date = (datetime.now(UTC) - timedelta(days=max(self.settings.daily_history_days * 3, 45))).strftime("%Y%m%d")
        if profile.market == "CN":
            try:
                return (
                    ts.pro_bar(
                        api=self.pro,
                        ts_code=profile.vendor_symbol,
                        asset="E",
                        adj="qfq",
                        freq="D",
                        start_date=start_date,
                    ),
                    "pro_bar_cn_qfq",
                )
            except Exception:
                return (self.pro.daily(ts_code=profile.vendor_symbol, start_date=start_date), "daily_cn")

        if profile.market == "HK":
            try:
                frame = ts.pro_bar(
                    api=self.pro,
                    ts_code=profile.vendor_symbol,
                    asset="H",
                    adj="qfq",
                    freq="D",
                    start_date=start_date,
                )
                if not frame.empty:
                    return frame, "pro_bar_hk_qfq"
            except Exception:
                pass
            return (self.pro.hk_daily(ts_code=profile.vendor_symbol, start_date=start_date), "hk_daily")

        try:
            frame = ts.pro_bar(
                api=self.pro,
                ts_code=profile.vendor_symbol,
                asset="X",
                adj="qfq",
                freq="D",
                start_date=start_date,
            )
            if not frame.empty:
                return frame, "pro_bar_us_qfq"
        except Exception:
            pass
        return (self.pro.us_daily(ts_code=profile.vendor_symbol, start_date=start_date), "us_daily")

    def _fetch_intraday_frame(self, profile: InstrumentProfile, last_trade_date: str) -> tuple[pd.DataFrame, str]:
        if profile.market == "CN":
            try:
                frame = self.pro.rt_min_daily(freq="5MIN", ts_code=profile.vendor_symbol)
                if not frame.empty:
                    return frame, "rt_min_daily"
            except Exception:
                pass
            start = datetime.strptime(last_trade_date, "%Y%m%d").strftime("%Y-%m-%d 09:00:00")
            end = datetime.strptime(last_trade_date, "%Y%m%d").strftime("%Y-%m-%d 19:00:00")
            try:
                return (
                    self.pro.stk_mins(
                        ts_code=profile.vendor_symbol,
                        freq="5min",
                        start_date=start,
                        end_date=end,
                    ),
                    "stk_mins",
                )
            except Exception:
                return pd.DataFrame(), ""

        if profile.market == "HK":
            start = datetime.strptime(last_trade_date, "%Y%m%d").strftime("%Y-%m-%d 09:00:00")
            end = datetime.strptime(last_trade_date, "%Y%m%d").strftime("%Y-%m-%d 19:00:00")
            try:
                return (
                    self.pro.hk_mins(
                        ts_code=profile.vendor_symbol,
                        freq="5min",
                        start_date=start,
                        end_date=end,
                    ),
                    "hk_mins",
                )
            except Exception:
                return pd.DataFrame(), ""

        return pd.DataFrame(), ""

    def _normalize_daily_rows(self, profile: InstrumentProfile, frame: pd.DataFrame) -> list[dict[str, Any]]:
        if frame is None or frame.empty:
            return []
        normalized = frame.copy()
        normalized.columns = [str(column).lower() for column in normalized.columns]
        trade_col = "trade_date" if "trade_date" in normalized.columns else "date"
        pct_col = "pct_chg" if "pct_chg" in normalized.columns else "pct_change"
        if pct_col not in normalized.columns:
            pct_col = ""
        if "vol" in normalized.columns:
            normalized["volume"] = normalized["vol"]
        elif "volume" not in normalized.columns:
            normalized["volume"] = 0
        if "amount" not in normalized.columns:
            normalized["amount"] = 0.0
        if "pre_close" not in normalized.columns:
            normalized["pre_close"] = normalized["close"].shift(-1)
        normalized = normalized.sort_values(by=trade_col, ascending=True)
        rows: list[dict[str, Any]] = []
        for _, row in normalized.tail(self.settings.daily_history_days).iterrows():
            trade_date = str(row.get(trade_col, "")).replace("-", "")
            close = self._safe_float(row.get("close"))
            open_price = self._safe_float(row.get("open"))
            high = self._safe_float(row.get("high"))
            low = self._safe_float(row.get("low"))
            pre_close = self._safe_float(row.get("pre_close"))
            change = self._safe_float(row.get("change"))
            pct_change = self._safe_float(row.get(pct_col)) if pct_col else 0.0
            if not pct_change and close is not None and pre_close:
                pct_change = round(((close - pre_close) / pre_close) * 100, 2)
            if change is None and close is not None and pre_close is not None:
                change = round(close - pre_close, 2)
            timestamp = datetime.strptime(trade_date, "%Y%m%d").replace(tzinfo=UTC, hour=15)
            rows.append(
                {
                    "symbol": profile.symbol,
                    "timestamp": timestamp.isoformat(),
                    "trade_date": trade_date,
                    "open": open_price or close or 0.0,
                    "high": high or close or 0.0,
                    "low": low or close or 0.0,
                    "close": close or 0.0,
                    "pre_close": pre_close or close or 0.0,
                    "change": change or 0.0,
                    "pct_change": pct_change or 0.0,
                    "volume": int(self._safe_float(row.get("volume")) or 0),
                    "amount": self._normalize_amount(profile.market, self._safe_float(row.get("amount"))),
                    "turnover_rate": self._safe_float(row.get("turnover_rate") or row.get("tor")) or 0.0,
                    "pe": self._safe_float(row.get("pe") or row.get("pe_ttm")),
                    "pb": self._safe_float(row.get("pb") or row.get("pb_ttm")),
                    "total_market_value_million": self._normalize_market_value(profile.market, self._safe_float(row.get("total_mv") or row.get("total_market_cap"))),
                }
            )
        return rows

    def _normalize_intraday_rows(self, profile: InstrumentProfile, frame: pd.DataFrame) -> list[dict[str, Any]]:
        if frame is None or frame.empty:
            return []
        normalized = frame.copy()
        normalized.columns = [str(column).lower() for column in normalized.columns]
        time_col = "trade_time" if "trade_time" in normalized.columns else "time"
        if "vol" in normalized.columns:
            normalized["volume"] = normalized["vol"]
        elif "volume" not in normalized.columns:
            normalized["volume"] = 0
        if "amount" not in normalized.columns:
            normalized["amount"] = 0.0
        normalized = normalized.sort_values(by=time_col, ascending=True)
        rows: list[dict[str, Any]] = []
        for _, row in normalized.tail(self.settings.intraday_history_bars).iterrows():
            timestamp = pd.to_datetime(row.get(time_col), utc=True)
            rows.append(
                {
                    "symbol": profile.symbol,
                    "timestamp": timestamp.isoformat(),
                    "open": self._safe_float(row.get("open")) or self._safe_float(row.get("close")) or 0.0,
                    "high": self._safe_float(row.get("high")) or self._safe_float(row.get("close")) or 0.0,
                    "low": self._safe_float(row.get("low")) or self._safe_float(row.get("close")) or 0.0,
                    "close": self._safe_float(row.get("close")) or 0.0,
                    "volume": int(self._safe_float(row.get("volume")) or 0),
                    "amount": self._normalize_amount(profile.market, self._safe_float(row.get("amount"))),
                }
            )
        return rows

    def _synthesize_intraday_rows(self, profile: InstrumentProfile, daily_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seed_rows = daily_rows[-self.settings.intraday_history_bars :]
        if not seed_rows:
            return []
        end_time = datetime.now(UTC).replace(second=0, microsecond=0)
        rows: list[dict[str, Any]] = []
        for offset, row in enumerate(seed_rows):
            timestamp = end_time - timedelta(minutes=(len(seed_rows) - offset - 1) * 5)
            close = float(row["close"])
            rows.append(
                {
                    "symbol": profile.symbol,
                    "timestamp": timestamp.isoformat(),
                    "open": close,
                    "high": close,
                    "low": close,
                    "close": close,
                    "volume": int(row["volume"]),
                    "amount": float(row["amount"]),
                }
            )
        return rows

    def _build_fundamental_row(
        self,
        profile: InstrumentProfile,
        daily_rows: list[dict[str, Any]],
        daily_source: str,
    ) -> dict[str, Any]:
        latest = daily_rows[-1]
        quality_note = "基于日线估值和市值字段生成的轻量基本面快照。"
        if profile.market == "CN":
            quality_note = "已接入A股日线估值，继续叠加财务指标。"
        return {
            "symbol": profile.symbol,
            "market": profile.market,
            "updated_at": latest["timestamp"],
            "pe_ttm": latest["pe"],
            "pb": latest["pb"],
            "revenue_growth_pct": None,
            "gross_margin_pct": None,
            "debt_to_equity": None,
            "total_market_value_million": latest["total_market_value_million"],
            "currency": profile.currency,
            "quality_note": quality_note,
            "source": daily_source,
        }

    def _merge_cn_financials(self, profile: InstrumentProfile, row: dict[str, Any]) -> dict[str, Any]:
        try:
            daily_basic = self.pro.daily_basic(
                ts_code=profile.vendor_symbol,
                fields="ts_code,trade_date,pe_ttm,pb,total_mv",
            )
            if not daily_basic.empty:
                latest = daily_basic.sort_values(by="trade_date", ascending=True).iloc[-1]
                row["pe_ttm"] = self._safe_float(latest.get("pe_ttm"))
                row["pb"] = self._safe_float(latest.get("pb"))
                row["total_market_value_million"] = self._normalize_market_value("CN", self._safe_float(latest.get("total_mv")))
        except Exception:
            pass

        try:
            fina = self.pro.fina_indicator(
                ts_code=profile.vendor_symbol,
                fields="ts_code,ann_date,end_date,q_sales_yoy,grossprofit_margin,debt_to_eqt,roe_dt",
            )
            if not fina.empty:
                latest = fina.sort_values(by="end_date", ascending=True).iloc[-1]
                row["revenue_growth_pct"] = self._safe_float(latest.get("q_sales_yoy"))
                row["gross_margin_pct"] = self._safe_float(latest.get("grossprofit_margin"))
                row["debt_to_equity"] = self._safe_float(latest.get("debt_to_eqt"))
                row["quality_note"] = f"行情、估值和财务指标已齐，最新财报期 {latest.get('end_date')}。"
        except Exception:
            row["quality_note"] = "已接入A股行情和估值，财务指标本轮刷新未成功。"
        return row

    def _merge_hk_financials(
        self,
        profile: InstrumentProfile,
        row: dict[str, Any],
        market_notes: dict[str, set[str]],
    ) -> dict[str, Any]:
        try:
            fina = self.pro.hk_fina_indicator(
                ts_code=profile.vendor_symbol,
                fields="ts_code,end_date,operate_income_yoy,gross_profit_ratio,debt_asset_ratio,pe_ttm,pb_ttm,total_market_cap,currency",
            )
            if not fina.empty:
                latest = fina.sort_values(by="end_date", ascending=True).iloc[-1]
                row["pe_ttm"] = self._safe_float(latest.get("pe_ttm")) or row["pe_ttm"]
                row["pb"] = self._safe_float(latest.get("pb_ttm")) or row["pb"]
                row["revenue_growth_pct"] = self._safe_float(latest.get("operate_income_yoy"))
                row["gross_margin_pct"] = self._safe_float(latest.get("gross_profit_ratio"))
                row["debt_to_equity"] = self._safe_float(latest.get("debt_asset_ratio"))
                row["total_market_value_million"] = self._normalize_market_value("HK", self._safe_float(latest.get("total_market_cap"))) or row["total_market_value_million"]
                row["currency"] = str(latest.get("currency") or profile.currency)
                row["quality_note"] = f"港股财务指标权限可用，最新财报期 {latest.get('end_date')}。"
                return row
        except Exception:
            market_notes["HK"].add("港股深度财务指标权限未开通，基本面降级到日线估值代理。")

        row["quality_note"] = "港股基本面使用日线估值/市值代理，深度财务指标权限未开通。"
        return row

    def _merge_us_financials(
        self,
        profile: InstrumentProfile,
        row: dict[str, Any],
        market_notes: dict[str, set[str]],
    ) -> dict[str, Any]:
        try:
            fina = self.pro.us_fina_indicator(
                ts_code=profile.vendor_symbol,
                fields="ts_code,end_date,operate_income_yoy,roe,debt_ratio,basic_eps,currency",
            )
            if not fina.empty:
                latest = fina.sort_values(by="end_date", ascending=True).iloc[-1]
                row["revenue_growth_pct"] = self._safe_float(latest.get("operate_income_yoy"))
                row["debt_to_equity"] = self._safe_float(latest.get("debt_ratio"))
                row["currency"] = str(latest.get("currency") or profile.currency)
                row["quality_note"] = f"美股财务指标权限可用，最新财报期 {latest.get('end_date')}。"
                return row
        except Exception:
            market_notes["US"].add("美股深度财务指标权限未开通，基本面降级到日线估值代理。")

        row["quality_note"] = "美股基本面使用日线估值/市值代理，深度财务指标权限未开通。"
        return row

    def _normalize_amount(self, market: str, value: float | None) -> float:
        if value is None:
            return 0.0
        if market == "CN" and value < 10_000:
            return round(value * 1_000, 2)
        if market == "CN":
            return round(value, 2)
        if market in {"HK", "US"} and value < 10_000:
            return round(value * 1_000_000, 2)
        return round(value, 2)

    def _normalize_market_value(self, market: str, value: float | None) -> float | None:
        if value is None:
            return None
        if market == "CN":
            return round(value / 100, 2)
        if value > 1_000_000:
            return round(value / 1_000_000, 2)
        return round(value, 2)

    @staticmethod
    def _safe_float(value: object) -> float | None:
        if value is None or value == "":
            return None
        if pd.isna(value):
            return None
        return float(value)

