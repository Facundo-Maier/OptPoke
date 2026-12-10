"""Operaciones Bank; cada escritura incluye conciliación Dex en una transacción."""
from __future__ import annotations

from . import repository
from .home_reconciliation import recalculate_goal_home, update_bank_credit
from .link_validation import InvalidBankValues, validate
from ..games.order import GAME_ORDER
from ..storage.catalog_seed import GAMES
from ..storage.connection import connect


class BankNotFound(InvalidBankValues):
    """La tarea o el juego Bank solicitado no existe."""


TASK_FIELDS = ("game", "pokemon", "form_name", "comments", "shiny", "ot_exception",
               "required", "caught", "in_home", "goal_id", "save_id", "ot_origin")


def goal_options(search: str, shiny: bool | None) -> dict:
    """Mostrar candidatos solo tras una búsqueda explícita de dos caracteres."""
    search = search.strip()
    if len(search) < 2:
        return {"items": []}
    with connect() as db:
        return {"items": repository.goal_options(db, search, shiny)}


def list_tasks(game: str, search: str, pending: bool, save_id: int | None) -> dict:
    """Listar tareas y juegos agrupados en el orden del catálogo."""
    with connect() as db:
        items, statuses = repository.list_tasks(db, game, search, pending, save_id)
    # El SQL mantiene el orden de las tareas dentro de cada juego.
    items.sort(key=lambda item: (GAME_ORDER.get(item["game"], len(GAMES)), item["game"]))
    statuses.sort(key=lambda item: (GAME_ORDER.get(item["game"], len(GAMES)), item["game"]))
    return {"items": items, "games": statuses}


def _validated(db, values: dict) -> dict:
    """Consultar identidades externas y aplicar reglas puras de la tarea."""
    game = repository.save_game(db, values["save_id"]) if values["save_id"] is not None else None
    goal = repository.goal_identity(db, values["goal_id"]) if values["goal_id"] is not None else None
    return validate(values, game, goal)


def create_task(data: dict) -> dict:
    """Crear tarea, acreditar transferencias elegibles y devolverla, sin commit parcial.

    Una partida elegida debe pertenecer a un juego disponible. El booleano NOT
    del cliente antiguo se interpreta como OT ajeno solo sin origen explícito.
    """
    with connect() as db:
        values = dict(data)
        if values["ot_origin"] == "unspecified" and values["ot_exception"]:
            values["ot_origin"] = "other"
        values = _validated(db, values)
        if values["save_id"] is not None and not repository.available_save(db, values["save_id"]):
            raise InvalidBankValues("Elegí una partida de un juego disponible")
        repository.ensure_game_status(db, values["game"])
        task = repository.insert_task(db, values)
        update_bank_credit(db, task["id"])
        return repository.get_task(db, task["id"])


def update_task(task_id: int, provided: dict) -> dict:
    """Editar una tarea y reconciliar el objetivo anterior y nuevo en una transacción.

    Conserva el crédito consumido por Excel ante notas u otros cambios ajenos
    a una transferencia. Reducir el contador permite acreditar una posterior.
    """
    with connect() as db:
        old = repository.get_task(db, task_id)
        if not old:
            raise BankNotFound("Tarea no encontrada")
        if not provided:
            return old
        if any(value is None for key, value in provided.items()
               if key not in {"goal_id", "form_name", "save_id"}):
            raise InvalidBankValues("Valor nulo no permitido")
        combined = {key: provided.get(key, old[key]) for key in TASK_FIELDS}
        if "ot_exception" in provided and "ot_origin" not in provided:
            combined["ot_origin"] = "other" if provided["ot_exception"] else "unspecified"
        values = _validated(db, combined)
        repository.ensure_game_status(db, values["game"])
        repository.update_task(db, task_id, values, old)
        update_bank_credit(db, task_id, old["goal_id"])
        return repository.get_task(db, task_id)


def delete_task(task_id: int) -> None:
    """Borrar la tarea y retirar su crédito Dex en una sola transacción."""
    with connect() as db:
        task = repository.get_task(db, task_id)
        if not task:
            raise BankNotFound("Tarea no encontrada")
        repository.delete_task(db, task_id)
        if task["goal_id"] is not None:
            recalculate_goal_home(db, task["goal_id"])


def assign_unassigned_tasks(game: str, save_id: int) -> dict:
    """Vincular tareas heredadas con una partida real, de forma atómica.

    Solo se actualiza `save_id` para tareas sin partida del mismo juego;
    se preservan HOME, OT, origen de importación y vínculos con la Dex.
    El juego debe estar marcado disponible.
    """
    with connect() as db:
        actual_game = repository.save_game(db, save_id)
        if actual_game is None:
            raise InvalidBankValues("La partida seleccionada no existe")
        if actual_game != game:
            raise InvalidBankValues("La partida debe pertenecer al mismo juego")
        if not repository.available_save(db, save_id):
            raise InvalidBankValues("El juego de la partida no está disponible")
        assigned = repository.assign_unassigned_tasks(db, game, save_id)
    return {"game": game, "save_id": save_id, "assigned": assigned}


def update_game_status(name: str, provided: dict) -> dict:
    """Editar indicadores de un juego Bank, o rechazar juego/nulos ausentes."""
    if any(value is None for value in provided.values()):
        raise InvalidBankValues("Valor nulo no permitido")
    with connect() as db:
        if repository.get_game_status(db, name) is None:
            raise BankNotFound("Juego no encontrado")
        return repository.update_game_status(db, name, provided)
