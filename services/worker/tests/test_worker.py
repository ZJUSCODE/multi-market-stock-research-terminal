from __future__ import annotations

import json
from pathlib import Path

from app.adapters.base import FallbackTerminalDataProvider, TerminalDataProvider
from app.adapters.mock import MockTerminalDataProvider
from app.config import WorkerSettings
from app.pipelines import PipelineRunner
from app.scheduler import build_job_plan


def test_job_plan_has_expected_core_jobs() -> None:
    job_ids = {job.job_id for job in build_job_plan()}
    assert {"market-refresh", "fundamental-refresh", "signal-snapshot"} <= job_ids


def test_pipeline_runner_writes_standardized_outputs(tmp_path: Path) -> None:
    settings = build_settings(tmp_path)
    settings.runtime_root.mkdir(parents=True, exist_ok=True)
    settings.parquet_root.mkdir(parents=True, exist_ok=True)
    settings.duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    runner = PipelineRunner(settings=settings, provider=MockTerminalDataProvider(settings))

    market_snapshot = runner.refresh_market_data()
    fundamental_snapshot = runner.refresh_fundamentals()
    signal_snapshot = runner.generate_signal_snapshot()

    assert market_snapshot.records_written == 9
    assert market_snapshot.target_path.exists()
    assert fundamental_snapshot.records_written == 9
    assert signal_snapshot.target_path.exists()

    payload = json.loads(settings.snapshot_path.read_text(encoding="utf-8"))
    assert payload["source"]["provider"] == "mock"
    assert len(payload["universe"]) == 9
    assert len(payload["signals"]) == 9
    assert all("quality_note" in item["fundamentals"] for item in payload["instruments"])


def test_fallback_provider_uses_mock_when_primary_fails(tmp_path: Path) -> None:
    settings = build_settings(tmp_path)
    fallback = MockTerminalDataProvider(settings)
    provider = FallbackTerminalDataProvider(
        primary=FailingProvider(),
        fallback=fallback,
        primary_name="live",
        fallback_name="mock",
    )

    bundle = provider.collect()

    assert bundle.provider_name == "mock"
    assert len(bundle.universe) == 9


def build_settings(tmp_path: Path) -> WorkerSettings:
    return WorkerSettings(
        storage_root=tmp_path,
        runtime_root=tmp_path / "runtime",
        duckdb_path=tmp_path / "duckdb" / "research.duckdb",
        parquet_root=tmp_path / "parquet",
        snapshot_path=tmp_path / "runtime" / "terminal_snapshot.json",
        api_base_url="http://localhost:8000/api/v1",
        refresh_interval_minutes=5,
        tushare_token=None,
        source_mode="mock",
        cn_universe_limit=3,
        hk_universe_limit=3,
        us_universe_limit=3,
        intraday_history_bars=24,
        daily_history_days=20,
    )


class FailingProvider(TerminalDataProvider):
    def collect(self):
        raise RuntimeError("boom")
