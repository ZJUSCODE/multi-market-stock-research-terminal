from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.domain.repository import TerminalRepository, get_repository
from app.schemas import Alert, AlertCreate

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=list[Alert])
def list_alerts(repository: TerminalRepository = Depends(get_repository)) -> list[Alert]:
    return repository.list_alerts()


@router.post("/alerts", response_model=Alert, status_code=201)
def create_alert(payload: AlertCreate, repository: TerminalRepository = Depends(get_repository)) -> Alert:
    try:
        return repository.create_alert(payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Instrument not found") from exc

