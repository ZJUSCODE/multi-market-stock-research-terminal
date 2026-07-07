from __future__ import annotations

import argparse
from pprint import pprint
from pathlib import Path
import sys

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.adapters.base import FallbackTerminalDataProvider, TerminalDataProvider
from app.adapters.mock import MockTerminalDataProvider
from app.adapters.tushare_live import TushareLiveProvider
from app.config import WorkerSettings, get_settings
from app.pipelines import PipelineRunner
from app.scheduler import build_job_plan, build_scheduler


def build_provider(settings: WorkerSettings, source_override: str | None = None) -> TerminalDataProvider:
    requested = (source_override or settings.source_mode).lower()
    if requested == "mock":
        return MockTerminalDataProvider(settings)
    if requested == "live":
        return TushareLiveProvider(settings)
    if settings.tushare_token:
        return FallbackTerminalDataProvider(
            primary=TushareLiveProvider(settings),
            fallback=MockTerminalDataProvider(settings),
            primary_name="tushare",
            fallback_name="mock",
        )
    return MockTerminalDataProvider(settings)


def build_runner(source_override: str | None = None) -> PipelineRunner:
    settings = get_settings()
    return PipelineRunner(settings=settings, provider=build_provider(settings, source_override=source_override))


def main() -> None:
    parser = argparse.ArgumentParser(description="多市场股票终端 worker")
    parser.add_argument("--run-once", action="store_true", help="立即执行一轮刷新")
    parser.add_argument("--source", choices=("auto", "live", "mock"), default=None, help="覆盖数据源模式")
    args = parser.parse_args()
    runner = build_runner(source_override=args.source)

    if args.run_once:
        snapshots = [
            runner.refresh_market_data(),
            runner.refresh_fundamentals(),
            runner.generate_signal_snapshot(),
        ]
        pprint([snapshot.__dict__ for snapshot in snapshots])
        return

    print("计划任务：")
    for job in build_job_plan():
        print(f"- {job.job_id}: {job.description} ({job.cron_minute})")
    scheduler = build_scheduler(runner)
    scheduler.start()


if __name__ == "__main__":
    main()
