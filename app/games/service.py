"""Operaciones de juegos y partidas; cada escritura usa una transacción SQLite."""
from __future__ import annotations

import sqlite3

from . import repository
from .order import game_sort_key
from ..storage.connection import connect


class GameError(Exception):
    """Error de una operación de juegos que la ruta traduce a HTTP."""


class GameNotFound(GameError):
    """El juego o la partida solicitados no existen."""


class InvalidGameChange(GameError):
    """Datos incompatibles con el catálogo o los requisitos de la partida."""


class GameConflict(GameError):
    """Nombre duplicado o partida todavía utilizada por Bank."""


def list_games() -> list[dict]:
    """Leer el catálogo completo y devolverlo en orden de generación."""
    with connect() as db:
        games = repository.list_games(db)
    return sorted(games, key=lambda item: game_sort_key(item["name"]))


def update_game(name: str, values: dict) -> dict:
    """Guardar disponibilidad o amuleto y devolver el juego actualizado.

    Rechaza nulos y juegos inexistentes; una edición vacía devuelve la fila.
    """
    if any(value is None for value in values.values()):
        raise InvalidGameChange("Valor nulo no permitido")
    with connect() as db:
        if repository.get_game(db, name) is None:
            raise GameNotFound("Juego no encontrado")
        return repository.update_game(db, name, values)


def list_saves(available_only: bool = False) -> dict:
    """Devolver partidas y disponibilidad, ordenadas por juego, nombre e id."""
    with connect() as db:
        saves = repository.list_saves(db, available_only)
    return {"items": sorted(saves, key=lambda item: (
        *game_sort_key(item["game"]), item["name"].casefold(), item["id"]))}


def create_save(game: str, name: str, shiny_charm: bool) -> dict:
    """Crear una partida solo si el juego existe y está disponible.

    Recorta el nombre; una partida duplicada se informa como conflicto.
    La validación y la inserción comparten transacción.
    """
    name = name.strip()
    if not name:
        raise InvalidGameChange("La partida necesita un nombre")
    with connect() as db:
        selected = repository.get_game(db, game)
        if selected is None:
            raise InvalidGameChange("Juego fuera del catálogo")
        if not selected["available"]:
            raise InvalidGameChange("Primero marcá el juego como disponible")
        try:
            return repository.insert_save(db, game, name, shiny_charm)
        except sqlite3.IntegrityError as exc:
            raise GameConflict("Ya existe una partida con ese nombre para el juego") from exc


def update_save(save_id: int, values: dict) -> dict:
    """Editar nombre o amuleto; rechazar nulos, nombre vacío o duplicado.

    Comprueba la existencia y guarda los cambios dentro de una transacción.
    """
    values = dict(values)
    if any(value is None for value in values.values()):
        raise InvalidGameChange("Usá un valor no nulo")
    if "name" in values:
        values["name"] = values["name"].strip()
        if not values["name"]:
            raise InvalidGameChange("La partida necesita un nombre")
    if "shiny_charm" in values:
        values["shiny_charm"] = int(values["shiny_charm"])
    with connect() as db:
        if repository.get_save(db, save_id) is None:
            raise GameNotFound("Partida no encontrada")
        try:
            return repository.update_save(db, save_id, values)
        except sqlite3.IntegrityError as exc:
            raise GameConflict("Ya existe una partida con ese nombre") from exc


def delete_save(save_id: int) -> None:
    """Borrar una partida libre; conservar las vinculadas a tareas Bank.

    Comprueba el vínculo y elimina en la misma transacción. No borra ni
    reasigna tareas Bank; un id inexistente produce GameNotFound.
    """
    with connect() as db:
        if repository.get_save(db, save_id) is None:
            raise GameNotFound("Partida no encontrada")
        if repository.count_bank_tasks_for_save(db, save_id):
            raise GameConflict("Esta partida tiene tareas de Bank; reasignalas antes de eliminarla")
        try:
            repository.delete_save(db, save_id)
        except sqlite3.IntegrityError as exc:
            raise GameConflict("Esta partida tiene cacerías asociadas") from exc
