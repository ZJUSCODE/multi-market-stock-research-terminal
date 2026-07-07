from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.domain.repository import TerminalRepository, get_repository
from app.schemas import PaperOrder, PaperOrderCreate, PaperPortfolio

router = APIRouter(tags=["paper"])


@router.get("/paper-orders", response_model=PaperPortfolio)
def get_portfolio(repository: TerminalRepository = Depends(get_repository)) -> PaperPortfolio:
    return repository.get_paper_portfolio()


@router.post("/paper-orders", response_model=PaperOrder, status_code=201)
def create_paper_order(payload: PaperOrderCreate, repository: TerminalRepository = Depends(get_repository)) -> PaperOrder:
    try:
        return repository.create_paper_order(payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Instrument not found") from exc

