"""API HTTP de juegos y partidas; delega las transacciones al servicio."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from . import service

router = APIRouter()


def _http_error(exc: service.GameError) -> HTTPException:
    """Traducir los errores de dominio a los códigos HTTP existentes."""
    if isinstance(exc, service.GameNotFound):
        status_code = 404
    elif isinstance(exc, service.GameConflict):
        status_code = 409
    else:
        status_code = 422
    return HTTPException(status_code, str(exc))


@router.get("/api/games")
def list_games():
    """Exponer todos los juegos en orden de generación."""
    return service.list_games()


class GamePatch(BaseModel):
    available: bool | None = None
    shiny_charm: bool | None = None


@router.patch("/api/games/{name}")
def update_game(name: str, patch: GamePatch):
    """Validar campos de juego y traducir errores a HTTP."""
    try:
        return service.update_game(name, patch.model_dump(exclude_unset=True))
    except service.GameError as exc:
        raise _http_error(exc) from exc


@router.get("/api/game-saves")
def list_game_saves(available_only: bool = False):
    """Exponer partidas y su disponibilidad, con filtro opcional."""
    return service.list_saves(available_only)


class GameSaveNew(BaseModel):
    game: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=80)
    shiny_charm: bool = False


class GameSavePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    shiny_charm: bool | None = None


@router.post("/api/game-saves", status_code=201)
def create_game_save(data: GameSaveNew):
    """Crear una partida dentro de un juego disponible."""
    try:
        return service.create_save(data.game, data.name, data.shiny_charm)
    except service.GameError as exc:
        raise _http_error(exc) from exc


@router.patch("/api/game-saves/{save_id}")
def update_game_save(save_id: int, patch: GameSavePatch):
    """Editar una partida y exponer conflictos de nombre como 409."""
    try:
        return service.update_save(save_id, patch.model_dump(exclude_unset=True))
    except service.GameError as exc:
        raise _http_error(exc) from exc


@router.delete("/api/game-saves/{save_id}", status_code=204)
def delete_game_save(save_id: int):
    """Eliminar una partida libre o devolver 409 si Bank la utiliza."""
    try:
        service.delete_save(save_id)
    except service.GameError as exc:
        raise _http_error(exc) from exc
    return Response(status_code=204)
