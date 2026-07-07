from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.domain.repository import TerminalRepository, get_repository
from app.schemas import UniverseResponse

router = APIRouter(tags=["universe"])


@router.get("/universe", response_model=UniverseResponse)
def get_universe(
    market: str | None = Query(default=None),
    kind: str | None = Query(default=None),
    query: str | None = Query(default=None),
    repository: TerminalRepository = Depends(get_repository),
) -> UniverseResponse:
    return UniverseResponse(
        generated_at=repository.get_snapshot_generated_at(),
        instruments=repository.list_universe(market=market, kind=kind, query=query),
    )
