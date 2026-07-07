from __future__ import annotations

from fastapi import APIRouter, Depends

from app.domain.repository import TerminalRepository, get_repository
from app.schemas import MarketStatusResponse

router = APIRouter(tags=["markets"])


@router.get("/markets/status", response_model=MarketStatusResponse)
def get_market_statuses(repository: TerminalRepository = Depends(get_repository)) -> MarketStatusResponse:
    return MarketStatusResponse(generated_at=repository.get_snapshot_generated_at(), statuses=repository.list_market_statuses())
