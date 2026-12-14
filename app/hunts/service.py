"""Operaciones de cacerías; cada escritura abre una sola transacción SQLite."""
from __future__ import annotations

from . import repository
from .methods import methods_for_game
from ..games import repository as games
from .probability import cumulative_probability
from ..storage.connection import connect


class HuntError(Exception):
    """Error de una operación de cacería que la ruta traduce a HTTP."""


class HuntNotFound(HuntError):
    """La cacería solicitada no existe."""


class InvalidHuntChange(HuntError):
    """La operación solicitada contradice los contadores o campos existentes."""


def list_hunts() -> list[dict]:
    """Listar cacerías con fases totales y probabilidad acumulada; no escribe."""
    with connect() as db:
        hunts = repository.list_hunts(db)
    for hunt in hunts:
        hunt["recorded_phases"] += hunt["unknown_phases"]
        hunt["cumulative"] = cumulative_probability(hunt["probability"], hunt["attempts"])
    return hunts


def create_hunt(pokemon: str, game: str, method: str, probability: float | None,
                seconds_per_attempt: float | None, method_key: str | None = None,
                save_id: int | None = None, shiny_charm: bool = False) -> dict:
    """Fijar la tasa inicial y admitir altas antiguas con método de texto libre."""
    game = game.strip()
    method = method.strip()
    with connect() as db:
        if method_key is not None:
            if not games.get_game(db, game):
                raise InvalidHuntChange("Elegí un juego del catálogo")
            options = methods_for_game(game)
            rule = next((item for item in options if item["key"] == method_key), None)
            if not rule:
                raise InvalidHuntChange("Método incompatible con el juego")
            if method_key == "custom":
                method = method or rule["name"]
            else:
                if save_id is not None:
                    save = games.get_save(db, save_id)
                    if not save or save["game"] != game:
                        raise InvalidHuntChange("La partida debe pertenecer al juego elegido")
                    shiny_charm = bool(save["shiny_charm"])
                method = rule["name"]
                probability = 1 / rule["charm_denominator" if shiny_charm else "denominator"]
        if probability is None:
            raise InvalidHuntChange("Indicá la probabilidad por intento")
        return repository.create_hunt(db, pokemon.strip(), game.strip(), method.strip(),
                                      probability, seconds_per_attempt)


def update_hunt(hunt_id: int, values: dict) -> dict:
    """Aplicar intentos absolutos o delta y devolver la cacería con probabilidad.

    Rechaza nulos, deltas combinados con intentos, resultados negativos e ids
    ausentes. La escritura y la lectura se realizan en una misma transacción.
    """
    values = dict(values)
    with connect() as db:
        old = repository.get_hunt(db, hunt_id)
        if not old:
            raise HuntNotFound("Cacería no encontrada")
        if any(value is None for value in values.values()):
            raise InvalidHuntChange("Valor nulo no permitido")
        delta = values.pop("delta", 0)
        if "attempts" in values and delta:
            raise InvalidHuntChange("Elegí delta o attempts, no ambos")
        if delta:
            values["attempts"] = old["attempts"] + delta
        if values.get("attempts", old["attempts"]) < 0:
            raise InvalidHuntChange("Los intentos no pueden ser negativos")
        if "shiny_found" in values:
            values["shiny_found"] = int(values["shiny_found"])
        updated = repository.update_hunt(db, hunt_id, values)
    updated["cumulative"] = cumulative_probability(updated["probability"], updated["attempts"])
    return updated


def add_phase(hunt_id: int, at_attempt: int, note: str) -> dict:
    """Registrar una fase hasta el intento actual; devolver id e información recibida.

    Rechaza cacerías ausentes y fases futuras. No cambia el contador de intentos.
    """
    with connect() as db:
        hunt = repository.get_hunt(db, hunt_id)
        if not hunt:
            raise HuntNotFound("Cacería no encontrada")
        if at_attempt > hunt["attempts"]:
            raise InvalidHuntChange("La fase no puede estar en el futuro")
        phase_id = repository.create_phase(db, hunt_id, at_attempt, note)
        return {"id": phase_id, "at_attempt": at_attempt, "note": note}


def list_phases(hunt_id: int) -> list[dict]:
    """Listar fases ordenadas; devolver lista vacía para un id inexistente."""
    with connect() as db:
        return repository.list_phases(db, hunt_id)
