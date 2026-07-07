from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    app_name: str
    api_prefix: str
    app_env: str
    storage_root: Path
    runtime_root: Path
    snapshot_path: Path
    cors_origins: tuple[str, ...]


def get_settings() -> Settings:
    repo_root = Path(__file__).resolve().parents[3]
    load_dotenv(repo_root / ".env", override=False)
    load_dotenv(repo_root / ".env.example", override=False)
    storage_root = Path(os.getenv("APP_STORAGE_ROOT", repo_root / "storage"))
    runtime_root = storage_root / "runtime"
    runtime_root.mkdir(parents=True, exist_ok=True)
    cors_origins = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001,http://localhost:3002,http://127.0.0.1:3002",
        ).split(",")
        if origin.strip()
    )
    return Settings(
        app_name="多市场股票预测终端 API",
        api_prefix="/api/v1",
        app_env=os.getenv("APP_ENV", "local"),
        storage_root=storage_root,
        runtime_root=runtime_root,
        snapshot_path=runtime_root / "terminal_snapshot.json",
        cors_origins=cors_origins,
    )
