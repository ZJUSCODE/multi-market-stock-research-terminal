from __future__ import annotations

import json
import threading
import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from app.config import get_settings
from app.schemas import (
    Alert,
    AlertCreate,
    InstrumentDetail,
    PaperOrder,
    PaperOrderCreate,
    PaperPortfolio,
    PaperPosition,
    ResearchOverview,
    SignalCard,
    SignalDetail,
    UniverseInstrument,
    Watchlist,
    WatchlistCreate,
    EquityPoint,
)


class RuntimeTable:
    def __init__(self, path: Path, seed_rows: list[dict[str, Any]]) -> None:
        self.path = path
        self.seed_rows = seed_rows
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write_rows(seed_rows)

    def _write_rows(self, rows: list[dict[str, Any]]) -> None:
        self.path.write_text(json.dumps(rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    def read_rows(self) -> list[dict[str, Any]]:
        with self._lock:
            return json.loads(self.path.read_text(encoding="utf-8"))

    def append_row(self, row: dict[str, Any]) -> list[dict[str, Any]]:
        with self._lock:
            rows = json.loads(self.path.read_text(encoding="utf-8"))
            rows.append(row)
            self._write_rows(rows)
            return rows


class SnapshotStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._mtime_ns: int | None = None
        self._payload: dict[str, Any] | None = None

    def read(self) -> dict[str, Any]:
        with self._lock:
            if not self.path.exists():
                raise FileNotFoundError(f"Snapshot not found: {self.path}")
            stat = self.path.stat()
            if self._payload is None or self._mtime_ns != stat.st_mtime_ns:
                self._payload = json.loads(self.path.read_text(encoding="utf-8"))
                self._mtime_ns = stat.st_mtime_ns
            return self._payload


def _utc_now() -> datetime:
    return datetime.now(UTC)


class TerminalRepository:
    def __init__(self) -> None:
        settings = get_settings()
        self.snapshot_store = SnapshotStore(settings.snapshot_path)
        self.watchlist_table = RuntimeTable(settings.runtime_root / "watchlists.json", _seed_watchlists())
        self.alert_table = RuntimeTable(settings.runtime_root / "alerts.json", _seed_alerts())
        self.order_table = RuntimeTable(settings.runtime_root / "paper_orders.json", _seed_orders())
        self.watchlist_adapter = TypeAdapter(list[Watchlist])
        self.alert_adapter = TypeAdapter(list[Alert])
        self.order_adapter = TypeAdapter(list[PaperOrder])
        self.universe_adapter = TypeAdapter(list[UniverseInstrument])
        self.signal_card_adapter = TypeAdapter(list[SignalCard])
        self.signal_detail_adapter = TypeAdapter(list[SignalDetail])
        self.instrument_detail_adapter = TypeAdapter(list[InstrumentDetail])
        self.research_adapter = TypeAdapter(ResearchOverview)

    def get_snapshot_generated_at(self) -> datetime:
        return datetime.fromisoformat(self._snapshot()["generated_at"])

    def list_market_statuses(self) -> list[dict[str, Any]]:
        return list(self._snapshot().get("market_statuses", []))

    def list_universe(
        self,
        market: str | None = None,
        kind: str | None = None,
        query: str | None = None,
    ) -> list[UniverseInstrument]:
        watchlisted_symbols = {symbol for watchlist in self.list_watchlists() for symbol in watchlist.symbols}
        search_query = _normalize_search_text(query)
        rows = []
        for row in self._snapshot().get("universe", []):
            symbol = _normalize_symbol(str(row["symbol"]))
            if market and row["market"] != market:
                continue
            if kind and row["kind"] != kind:
                continue
            if search_query and not _matches_instrument_query(row, symbol, search_query):
                continue
            rows.append({**row, "symbol": symbol, "watchlisted": symbol in watchlisted_symbols})
        return self.universe_adapter.validate_python(rows)

    def list_signals(
        self,
        market: str | None = None,
        symbol: str | None = None,
        horizon: str | None = None,
        action: str | None = None,
        risk_level: str | None = None,
    ) -> list[SignalCard]:
        target_symbol = _normalize_symbol(symbol) if symbol else None
        watchlisted_symbols = {sym for watchlist in self.list_watchlists() for sym in watchlist.symbols}
        rows = []
        for row in self._snapshot().get("signals", []):
            normalized_symbol = _normalize_symbol(str(row["symbol"]))
            if market and row["market"] != market:
                continue
            if target_symbol and normalized_symbol != target_symbol:
                continue
            if horizon and row["horizon"] != horizon:
                continue
            if action and row["action"] != action:
                continue
            if risk_level and row["risk_level"] != risk_level:
                continue
            rows.append({**row, "symbol": normalized_symbol, "watchlisted": normalized_symbol in watchlisted_symbols})
        cards = self.signal_card_adapter.validate_python(rows)
        return sorted(cards, key=lambda item: (item.confidence, abs(item.expected_move_bp)), reverse=True)

    def get_signal_detail(self, signal_id: str) -> SignalDetail:
        watchlisted_symbols = {symbol for watchlist in self.list_watchlists() for symbol in watchlist.symbols}
        for row in self._snapshot().get("signal_details", []):
            if row["id"] != signal_id:
                continue
            normalized_symbol = _normalize_symbol(str(row["symbol"]))
            payload = {
                **row,
                "symbol": normalized_symbol,
                "watchlisted": normalized_symbol in watchlisted_symbols,
                "active_alerts": sum(1 for alert in self.list_alerts() if alert.symbol == normalized_symbol and alert.enabled),
            }
            return SignalDetail.model_validate(payload)
        raise KeyError(signal_id)

    def get_instrument_detail(self, symbol: str) -> InstrumentDetail:
        target_symbol = _normalize_symbol(symbol)
        for row in self._snapshot().get("instruments", []):
            if _normalize_symbol(str(row["symbol"])) != target_symbol:
                continue
            payload = {
                **row,
                "symbol": target_symbol,
                "related_signals": [card.model_dump(mode="json") for card in self.list_signals(symbol=target_symbol)],
            }
            return InstrumentDetail.model_validate(payload)
        raise KeyError(symbol)

    def get_research_overview(self, market: str | None = None) -> ResearchOverview:
        payload = dict(self._snapshot().get("research_overview", {}))
        if not payload:
            raise FileNotFoundError("Research overview missing from snapshot.")
        if market:
            payload["strategy_slices"] = [item for item in payload.get("strategy_slices", []) if item["market"] == market]
        return self.research_adapter.validate_python(payload)

    def list_watchlists(self) -> list[Watchlist]:
        return self.watchlist_adapter.validate_python(self.watchlist_table.read_rows())

    def create_watchlist(self, payload: WatchlistCreate) -> Watchlist:
        now = _utc_now()
        watchlist = Watchlist(
            id=f"wl-{uuid.uuid4().hex[:8]}",
            name=payload.name,
            note=payload.note,
            symbols=[_normalize_symbol(symbol) for symbol in payload.symbols],
            created_at=now,
            updated_at=now,
        )
        self.watchlist_table.append_row(watchlist.model_dump(mode="json"))
        return watchlist

    def list_alerts(self) -> list[Alert]:
        return self.alert_adapter.validate_python(self.alert_table.read_rows())

    def create_alert(self, payload: AlertCreate) -> Alert:
        instrument = self._instrument_payload(_normalize_symbol(payload.symbol))
        alert = Alert(
            id=f"alert-{uuid.uuid4().hex[:8]}",
            symbol=instrument["symbol"],
            market=instrument["market"],
            rule_type=payload.rule_type,
            threshold=payload.threshold,
            created_at=_utc_now(),
        )
        self.alert_table.append_row(alert.model_dump(mode="json"))
        return alert

    def list_orders(self) -> list[PaperOrder]:
        return sorted(self.order_adapter.validate_python(self.order_table.read_rows()), key=lambda order: order.filled_at, reverse=True)

    def create_paper_order(self, payload: PaperOrderCreate) -> PaperOrder:
        instrument = self._instrument_payload(_normalize_symbol(payload.symbol))
        now = _utc_now()
        slip_bp = {"high": 3, "core": 5, "watch": 8}.get(instrument["liquidity_tier"], 5)
        direction = 1 if payload.side == "buy" else -1
        fill_price = round(float(instrument["last_price"]) * (1 + direction * slip_bp / 10_000), 2)
        fees = round(max(12.0, payload.quantity * fill_price * 0.0002), 2)
        filled_at = (now + timedelta(minutes=(5 - now.minute % 5) % 5 or 5)).replace(second=0, microsecond=0)
        order = PaperOrder(
            id=f"po-{uuid.uuid4().hex[:8]}",
            symbol=instrument["symbol"],
            market=instrument["market"],
            side=payload.side,
            quantity=payload.quantity,
            submitted_at=now,
            filled_at=filled_at,
            fill_price=fill_price,
            slip_bp=slip_bp,
            fees=fees,
            note=payload.note,
        )
        self.order_table.append_row(order.model_dump(mode="json"))
        return order

    def get_paper_portfolio(self) -> PaperPortfolio:
        starting_cash = 1_000_000.0
        orders = self.list_orders()
        position_state: dict[str, dict[str, float | int | str]] = {}
        instrument_map = self._instrument_price_map()
        cash = starting_cash
        wins = 0
        closed = 0

        for order in sorted(orders, key=lambda item: item.filled_at):
            sign = 1 if order.side == "buy" else -1
            cash -= sign * order.quantity * order.fill_price
            cash -= order.fees
            state = position_state.setdefault(
                order.symbol,
                {
                    "symbol": order.symbol,
                    "market": order.market,
                    "quantity": 0,
                    "average_cost": 0.0,
                },
            )
            quantity = int(state["quantity"])
            average_cost = float(state["average_cost"])
            if order.side == "buy":
                new_quantity = quantity + order.quantity
                total_cost = average_cost * quantity + order.fill_price * order.quantity
                state["quantity"] = new_quantity
                state["average_cost"] = total_cost / new_quantity if new_quantity else 0.0
            else:
                sell_size = min(quantity, order.quantity)
                if sell_size > 0:
                    closed += 1
                    if order.fill_price > average_cost:
                        wins += 1
                state["quantity"] = max(quantity - order.quantity, 0)

        positions: list[PaperPosition] = []
        market_value = 0.0
        for symbol, state in position_state.items():
            quantity = int(state["quantity"])
            if quantity == 0:
                continue
            average_cost = float(state["average_cost"])
            mark_price = float(instrument_map.get(symbol, {}).get("last_price") or average_cost)
            unrealized = round((mark_price - average_cost) * quantity, 2)
            market_value += mark_price * quantity
            positions.append(
                PaperPosition(
                    symbol=symbol,
                    market=state["market"],
                    quantity=quantity,
                    average_cost=round(average_cost, 2),
                    mark_price=round(mark_price, 2),
                    unrealized_pnl=unrealized,
                    unrealized_pnl_pct=round((mark_price - average_cost) / average_cost * 100, 2) if average_cost else 0.0,
                )
            )

        total_equity = round(cash + market_value, 2)
        curve = _build_portfolio_curve(orders)
        return PaperPortfolio(
            cash=round(cash, 2),
            market_value=round(market_value, 2),
            total_equity=total_equity,
            total_return_pct=round((total_equity - starting_cash) / starting_cash * 100, 2),
            win_rate=round((wins / closed) if closed else 0.0, 2),
            positions=sorted(positions, key=lambda item: abs(item.unrealized_pnl), reverse=True),
            orders=orders,
            equity_curve=curve,
        )

    def _snapshot(self) -> dict[str, Any]:
        return self.snapshot_store.read()

    def _instrument_payload(self, symbol: str) -> dict[str, Any]:
        universe_payload: dict[str, Any] | None = None
        for item in self._snapshot().get("universe", []):
            if _normalize_symbol(str(item["symbol"])) == symbol:
                universe_payload = dict(item)
                break
        if universe_payload is None:
            raise KeyError(symbol)
        for detail in self._snapshot().get("instruments", []):
            if _normalize_symbol(str(detail["symbol"])) == symbol:
                return {
                    **universe_payload,
                    "symbol": symbol,
                    "last_price": detail.get("last_price"),
                    "price_change_pct": detail.get("price_change_pct"),
                    "paper_position_hint": detail.get("paper_position_hint"),
                }
        if "last_price" in universe_payload:
            universe_payload["symbol"] = symbol
            return universe_payload
        raise KeyError(symbol)

    def _instrument_price_map(self) -> dict[str, dict[str, Any]]:
        price_map: dict[str, dict[str, Any]] = {}
        for detail in self._snapshot().get("instruments", []):
            symbol = _normalize_symbol(str(detail["symbol"]))
            price_map[symbol] = {
                "last_price": detail.get("last_price"),
                "price_change_pct": detail.get("price_change_pct"),
            }
        return price_map


def _seed_watchlists() -> list[dict[str, Any]]:
    now = _utc_now().isoformat()
    return [
        {
            "id": "wl-core",
            "name": "核心跟踪",
            "note": "三市主要观察池",
            "symbols": ["AAPL", "0700.HK", "300750.SZ", "600519.SH"],
            "created_at": now,
            "updated_at": now,
        }
    ]


def _seed_alerts() -> list[dict[str, Any]]:
    now = _utc_now().isoformat()
    return [
        {
            "id": "alert-aapl-signal",
            "symbol": "AAPL",
            "market": "US",
            "rule_type": "signal_change",
            "threshold": "升级到 strong_buy 或降级到 hold",
            "enabled": True,
            "created_at": now,
            "last_triggered_at": None,
        },
        {
            "id": "alert-catl-risk",
            "symbol": "300750.SZ",
            "market": "CN",
            "rule_type": "risk_escalation",
            "threshold": "risk_level 升级到 blocked",
            "enabled": True,
            "created_at": now,
            "last_triggered_at": None,
        },
    ]


def _seed_orders() -> list[dict[str, Any]]:
    now = _utc_now()
    rows = []
    base_rows = [
        {"id": "po-aapl-1", "symbol": "AAPL", "market": "US", "side": "buy", "quantity": 200, "fill_price": 208.42, "slip_bp": 3, "fees": 12.0, "note": "趋势试仓"},
        {"id": "po-0700-1", "symbol": "0700.HK", "market": "HK", "side": "buy", "quantity": 500, "fill_price": 391.50, "slip_bp": 4, "fees": 46.0, "note": "午后跟随"},
        {"id": "po-catl-1", "symbol": "300750.SZ", "market": "CN", "side": "buy", "quantity": 600, "fill_price": 205.30, "slip_bp": 3, "fees": 24.0, "note": "成长风格验证"},
    ]
    for index, row in enumerate(base_rows):
        rows.append(
            {
                **row,
                "submitted_at": (now - timedelta(days=4 - index, minutes=10)).isoformat(),
                "filled_at": (now - timedelta(days=4 - index, minutes=5)).isoformat(),
                "status": "accepted",
            }
        )
    return rows


def _build_portfolio_curve(orders: list[PaperOrder]) -> list[EquityPoint]:
    if not orders:
        now = _utc_now()
        return [EquityPoint(timestamp=now - timedelta(days=offset), equity=1_000_000.0) for offset in range(10, -1, -1)]

    earliest = min(order.filled_at for order in orders)
    curve = []
    equity = 990_000.0
    for offset in range(11):
        point_time = earliest + timedelta(days=offset)
        delta = sum((1 if order.side == "buy" else -1) * order.quantity * order.slip_bp for order in orders if order.filled_at <= point_time)
        equity = 1_000_000.0 + delta * 0.8 + offset * 1_250
        curve.append(EquityPoint(timestamp=point_time, equity=round(equity, 2)))
    return curve


def _normalize_symbol(symbol: str) -> str:
    clean = symbol.strip().upper()
    if clean.endswith(".HK"):
        code, suffix = clean.split(".", maxsplit=1)
        return f"{int(code):04d}.{suffix}"
    return clean


def _normalize_search_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip().casefold()


def _matches_instrument_query(row: dict[str, Any], symbol: str, query: str) -> bool:
    fields = [
        symbol,
        row.get("name", ""),
        row.get("sector", ""),
        row.get("description", ""),
        *row.get("tags", []),
    ]
    return any(query in _normalize_search_text(field) for field in fields)


@lru_cache(maxsize=1)
def get_repository() -> TerminalRepository:
    return TerminalRepository()
