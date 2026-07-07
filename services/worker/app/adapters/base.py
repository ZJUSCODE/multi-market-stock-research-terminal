from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
import logging
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class DataBundle:
    generated_at: datetime
    provider_name: str
    source_mode: str
    market_statuses: list[dict[str, Any]]
    universe: list[dict[str, Any]]
    daily_bars: list[dict[str, Any]]
    intraday_bars: list[dict[str, Any]]
    fundamentals: list[dict[str, Any]]


class TerminalDataProvider(ABC):
    @abstractmethod
    def collect(self) -> DataBundle:
        raise NotImplementedError


class FallbackTerminalDataProvider(TerminalDataProvider):
    def __init__(
        self,
        primary: TerminalDataProvider,
        fallback: TerminalDataProvider,
        primary_name: str,
        fallback_name: str,
    ) -> None:
        self.primary = primary
        self.fallback = fallback
        self.primary_name = primary_name
        self.fallback_name = fallback_name

    def collect(self) -> DataBundle:
        try:
            return self.primary.collect()
        except Exception as exc:
            logger.warning(
                "Primary provider '%s' failed and is falling back to '%s': %s",
                self.primary_name,
                self.fallback_name,
                exc,
            )
            return self.fallback.collect()
