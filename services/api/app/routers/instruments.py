from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.domain.repository import TerminalRepository, get_repository
from app.schemas import InstrumentDetail

router = APIRouter(tags=["instruments"])


@router.get("/instruments/{symbol}", response_model=InstrumentDetail)
def get_instrument(symbol: str, repository: TerminalRepository = Depends(get_repository)) -> InstrumentDetail:
    try:
        return repository.get_instrument_detail(symbol)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Instrument not found") from exc

