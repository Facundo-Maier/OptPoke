"""API HTTP para tareas Bank, búsqueda de vínculos y estados de juego."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from . import task_service
from .link_validation import InvalidBankValues

router = APIRouter()


def _http_error(exc: InvalidBankValues) -> HTTPException:
    """Traducir errores de tarea y juego a los códigos HTTP conservados."""
    code = 404 if isinstance(exc, task_service.BankNotFound) else 422
    return HTTPException(code, str(exc))


@router.get("/api/bank/goal-options")
def bank_goal_options(search: str = Query("", max_length=100), shiny: bool | None = None):
    """Exponer candidatos Dex solo cuando hay una búsqueda explícita."""
    return task_service.goal_options(search, shiny)


@router.get("/api/bank")
def list_bank(game: str = "", search: str = "", pending: bool = True,
              save_id: int | None = Query(None, ge=0)):
    """Exponer tareas y estados de juegos con sus filtros actuales."""
    return task_service.list_tasks(game, search, pending, save_id)


class BankTaskCreate(BaseModel):
    game: str = Field(min_length=1, max_length=100)
    pokemon: str = Field(min_length=1, max_length=100)
    form_name: str | None = Field(default=None, max_length=100)
    comments: str = Field(default="", max_length=1000)
    shiny: bool = True
    ot_exception: bool = False
    required: int = Field(default=1, ge=1, le=999)
    caught: int = Field(default=0, ge=0, le=999)
    in_home: int = Field(default=0, ge=0, le=999)
    goal_id: int | None = Field(default=None, ge=1)
    save_id: int | None = Field(default=None, ge=1)
    ot_origin: Literal["unspecified", "own", "other"] = "unspecified"


class BankPatch(BaseModel):
    game: str | None = Field(default=None, min_length=1, max_length=100)
    pokemon: str | None = Field(default=None, min_length=1, max_length=100)
    form_name: str | None = Field(default=None, max_length=100)
    comments: str | None = Field(default=None, max_length=1000)
    shiny: bool | None = None
    ot_exception: bool | None = None
    required: int | None = Field(default=None, ge=1, le=999)
    caught: int | None = Field(default=None, ge=0, le=999)
    in_home: int | None = Field(default=None, ge=0, le=999)
    goal_id: int | None = Field(default=None, ge=1)
    save_id: int | None = Field(default=None, ge=1)
    ot_origin: Literal["unspecified", "own", "other"] | None = None


@router.post("/api/bank", status_code=201)
def create_bank_task(data: BankTaskCreate):
    """Crear una tarea y devolverla o señalar vínculo/partida inválidos."""
    try:
        return task_service.create_task(data.model_dump())
    except InvalidBankValues as exc:
        raise _http_error(exc) from exc


@router.patch("/api/bank/{task_id}")
def update_bank(task_id: int, patch: BankPatch):
    """Editar una tarea o devolver 404/422 según su validación."""
    try:
        return task_service.update_task(task_id, patch.model_dump(exclude_unset=True))
    except InvalidBankValues as exc:
        raise _http_error(exc) from exc


@router.delete("/api/bank/{task_id}", status_code=204)
def delete_bank_task(task_id: int):
    """Eliminar tarea y crédito, o devolver 404 si no existe."""
    try:
        task_service.delete_task(task_id)
    except InvalidBankValues as exc:
        raise _http_error(exc) from exc
    return Response(status_code=204)


class AssignBankSave(BaseModel):
    game: str = Field(min_length=1, max_length=100)
    save_id: int = Field(ge=1)


@router.post("/api/bank/assign-save")
def assign_bank_save(data: AssignBankSave):
    """Asignar una partida a tareas anteriores del mismo juego que no tengan una.

    Requiere una elección explícita del usuario; no cambia cantidades ni OT.
    """
    try:
        return task_service.assign_unassigned_tasks(data.game, data.save_id)
    except InvalidBankValues as exc:
        raise _http_error(exc) from exc


class BankGamePatch(BaseModel):
    started: bool | None = None
    prepared: bool | None = None


@router.patch("/api/bank-games/{name}")
def update_bank_game(name: str, patch: BankGamePatch):
    """Exponer indicadores Bank de juego con sus códigos de error actuales."""
    try:
        return task_service.update_game_status(name, patch.model_dump(exclude_unset=True))
    except InvalidBankValues as exc:
        raise _http_error(exc) from exc
