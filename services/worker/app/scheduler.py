from __future__ import annotations

from dataclasses import dataclass

from apscheduler.schedulers.blocking import BlockingScheduler

from app.pipelines import PipelineRunner


@dataclass(frozen=True)
class JobPlan:
    job_id: str
    cron_minute: str
    description: str


def build_job_plan() -> list[JobPlan]:
    return [
        JobPlan("market-refresh", "*/5", "每5分钟刷新行情、分钟线和标的快照"),
        JobPlan("fundamental-refresh", "15", "每日刷新基本面与估值快照"),
        JobPlan("signal-snapshot", "1-59/5", "行情刷新后生成统一终端快照"),
    ]


def build_scheduler(runner: PipelineRunner) -> BlockingScheduler:
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(runner.refresh_market_data, "cron", minute="*/5", id="market-refresh")
    scheduler.add_job(runner.refresh_fundamentals, "cron", hour=0, minute=15, id="fundamental-refresh")
    scheduler.add_job(runner.generate_signal_snapshot, "cron", minute="1-59/5", id="signal-snapshot")
    return scheduler

