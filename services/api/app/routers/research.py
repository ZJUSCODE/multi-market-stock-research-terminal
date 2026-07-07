from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.domain.repository import TerminalRepository, get_repository
from app.schemas import ResearchOverview

router = APIRouter(tags=["research"])


@router.get("/research/overview", response_model=ResearchOverview)
def get_research(
    market: str | None = Query(default=None),
    repository: TerminalRepository = Depends(get_repository),
) -> ResearchOverview:
    return repository.get_research_overview(market=market)

