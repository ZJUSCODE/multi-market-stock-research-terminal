from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def _write_snapshot(runtime_root: Path) -> None:
    snapshot = {
        "generated_at": "2026-04-17T07:20:00+00:00",
        "source": {"provider": "mock", "mode": "mock"},
        "market_statuses": [
            {
                "market": "US",
                "market_name": "美股",
                "timezone": "America/New_York",
                "phase": "regular",
                "is_trading": True,
                "last_signal_refresh_at": "2026-04-17T07:20:00+00:00",
                "next_refresh_at": "2026-04-17T07:25:00+00:00",
                "next_session_open_at": "2026-04-18T13:30:00+00:00",
                "next_session_close_at": "2026-04-17T20:00:00+00:00",
                "data_freshness_seconds": 0,
                "notes": [],
            },
            {
                "market": "HK",
                "market_name": "港股",
                "timezone": "Asia/Hong_Kong",
                "phase": "closed",
                "is_trading": False,
                "last_signal_refresh_at": "2026-04-17T07:20:00+00:00",
                "next_refresh_at": "2026-04-18T01:30:00+00:00",
                "next_session_open_at": "2026-04-18T01:30:00+00:00",
                "next_session_close_at": "2026-04-18T08:00:00+00:00",
                "data_freshness_seconds": 0,
                "notes": ["港股深度财务指标权限未开通，基本面降级到日线估值代理。"],
            },
            {
                "market": "CN",
                "market_name": "A股",
                "timezone": "Asia/Shanghai",
                "phase": "closed",
                "is_trading": False,
                "last_signal_refresh_at": "2026-04-17T07:20:00+00:00",
                "next_refresh_at": "2026-04-18T01:30:00+00:00",
                "next_session_open_at": "2026-04-18T01:30:00+00:00",
                "next_session_close_at": "2026-04-18T07:00:00+00:00",
                "data_freshness_seconds": 0,
                "notes": [],
            },
        ],
        "universe": [
            {
                "symbol": "AAPL",
                "market": "US",
                "name": "苹果",
                "kind": "stock",
                "sector": "消费电子",
                "tags": ["美股核心"],
                "liquidity_tier": "high",
                "average_turnover_million": 4200.5,
                "is_whitelisted": True,
                "is_blacklisted": False,
                "watchlisted": False,
            },
            {
                "symbol": "0700.HK",
                "market": "HK",
                "name": "腾讯控股",
                "kind": "stock",
                "sector": "互联网平台",
                "tags": ["港股核心"],
                "liquidity_tier": "high",
                "average_turnover_million": 1800.0,
                "is_whitelisted": True,
                "is_blacklisted": False,
                "watchlisted": False,
            },
            {
                "symbol": "300750.SZ",
                "market": "CN",
                "name": "宁德时代",
                "kind": "stock",
                "sector": "新能源",
                "tags": ["创业板核心"],
                "liquidity_tier": "high",
                "average_turnover_million": 2500.0,
                "is_whitelisted": True,
                "is_blacklisted": False,
                "watchlisted": False,
            },
        ],
        "signals": [
            {
                "id": "sig-aapl-60m",
                "symbol": "AAPL",
                "instrument_name": "苹果",
                "market": "US",
                "horizon": "60m",
                "action": "buy",
                "confidence": 0.73,
                "expected_move_bp": 62,
                "risk_level": "medium",
                "stop_loss_bp": 42,
                "take_profit_bp": 95,
                "price": 212.36,
                "price_change_pct": 1.28,
                "updated_at": "2026-04-17T07:20:00+00:00",
                "top_reasons": ["5日趋势", "日内强弱", "估值压力"],
                "event_summary": "价格趋势和估值代理共同支持当前方向。",
                "blockers": [],
                "watchlisted": False,
            },
            {
                "id": "sig-0700-hk-15m",
                "symbol": "0700.HK",
                "instrument_name": "腾讯控股",
                "market": "HK",
                "horizon": "15m",
                "action": "hold",
                "confidence": 0.61,
                "expected_move_bp": 28,
                "risk_level": "medium",
                "stop_loss_bp": 24,
                "take_profit_bp": 41,
                "price": 398.2,
                "price_change_pct": 0.8,
                "updated_at": "2026-04-17T07:20:00+00:00",
                "top_reasons": ["估值压力", "5日趋势", "波动约束"],
                "event_summary": "港股分钟和估值代理信号均衡。",
                "blockers": ["深度财务权限未开通。"],
                "watchlisted": False,
            },
        ],
        "signal_details": [
            {
                "id": "sig-aapl-60m",
                "symbol": "AAPL",
                "instrument_name": "苹果",
                "market": "US",
                "horizon": "60m",
                "action": "buy",
                "confidence": 0.73,
                "expected_move_bp": 62,
                "risk_level": "medium",
                "stop_loss_bp": 42,
                "take_profit_bp": 95,
                "price": 212.36,
                "price_change_pct": 1.28,
                "updated_at": "2026-04-17T07:20:00+00:00",
                "top_reasons": ["5日趋势", "日内强弱", "估值压力"],
                "event_summary": "价格趋势和估值代理共同支持当前方向。",
                "blockers": [],
                "watchlisted": False,
                "feature_contributions": [
                    {"factor": "5日趋势", "direction": "positive", "impact": 0.32, "commentary": "趋势延续。"}
                ],
                "related_news": [],
                "invalidation_conditions": ["跌破5日均值。"],
                "risk_advice": "分批执行。",
                "backtest_stats": {
                    "hit_rate": 0.66,
                    "precision_top_decile": 0.72,
                    "net_return_pct": 6.4,
                    "max_drawdown_pct": 2.6,
                },
                "active_alerts": 0,
            }
        ],
        "instruments": [
            {
                "symbol": "AAPL",
                "market": "US",
                "name": "苹果",
                "sector": "消费电子",
                "description": "测试用美股标的。",
                "tags": ["美股核心"],
                "last_price": 212.36,
                "price_change_pct": 1.28,
                "intraday_series": [
                    {"timestamp": "2026-04-17T07:15:00+00:00", "value": 211.8},
                    {"timestamp": "2026-04-17T07:20:00+00:00", "value": 212.36},
                ],
                "candle_series": [
                    {"timestamp": "2026-04-16T15:00:00+00:00", "open": 210.1, "high": 212.8, "low": 209.5, "close": 212.36, "volume": 5200000},
                    {"timestamp": "2026-04-17T15:00:00+00:00", "open": 211.4, "high": 213.1, "low": 210.8, "close": 212.36, "volume": 4800000},
                ],
                "historical_signals": [
                    {"timestamp": "2026-04-12T15:00:00+00:00", "action": "buy", "realized_move_bp": 54, "was_correct": True}
                ],
                "related_signals": [],
                "news": [],
                "fundamentals": {
                    "pe_ttm": 29.2,
                    "pb": 8.9,
                    "revenue_growth_pct": None,
                    "gross_margin_pct": None,
                    "debt_to_equity": None,
                    "total_market_value_million": 3200000.0,
                    "currency": "USD",
                    "quality_note": "美股基本面使用日线估值/市值代理。",
                },
                "paper_position_hint": "分批进出。",
            },
            {
                "symbol": "0700.HK",
                "market": "HK",
                "name": "腾讯控股",
                "sector": "互联网平台",
                "description": "测试用港股标的。",
                "tags": ["港股核心"],
                "last_price": 398.2,
                "price_change_pct": 0.8,
                "intraday_series": [
                    {"timestamp": "2026-04-17T07:15:00+00:00", "value": 397.6},
                    {"timestamp": "2026-04-17T07:20:00+00:00", "value": 398.2},
                ],
                "candle_series": [
                    {"timestamp": "2026-04-16T15:00:00+00:00", "open": 392.1, "high": 399.0, "low": 390.2, "close": 398.2, "volume": 1900000},
                    {"timestamp": "2026-04-17T15:00:00+00:00", "open": 395.4, "high": 399.4, "low": 394.7, "close": 398.2, "volume": 1860000},
                ],
                "historical_signals": [
                    {"timestamp": "2026-04-12T15:00:00+00:00", "action": "hold", "realized_move_bp": 18, "was_correct": True}
                ],
                "related_signals": [],
                "news": [],
                "fundamentals": {
                    "pe_ttm": 19.4,
                    "pb": 3.3,
                    "revenue_growth_pct": None,
                    "gross_margin_pct": None,
                    "debt_to_equity": None,
                    "total_market_value_million": 365000.0,
                    "currency": "HKD",
                    "quality_note": "港股基本面使用日线估值/市值代理。",
                },
                "paper_position_hint": "午后确认再加仓。",
            }
        ],
        "research_overview": {
            "generated_at": "2026-04-17T07:20:00+00:00",
            "strategy_slices": [
                {
                    "market": "US",
                    "horizon": "60m",
                    "hit_rate": 0.66,
                    "precision_top_decile": 0.72,
                    "net_return_pct": 6.4,
                    "max_drawdown_pct": 2.6,
                    "sample_size": 28,
                }
            ],
            "cumulative_return_curve": [
                {"timestamp": "2026-04-10T07:20:00+00:00", "equity": 1000000.0},
                {"timestamp": "2026-04-17T07:20:00+00:00", "equity": 1008200.0},
            ],
            "drawdown_curve": [
                {"timestamp": "2026-04-10T07:20:00+00:00", "value": 0.0},
                {"timestamp": "2026-04-17T07:20:00+00:00", "value": -0.2},
            ],
            "cohort_breakdown": [{"label": "高置信度", "net_return_pct": 5.8, "hit_rate": 0.73}],
        },
    }
    (runtime_root / "terminal_snapshot.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    runtime_root = tmp_path / "runtime"
    runtime_root.mkdir(parents=True, exist_ok=True)
    _write_snapshot(runtime_root)
    monkeypatch.setenv("APP_STORAGE_ROOT", str(tmp_path))

    import app.domain.repository as repository_module
    import app.main as main_module

    repository_module.get_repository.cache_clear()
    main_module = importlib.reload(main_module)
    return TestClient(main_module.app)


def test_market_statuses_cover_three_markets(client: TestClient) -> None:
    response = client.get("/api/v1/markets/status")
    assert response.status_code == 200
    payload = response.json()
    assert {item["market"] for item in payload["statuses"]} == {"US", "HK", "CN"}
    assert payload["generated_at"] == "2026-04-17T07:20:00Z"


def test_signal_cards_return_snapshot_contract(client: TestClient) -> None:
    response = client.get("/api/v1/signals", params={"market": "US"})
    assert response.status_code == 200
    cards = response.json()
    assert len(cards) == 1
    first = cards[0]
    assert {"id", "symbol", "action", "confidence", "expected_move_bp", "risk_level", "top_reasons"} <= set(first.keys())


def test_universe_supports_keyword_search(client: TestClient) -> None:
    response = client.get("/api/v1/universe", params={"query": "腾讯"})
    assert response.status_code == 200
    payload = response.json()
    assert [item["symbol"] for item in payload["instruments"]] == ["0700.HK"]


def test_create_watchlist_persists(client: TestClient) -> None:
    payload = {"name": "测试自选", "note": "回归测试", "symbols": ["AAPL", "0700.HK"]}
    create_response = client.post("/api/v1/watchlists", json=payload)
    assert create_response.status_code == 201
    list_response = client.get("/api/v1/watchlists")
    assert any(item["name"] == "测试自选" for item in list_response.json())


def test_create_paper_order_returns_fill(client: TestClient) -> None:
    payload = {"symbol": "0700.HK", "side": "buy", "quantity": 100}
    response = client.post("/api/v1/paper-orders", json=payload)
    assert response.status_code == 201
    order = response.json()
    assert order["fill_price"] > 0
    assert order["status"] == "accepted"
