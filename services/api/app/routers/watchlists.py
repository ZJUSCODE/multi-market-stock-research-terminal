from __future__ import annotations

from fastapi import APIRouter, Depends

from app.domain.repository import TerminalRepository, get_repository
from app.schemas import Watchlist, WatchlistCreate

router = APIRouter(tags=["watchlists"])


@router.get("/watchlists", response_model=list[Watchlist])
def list_watchlists(repository: TerminalRepository = Depends(get_repository)) -> list[Watchlist]:
    return repository.list_watchlists()


@router.post("/watchlists", response_model=Watchlist, status_code=201)
def create_watchlist(payload: WatchlistCreate, repository: TerminalRepository = Depends(get_repository)) -> Watchlist:
    return repository.create_watchlist(payload)

