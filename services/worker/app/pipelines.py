from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from app.adapters.base import DataBundle, TerminalDataProvider
from app.config import WorkerSettings
from app.snapshot_builder import build_terminal_snapshot


@dataclass
class PipelineSnapshot:
    task: str
    completed_at: datetime
    records_written: int
    target_path: Path


class PipelineRunner:
    def __init__(self, settings: WorkerSettings, provider: TerminalDataProvider) -> None:
        self.settings = settings
        self.provider = provider
        self._bundle: DataBundle | None = None
        self._bundle_expires_at: datetime | None = None

    def refresh_market_data(self) -> PipelineSnapshot:
        bundle = self._get_bundle()
        target = self.settings.parquet_root / "market_data.parquet"
        rows = bundle.universe
        _write_parquet(target, rows)
        _write_parquet(self.settings.parquet_root / "daily_bars.parquet", bundle.daily_bars)
        _write_parquet(self.settings.parquet_root / "intraday_bars.parquet", bundle.intraday_bars)
        return PipelineSnapshot("refresh_market_data", datetime.now(UTC), len(rows), target)

    def refresh_fundamentals(self) -> PipelineSnapshot:
        bundle = self._get_bundle()
        target = self.settings.parquet_root / "fundamentals.parquet"
        rows = bundle.fundamentals
        _write_parquet(target, rows)
        return PipelineSnapshot("refresh_fundamentals", datetime.now(UTC), len(rows), target)

    def generate_signal_snapshot(self) -> PipelineSnapshot:
        bundle = self._get_bundle()
        snapshot = build_terminal_snapshot(bundle)
        target = self.settings.snapshot_path
        target.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        signals = snapshot["signals"]
        _write_parquet(self.settings.parquet_root / "signals.parquet", signals)
        return PipelineSnapshot("generate_signal_snapshot", datetime.now(UTC), len(signals), target)

    def _get_bundle(self) -> DataBundle:
        now = datetime.now(UTC)
        if self._bundle is not None and self._bundle_expires_at is not None and now < self._bundle_expires_at:
            return self._bundle
        bundle = self.provider.collect()
        self._bundle = bundle
        self._bundle_expires_at = now + timedelta(seconds=30)
        return bundle


def _write_parquet(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_parquet(path, index=False)
