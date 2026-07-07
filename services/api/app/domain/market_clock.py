from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class SessionWindow:
    start: time
    end: time
    phase: str
    is_trading: bool


MARKET_DEFS = {
    "CN": {
        "timezone": "Asia/Shanghai",
        "name": "A 股",
        "sessions": (
            SessionWindow(time(9, 30), time(11, 30), "regular", True),
            SessionWindow(time(11, 30), time(13, 0), "lunch_break", False),
            SessionWindow(time(13, 0), time(15, 0), "regular", True),
        ),
        "pre_phase": "pre_open",
        "post_phase": "closed",
    },
    "HK": {
        "timezone": "Asia/Hong_Kong",
        "name": "港股",
        "sessions": (
            SessionWindow(time(9, 30), time(12, 0), "regular", True),
            SessionWindow(time(12, 0), time(13, 0), "lunch_break", False),
            SessionWindow(time(13, 0), time(16, 0), "regular", True),
        ),
        "pre_phase": "pre_open",
        "post_phase": "closed",
    },
    "US": {
        "timezone": "America/New_York",
        "name": "美股",
        "sessions": (
            SessionWindow(time(4, 0), time(9, 30), "pre_market", False),
            SessionWindow(time(9, 30), time(16, 0), "regular", True),
            SessionWindow(time(16, 0), time(20, 0), "after_hours", False),
        ),
        "pre_phase": "closed",
        "post_phase": "closed",
    },
}


def _next_weekday(dt: datetime) -> datetime:
    cursor = dt
    while cursor.weekday() >= 5:
        cursor += timedelta(days=1)
    return cursor


def ceil_to_five_minutes(dt: datetime) -> datetime:
    delta_minutes = (5 - dt.minute % 5) % 5
    if delta_minutes == 0 and dt.second == 0 and dt.microsecond == 0:
        return dt
    dt = dt + timedelta(minutes=delta_minutes)
    return dt.replace(second=0, microsecond=0)


def resolve_market_status(market: str, now_utc: datetime | None = None) -> dict[str, object]:
    now_utc = now_utc or datetime.now(UTC)
    market_def = MARKET_DEFS[market]
    zone = ZoneInfo(market_def["timezone"])
    local_now = now_utc.astimezone(zone)
    date = local_now.date()
    weekday_open = local_now.weekday() < 5

    phase = "closed"
    is_trading = False
    next_open = None
    next_close = None
    notes: list[str] = []

    if weekday_open:
        for session in market_def["sessions"]:
            start_dt = datetime.combine(date, session.start, tzinfo=zone)
            end_dt = datetime.combine(date, session.end, tzinfo=zone)
            if start_dt <= local_now < end_dt:
                phase = session.phase
                is_trading = session.is_trading
                next_close = end_dt.astimezone(UTC)
                if session.phase == "lunch_break":
                    notes.append("午休期间不生成新信号")
                break
            if local_now < start_dt and next_open is None:
                phase = market_def["pre_phase"]
                next_open = start_dt.astimezone(UTC)
                break
        else:
            phase = market_def["post_phase"]
    else:
        notes.append("非交易日仅保留历史查询")

    if next_open is None:
        cursor = local_now
        if weekday_open:
            for session in market_def["sessions"]:
                start_dt = datetime.combine(date, session.start, tzinfo=zone)
                if local_now < start_dt:
                    next_open = start_dt.astimezone(UTC)
                    break
        if next_open is None:
            next_day = _next_weekday((local_now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0))
            first_session = market_def["sessions"][0]
            next_open = datetime.combine(next_day.date(), first_session.start, tzinfo=zone).astimezone(UTC)

    if next_close is None:
        if is_trading:
            next_close = ceil_to_five_minutes(local_now).astimezone(UTC)
        else:
            next_close = next_open

    if is_trading:
        next_refresh = ceil_to_five_minutes(local_now + timedelta(seconds=1)).astimezone(UTC)
        last_refresh = (next_refresh - timedelta(minutes=5)).astimezone(UTC)
    else:
        next_refresh = next_open
        last_refresh = now_utc - timedelta(minutes=15)

    freshness = int((now_utc - last_refresh).total_seconds())

    if phase in {"after_hours", "pre_market"}:
        notes.append("信号阈值自动收紧")
    if phase == "regular":
        notes.append("5 分钟 bar 收盘后 60 秒内更新")

    return {
        "market": market,
        "market_name": market_def["name"],
        "timezone": market_def["timezone"],
        "phase": phase,
        "is_trading": is_trading,
        "next_session_open_at": next_open,
        "next_session_close_at": next_close,
        "next_refresh_at": next_refresh,
        "last_signal_refresh_at": last_refresh,
        "data_freshness_seconds": max(freshness, 0),
        "notes": notes,
    }

