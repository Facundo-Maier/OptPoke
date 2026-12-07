"""Casos de uso de Dex; cada edición comparte una transacción con Bank."""
from __future__ import annotations

from . import repository
from ..bank.home_reconciliation import recalculate_goal_home, update_bank_credit
from ..storage.connection import connect


class GoalError(Exception):
    """Cambio inválido de un objetivo que la ruta representa como 422."""


class GoalNotFound(GoalError):
    """El identificador solicitado no corresponde a ningún objetivo."""


def overview() -> dict:
    """Leer el resumen de Dex, Bank y cacerías sin modificar progreso."""
    with connect() as db:
        return repository.overview(db)


def list_goals(kind: str, search: str, status: str, sort: str,
               offset: int, limit: int) -> dict:
    """Devolver una página y total de objetivos según filtros validados por HTTP."""
    with connect() as db:
        return repository.list_goals(db, kind, search, status, sort, offset, limit)


def update_goal(goal_id: int, values: dict) -> dict:
    """Editar un objetivo y reconciliar sus créditos Bank en una transacción.

    El HOME manual no puede descontar transferencias Bank acreditadas. Cambiar
    la elegibilidad del OT revisa tareas vinculadas sin cambiar sus contadores.
    Los campos aceptados ya fueron limitados por el modelo de la ruta HTTP.
    """
    provided = dict(values)
    with connect() as db:
        current = repository.get_goal(db, goal_id)
        if not current:
            raise GoalNotFound("Objetivo no encontrado")
        if not provided:
            return current
        if any(value is None for value in provided.values()):
            raise GoalError("Valor nulo no permitido")
        target = provided.get("target", current["target"])
        home = provided.get("in_home", current["in_home"])
        if home > target:
            raise GoalError("En HOME no puede superar el objetivo")
        synced = repository.credited_total(db, goal_id)
        if "in_home" in provided:
            if home != current["in_home"]:
                if home < min(target, synced):
                    raise GoalError("Hay transferencias sincronizadas desde Bank; corregí primero esas tareas")
                provided["manual_home"] = max(0, home - synced)
            del provided["in_home"]
        if "pending_evolution" in provided:
            provided["pending_evolution"] = int(provided["pending_evolution"])
        if "ot_exception" in provided:
            provided["ot_exception"] = int(provided["ot_exception"])
        repository.update_goal(db, goal_id, provided)
        if "own_ot_obtainability" in provided:
            for task_id in repository.linked_task_ids(db, goal_id):
                update_bank_credit(db, task_id)
        recalculate_goal_home(db, goal_id)
        return repository.get_goal(db, goal_id)
