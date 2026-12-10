"""Consultas SQLite de tareas Bank; usan la transacción del llamador."""
from __future__ import annotations

import sqlite3


def goal_options(db: sqlite3.Connection, search: str, shiny: bool | None) -> list[dict]:
    """Buscar hasta cuarenta objetivos Dex para el vínculo explícito Bank."""
    conditions = ["(f.species LIKE ? OR f.form_name LIKE ? OR CAST(f.dex_number AS TEXT) LIKE ?)"]
    params: list = [f"%{search}%"] * 3
    if shiny is not None:
        conditions.append("g.shiny=?")
        params.append(int(shiny))
    return [dict(row) for row in db.execute(
        "SELECT g.id AS goal_id,g.form_key,g.shiny,f.species,f.form_name,f.dex_number "
        "FROM goals g JOIN pokemon_forms f ON g.form_key=f.form_key "
        "WHERE " + " AND ".join(conditions) +
        " ORDER BY f.dex_number,f.form_key LIMIT 40", params)]


def list_tasks(db: sqlite3.Connection, game: str, search: str,
               pending: bool, save_id: int | None) -> tuple[list[dict], list[dict]]:
    """Leer tareas enriquecidas y estados de juegos sin imponer orden visual."""
    conditions = ["1=1"]
    params: list = []
    if game:
        conditions.append("t.game=?")
        params.append(game)
    if search:
        conditions.append("(t.pokemon LIKE ? OR t.form_name LIKE ? OR t.comments LIKE ?)")
        params.extend([f"%{search}%"] * 3)
    if pending:
        conditions.append("t.in_home<t.required")
    if save_id is not None:
        if save_id == 0:
            conditions.append("t.save_id IS NULL")
        else:
            conditions.append("t.save_id=?")
            params.append(save_id)
    tasks = [dict(row) for row in db.execute(
        """SELECT t.*,s.started,s.prepared,
            sv.name AS save_name,sv.shiny_charm AS save_shiny_charm,
            g.form_key AS linked_form_key,
            f.species AS linked_species,f.form_name AS linked_form_name,
            f.dex_number AS linked_dex_number,g.shiny AS linked_shiny
            FROM bank_tasks t JOIN bank_game_status s USING(game)
            LEFT JOIN game_saves sv ON sv.id=t.save_id
            LEFT JOIN goals g ON g.id=t.goal_id
            LEFT JOIN pokemon_forms f ON f.form_key=g.form_key
            WHERE """ + " AND ".join(conditions) +
        " ORDER BY t.game,t.source_row,t.id", params)]
    statuses = [dict(row) for row in db.execute("SELECT * FROM bank_game_status ORDER BY game")]
    return tasks, statuses


def get_task(db: sqlite3.Connection, task_id: int) -> dict | None:
    """Devolver la tarea por id, o None si falta."""
    row = db.execute("SELECT * FROM bank_tasks WHERE id=?", (task_id,)).fetchone()
    return dict(row) if row else None


def save_game(db: sqlite3.Connection, save_id: int) -> str | None:
    """Devolver el juego de la partida elegida, o None si ya no existe."""
    row = db.execute("SELECT game FROM game_saves WHERE id=?", (save_id,)).fetchone()
    return row["game"] if row else None


def available_save(db: sqlite3.Connection, save_id: int) -> bool:
    """Comprobar que la partida pertenece a un juego marcado disponible."""
    row = db.execute("SELECT g.available FROM game_saves s JOIN games g ON g.name=s.game WHERE s.id=?",
                     (save_id,)).fetchone()
    return bool(row and row["available"])


def goal_identity(db: sqlite3.Connection, goal_id: int) -> dict | None:
    """Leer especie, forma y tipo de un objetivo para validar el vínculo."""
    row = db.execute("SELECT g.shiny,f.species,f.form_name FROM goals g "
                     "JOIN pokemon_forms f ON f.form_key=g.form_key WHERE g.id=?", (goal_id,)).fetchone()
    return dict(row) if row else None


def ensure_game_status(db: sqlite3.Connection, game: str) -> None:
    """Registrar un juego Bank nuevo sin alterar su estado existente."""
    db.execute("INSERT OR IGNORE INTO bank_game_status(game) VALUES (?)", (game,))


def insert_task(db: sqlite3.Connection, values: dict) -> dict:
    """Crear una tarea con campos ya validados y devolverla sin commit."""
    columns = list(values)
    cur = db.execute("INSERT INTO bank_tasks(" + ",".join(columns) + ") VALUES (" +
                     ",".join("?" for _ in columns) + ")", [values[col] for col in columns])
    return get_task(db, cur.lastrowid)


def update_task(db: sqlite3.Connection, task_id: int, values: dict,
                old: dict) -> dict:
    """Actualizar tarea, origen de importación y piso de crédito sin commit."""
    if values["game"] != old["game"] and old["source_row"] is not None:
        # Una fila importada de otro juego deja de identificar esta tarea.
        db.execute("UPDATE bank_tasks SET source_row=NULL WHERE id=?", (task_id,))
    columns = list(values)
    db.execute("UPDATE bank_tasks SET " + ", ".join(f"{field}=?" for field in columns) + " WHERE id=?",
               [values[key] for key in columns] + [task_id])
    if values["in_home"] < old["imported_home_floor"]:
        # Tras corregir el contador a la baja, una nueva transferencia sí suma.
        db.execute("UPDATE bank_tasks SET imported_home_floor=? WHERE id=?",
                   (values["in_home"], task_id))
    return get_task(db, task_id)


def assign_unassigned_tasks(db: sqlite3.Connection, game: str, save_id: int) -> int:
    """Asignar en una transacción solo tareas sin partida del juego indicado.

    La condición `save_id IS NULL` hace que repetir la operación sea inocuo.
    No se actualizan los campos de progreso ni la relación con la Pokédex.
    """
    result = db.execute(
        "UPDATE bank_tasks SET save_id=? WHERE game=? AND save_id IS NULL",
        (save_id, game))
    return result.rowcount


def delete_task(db: sqlite3.Connection, task_id: int) -> None:
    """Eliminar la tarea comprobada previamente, sin commit."""
    db.execute("DELETE FROM bank_tasks WHERE id=?", (task_id,))


def get_game_status(db: sqlite3.Connection, name: str) -> dict | None:
    """Consultar el estado Bank de un juego o devolver None."""
    row = db.execute("SELECT * FROM bank_game_status WHERE game=?", (name,)).fetchone()
    return dict(row) if row else None


def update_game_status(db: sqlite3.Connection, name: str, values: dict) -> dict:
    """Actualizar los indicadores de juego validados y devolver la fila."""
    if values:
        db.execute("UPDATE bank_game_status SET " + ", ".join(f"{col}=?" for col in values) +
                   " WHERE game=?", [*[int(v) for v in values.values()], name])
    return get_game_status(db, name)
