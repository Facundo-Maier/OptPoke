"""Conciliar créditos Bank con HOME dentro de la transacción del llamador."""
from __future__ import annotations

import sqlite3


def recalculate_goal_home(db: sqlite3.Connection, goal_id: int) -> None:
    """Combinar la base manual y créditos activos, limitada por el objetivo.

    No hace commit. Si el objetivo desapareció, no cambia ninguna fila.
    Una colección completada deja de tener una evolución pendiente.
    """
    goal = db.execute("SELECT id,target,manual_home FROM goals WHERE id=?", (goal_id,)).fetchone()
    if not goal:
        return
    credited = db.execute(
        "SELECT COALESCE(SUM(synced_home),0) FROM bank_tasks WHERE goal_id=?",
        (goal_id,)).fetchone()[0]
    home = min(goal["target"], goal["manual_home"] + credited)
    db.execute(
        "UPDATE goals SET in_home=?,pending_evolution=CASE WHEN ?>=target THEN 0 ELSE pending_evolution END "
        "WHERE id=?", (home, home, goal_id))


def bank_credit(db: sqlite3.Connection, task: dict) -> int:
    """Devolver las transferencias elegibles por vínculo y OT, sin escribir.

    Una tarea de OT ajeno solo aporta si el objetivo no admite OT propio.
    Las transferencias absorbidas por el último Excel no vuelven a acreditarse.
    """
    if task["goal_id"] is None:
        return 0
    new_transfers = max(0, task["in_home"] - task["imported_home_floor"])
    if task["ot_origin"] == "own":
        return new_transfers
    if task["ot_origin"] == "other":
        status = db.execute("SELECT own_ot_obtainability FROM goals WHERE id=?",
                            (task["goal_id"],)).fetchone()
        if status and status["own_ot_obtainability"] == "unobtainable":
            return new_transfers
    return 0


def update_bank_credit(db: sqlite3.Connection, task_id: int,
                       old_goal_id: int | None = None) -> None:
    """Actualizar crédito y HOME del objetivo nuevo y anterior, sin commit.

    El llamador ya insertó o editó la tarea en esta misma transacción.
    """
    task = dict(db.execute("SELECT * FROM bank_tasks WHERE id=?", (task_id,)).fetchone())
    new_credit = bank_credit(db, task)
    db.execute("UPDATE bank_tasks SET synced_home=? WHERE id=?", (new_credit, task_id))
    for goal_id in {old_goal_id, task["goal_id"]} - {None}:
        recalculate_goal_home(db, goal_id)
