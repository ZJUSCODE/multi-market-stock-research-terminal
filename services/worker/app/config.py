from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values, load_dotenv


@dataclass(frozen=True)
class WorkerSettings:
    storage_root: Path
    runtime_root: Path
    duckdb_path: Path
    parquet_root: Path
    snapshot_path: Path
    api_base_url: str
    refresh_interval_minutes: int
    tushare_token: str | None
    source_mode: str
    cn_universe_limit: int
    hk_universe_limit: int
    us_universe_limit: int
    intraday_history_bars: int
    daily_history_days: int


def get_settings() -> WorkerSettings:
    repo_root = Path(__file__).resolve().parents[3]
    load_dotenv(repo_root / ".env", override=False)
    load_dotenv(repo_root / ".env.example", override=False)
    storage_root = Path(os.getenv("APP_STORAGE_ROOT", repo_root / "storage"))
    runtime_root = storage_root / "runtime"
    duckdb_root = storage_root / "duckdb"
    parquet_root = storage_root / "parquet"
    runtime_root.mkdir(parents=True, exist_ok=True)
    duckdb_root.mkdir(parents=True, exist_ok=True)
    parquet_root.mkdir(parents=True, exist_ok=True)
    tushare_token = (
        _clean_token(os.getenv("TUSHARE_TOKEN"))
        or _clean_token(_read_legacy_token(repo_root / ".env"))
        or _clean_token(_read_legacy_token(repo_root / ".env.example"))
    )
    return WorkerSettings(
        storage_root=storage_root,
        runtime_root=runtime_root,
        duckdb_path=duckdb_root / "research.duckdb",
        parquet_root=parquet_root,
        snapshot_path=runtime_root / "terminal_snapshot.json",
        api_base_url=os.getenv("API_BASE_URL", "http://localhost:8000/api/v1"),
        refresh_interval_minutes=int(os.getenv("WORKER_REFRESH_INTERVAL_MINUTES", "5")),
        tushare_token=tushare_token,
        source_mode=os.getenv("TERMINAL_DATA_SOURCE", "auto"),
        cn_universe_limit=int(os.getenv("CN_UNIVERSE_LIMIT", "30")),
        hk_universe_limit=int(os.getenv("HK_UNIVERSE_LIMIT", "20")),
        us_universe_limit=int(os.getenv("US_UNIVERSE_LIMIT", "20")),
        intraday_history_bars=int(os.getenv("INTRADAY_HISTORY_BARS", "24")),
        daily_history_days=int(os.getenv("DAILY_HISTORY_DAYS", "20")),
    )


def _read_legacy_token(path: Path) -> str | None:
    if not path.exists():
        return None
    values = dotenv_values(path)
    token = values.get("Tushare token")
    return str(token) if token else None


def _clean_token(token: str | None) -> str | None:
    if token is None:
        return None
    clean = token.strip()
    if not clean:
        return None
    if clean.lower() in {"your_tushare_token", "<your_tushare_token>", "replace_me"}:
        return None
    return clean
