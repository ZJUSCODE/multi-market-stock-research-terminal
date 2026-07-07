from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.domain.repository import TerminalRepository, get_repository
from app.schemas import SignalCard, SignalDetail

router = APIRouter(tags=["signals"])


@router.get("/signals", response_model=list[SignalCard])
def get_signals(
    market: str | None = Query(default=None),
    symbol: str | None = Query(default=None),
    horizon: str | None = Query(default=None),
    action: str | None = Query(default=None),
    risk_level: str | None = Query(default=None),
    repository: TerminalRepository = Depends(get_repository),
) -> list[SignalCard]:
    return repository.list_signals(market=market, symbol=symbol, horizon=horizon, action=action, risk_level=risk_level)


@router.get("/signals/{signal_id}", response_model=SignalDetail)
def get_signal(signal_id: str, repository: TerminalRepository = Depends(get_repository)) -> SignalDetail:
    try:
        return repository.get_signal_detail(signal_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Signal not found") from exc

