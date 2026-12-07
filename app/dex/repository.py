"""Consultas y escrituras SQLite de objetivos; usan la conexión del llamador."""
from __future__ import annotations

import sqlite3


def overview(db: sqlite3.Connection) -> dict:
    """Devolver los cuatro contadores históricos para la pantalla inicial."""
    shiny = db.execute("""SELECT COUNT(*) AS total, SUM(CASE WHEN in_home >= target THEN 1 ELSE 0 END) AS done,
                 SUM(CASE WHEN obtainability='locked' THEN 1 ELSE 0 END) AS locked,
                 SUM(ot_exception) AS ot_exceptions
                 FROM goals WHERE shiny=1""").fetchone()
    normal = db.execute("""SELECT COUNT(*) AS total, SUM(CASE WHEN in_home >= target THEN 1 ELSE 0 END) AS done,
                 SUM(ot_exception) AS ot_exceptions
                 FROM goals WHERE shiny=0""").fetchone()
    # El resumen actual combina métricas de Dex, Bank y cacerías.
    bank = db.execute("""SELECT COALESCE(SUM(required),0) AS total,
                 COALESCE(SUM(in_home),0) AS done,
                 SUM(CASE WHEN in_home<required THEN 1 ELSE 0 END) AS open_tasks
                 FROM bank_tasks""").fetchone()
    hunts = db.execute("SELECT COUNT(*) FROM hunts WHERE status='active'").fetchone()[0]
    return {"shiny": dict(shiny), "normal": dict(normal), "bank": dict(bank), "active_hunts": hunts}


def list_goals(db: sqlite3.Connection, kind: str, search: str, status: str,
               sort: str, offset: int, limit: int) -> dict:
    """Filtrar objetivos y devolver total y página con metadatos de formas.

    El orden es determinista para Dex; la búsqueda mantiene la comparación
    LIKE existente. Los filtros y orden solo reciben valores validados por la ruta.
    """
    where = ["g.shiny=?"]
    args: list = [int(kind == "shiny")]
    if search:
        where.append("(f.species LIKE ? OR f.form_name LIKE ? OR CAST(f.dex_number AS TEXT) LIKE ?)")
        args.extend([f"%{search}%"] * 3)
    if status == "missing": where.append("g.in_home<g.target AND g.obtainability!='locked'")
    if status == "done": where.append("g.in_home>=g.target")
    if status == "locked": where.append("g.obtainability='locked'")
    if status == "ot_exception": where.append("g.ot_exception=1")
    if status == "pending_evolution": where.append("g.pending_evolution=1 AND g.in_home<g.target")
    filter_sql = " AND ".join(where)
    ordering = "f.dex_number, f.form_key" if sort == "dex" else "f.species COLLATE NOCASE, f.form_name"
    total = db.execute(f"SELECT COUNT(*) FROM goals g JOIN pokemon_forms f ON f.form_key=g.form_key WHERE {filter_sql}", args).fetchone()[0]
    items = [dict(row) for row in db.execute(f"""SELECT g.*,f.dex_number,f.species,f.form_name,f.source_form,f.source_variant
              FROM goals g JOIN pokemon_forms f ON f.form_key=g.form_key
              WHERE {filter_sql} ORDER BY {ordering} LIMIT ? OFFSET ?""", args + [limit, offset])]
    return {"items": items, "total": total, "offset": offset, "limit": limit}


def get_goal(db: sqlite3.Connection, goal_id: int) -> dict | None:
    """Devolver el objetivo persistido o None cuando el id no existe."""
    row = db.execute("SELECT * FROM goals WHERE id=?", (goal_id,)).fetchone()
    return dict(row) if row else None


def credited_total(db: sqlite3.Connection, goal_id: int) -> int:
    """Sumar aportes Bank vigentes, aun si superan el objetivo."""
    return db.execute("SELECT COALESCE(SUM(synced_home),0) FROM bank_tasks WHERE goal_id=?",
                      (goal_id,)).fetchone()[0]


def update_goal(db: sqlite3.Connection, goal_id: int, values: dict) -> None:
    """Persistir campos validados dentro de la transacción abierta; no recalcula HOME."""
    if values:
        db.execute("UPDATE goals SET " + ", ".join(f"{field}=?" for field in values) + " WHERE id=?",
                   [*values.values(), goal_id])


def linked_task_ids(db: sqlite3.Connection, goal_id: int) -> list[int]:
    """Obtener ids de tareas vinculadas que deben revisarse por cambio de OT."""
    return [row["id"] for row in db.execute("SELECT id FROM bank_tasks WHERE goal_id=?", (goal_id,))]
