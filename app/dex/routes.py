"""API de objetivos Dex y resumen de progreso."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from . import service

router = APIRouter()


@router.get("/api/overview")
def overview():
    """Exponer contadores de Dex, Bank y cacerías en el formato actual."""
    return service.overview()


@router.get("/api/goals")
def list_goals(kind: Literal["shiny", "normal"] = "shiny", search: str = "",
               status: Literal["all", "missing", "done", "locked", "ot_exception", "pending_evolution"] = "all",
               sort: Literal["dex", "name"] = "dex",
               offset: int = Query(0, ge=0), limit: int = Query(72, ge=1, le=250)):
    """Exponer una página de objetivos con filtros y orden validados."""
    return service.list_goals(kind, search, status, sort, offset, limit)


class GoalPatch(BaseModel):
    target: int | None = Field(None, ge=1, le=999)
    in_home: int | None = Field(None, ge=0, le=999)
    obtainability: Literal["unverified", "obtainable", "locked"] | None = None
    ot_exception: bool | None = None
    pending_evolution: bool | None = None
    own_ot_obtainability: Literal["unverified", "obtainable", "unobtainable"] | None = None


@router.patch("/api/goals/{goal_id}")
def update_goal(goal_id: int, patch: GoalPatch):
    """Aplicar una edición de objetivo o traducir su error a HTTP."""
    try:
        return service.update_goal(goal_id, patch.model_dump(exclude_unset=True))
    except service.GoalError as exc:
        code = 404 if isinstance(exc, service.GoalNotFound) else 422
        raise HTTPException(code, str(exc)) from exc
