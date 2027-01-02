"""API HTTP de cacerías y fases; delega las transacciones al servicio."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..games.service import list_games
from . import service
from .methods import methods_for_game

router = APIRouter()


def _http_error(exc: service.HuntError) -> HTTPException:
    """Asignar el código HTTP histórico a errores de cacería conocidos."""
    code = 404 if isinstance(exc, service.HuntNotFound) else 422
    return HTTPException(code, str(exc))


@router.get("/api/hunts")
def list_hunts():
    """Exponer cacerías ordenadas, fases y probabilidad acumulada."""
    return service.list_hunts()


@router.get("/api/hunts/methods")
def hunt_methods():
    return [{"game": game["name"], "methods": methods_for_game(game["name"])}
            for game in list_games()]


class HuntNew(BaseModel):
    pokemon: str = Field(min_length=1, max_length=100)
    game: str = Field(default="", max_length=100)
    method: str = Field(default="", max_length=100)
    method_key: str | None = None
    dv_cross: str | None = None
    save_id: int | None = Field(default=None, gt=0)
    shiny_charm: bool = False
    probability: float | None = Field(default=None, gt=0, le=1)
    seconds_per_attempt: float | None = Field(default=None, gt=0)


@router.post("/api/hunts", status_code=201)
def create_hunt(data: HuntNew):
    """Validar la solicitud y crear una cacería activa."""
    try:
        return service.create_hunt(**data.model_dump())
    except service.HuntError as exc:
        raise _http_error(exc) from exc


@router.delete("/api/hunts/{hunt_id}")
def delete_hunt(hunt_id: int):
    try:
        return service.delete_hunt(hunt_id)
    except service.HuntError as exc:
        raise _http_error(exc) from exc


class InstanceNew(BaseModel):
    save_id: int = Field(gt=0)
    assign_history: bool = False


@router.post("/api/hunts/{hunt_id}/instances", status_code=201)
def add_instance(hunt_id: int, data: InstanceNew):
    try:
        return service.add_instance(hunt_id, data.save_id, data.assign_history)
    except service.HuntError as exc:
        raise _http_error(exc) from exc


class HuntPatch(BaseModel):
    reset_chain: bool = False
    save_id: int | None = Field(default=None, ge=0)
    delta: int | None = Field(default=None, ge=-100000, le=100000)
    attempts: int | None = Field(default=None, ge=0)
    probability: float | None = Field(default=None, gt=0, le=1)
    seconds_per_attempt: float | None = Field(default=None, gt=0)
    status: Literal["active", "paused", "completed"] | None = None
    shiny_found: bool | None = None


@router.patch("/api/hunts/{hunt_id}")
def update_hunt(hunt_id: int, patch: HuntPatch):
    """Traducir errores de edición a HTTP sin cambiar los campos de respuesta."""
    try:
        return service.update_hunt(hunt_id, patch.model_dump(exclude_unset=True))
    except service.HuntError as exc:
        raise _http_error(exc) from exc


class PhaseNew(BaseModel):
    at_attempt: int = Field(ge=0)
    note: str = Field(default="", max_length=200)
    species: str | None = Field(default=None, max_length=100)


@router.post("/api/hunts/{hunt_id}/phases", status_code=201)
def add_phase(hunt_id: int, phase: PhaseNew):
    """Traducir errores de fase ausente o futura a HTTP."""
    try:
        return service.add_phase(hunt_id, phase.at_attempt, phase.note, phase.species)
    except service.HuntError as exc:
        raise _http_error(exc) from exc


@router.delete("/api/hunts/{hunt_id}/phases/unknown")
def remove_unknown_phase(hunt_id: int, expected: int):
    try:
        return service.remove_unknown_phase(hunt_id, expected)
    except service.HuntError as exc:
        raise _http_error(exc) from exc


@router.delete("/api/hunts/{hunt_id}/phases/{phase_id}")
def delete_phase(hunt_id: int, phase_id: int):
    try:
        return service.delete_phase(hunt_id, phase_id)
    except service.HuntError as exc:
        raise _http_error(exc) from exc


@router.get("/api/hunts/{hunt_id}/phases")
def list_phases(hunt_id: int):
    """Exponer las fases ordenadas de una cacería, o una lista vacía."""
    return service.list_phases(hunt_id)
