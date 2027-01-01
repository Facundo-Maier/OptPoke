"""Consultas SQLite de cacerías y fases; reciben una transacción abierta."""
from __future__ import annotations

import json
import sqlite3


def list_hunts(db: sqlite3.Connection) -> list[dict]:
    """Listar cacerías por estado e id, con la cantidad de fases registradas."""
    return [dict(row) for row in db.execute(
        """SELECT h.*,(SELECT COUNT(*) FROM hunt_phases p WHERE p.hunt_id=h.id) AS recorded_phases
           FROM hunts h ORDER BY CASE h.status WHEN 'active' THEN 0 WHEN 'paused' THEN 1 ELSE 2 END,h.id DESC"""
    )]


def get_hunt(db: sqlite3.Connection, hunt_id: int) -> dict | None:
    """Devolver la cacería solicitada o None si no existe."""
    row = db.execute("SELECT * FROM hunts WHERE id=?", (hunt_id,)).fetchone()
    return dict(row) if row else None


def delete_hunt(db: sqlite3.Connection, hunt_id: int) -> bool:
    """Las claves foráneas eliminan las phases e instancias asociadas."""
    return db.execute("DELETE FROM hunts WHERE id=?", (hunt_id,)).rowcount == 1


def instances(db, hunt_id):
    return [dict(row) for row in db.execute(
        """SELECT i.*, s.name FROM hunt_instances i JOIN game_saves s ON s.id=i.save_id
           WHERE hunt_id=? ORDER BY i.save_id""", (hunt_id,))]


def add_instance(db, hunt_id, save_id, attempts, probability):
    db.execute("INSERT INTO hunt_instances(hunt_id,save_id,attempts,probability) VALUES (?,?,?,?)",
               (hunt_id, save_id, attempts, probability))
    if attempts:
        for phase in list_phases(db, hunt_id):
            if phase["attempts_by_save"]:
                counts = json.loads(phase["attempts_by_save"])
                if "0" in counts:
                    counts[str(save_id)] = counts.pop("0")
                    db.execute("UPDATE hunt_phases SET attempts_by_save=? WHERE id=?",
                               (json.dumps(counts), phase["id"]))


def update_instance(db, hunt_id, save_id, attempts, probability):
    db.execute("UPDATE hunt_instances SET attempts=?, probability=? WHERE hunt_id=? AND save_id=?",
               (attempts, probability, hunt_id, save_id))


def create_hunt(db: sqlite3.Connection, pokemon: str, game: str, method: str,
                probability: float, seconds_per_attempt: float | None) -> dict:
    """Insertar una cacería activa y devolver la fila creada, sin hacer commit."""
    cur = db.execute("""INSERT INTO hunts(pokemon,game,method,probability,seconds_per_attempt,status)
          VALUES(?,?,?,?,?,'active')""", (pokemon, game, method, probability, seconds_per_attempt))
    return dict(db.execute("SELECT * FROM hunts WHERE id=?", (cur.lastrowid,)).fetchone())


def update_hunt(db: sqlite3.Connection, hunt_id: int, values: dict) -> dict:
    """Modificar los campos validados y devolver la fila; no hace commit."""
    if values:
        db.execute("UPDATE hunts SET " + ", ".join(f"{col}=?" for col in values) + " WHERE id=?",
                   [*values.values(), hunt_id])
    return dict(db.execute("SELECT * FROM hunts WHERE id=?", (hunt_id,)).fetchone())


def create_phase(db: sqlite3.Connection, hunt_id: int, at_attempt: int, note: str,
                 snapshot: str | None, species: str | None = None) -> int:
    """Insertar fase, especie opcional y snapshot, sin hacer commit."""
    cur = db.execute("""INSERT INTO hunt_phases(hunt_id,at_attempt,note,recorded_at,attempts_by_save,species)
                        VALUES(?,?,?,strftime('%Y-%m-%dT%H:%M:%fZ','now'),?,?)""",
                     (hunt_id, at_attempt, note, snapshot, species))
    return cur.lastrowid


def delete_phase(db: sqlite3.Connection, hunt_id: int, phase_id: int) -> bool:
    return db.execute("DELETE FROM hunt_phases WHERE hunt_id=? AND id=?",
                      (hunt_id, phase_id)).rowcount == 1


def remove_unknown_phase(db: sqlite3.Connection, hunt_id: int, expected: int) -> bool:
    return db.execute("""UPDATE hunts SET unknown_phases=unknown_phases-1
                         WHERE id=? AND unknown_phases=? AND unknown_phases>0""",
                      (hunt_id, expected)).rowcount == 1


def list_phases(db: sqlite3.Connection, hunt_id: int) -> list[dict]:
    """Listar las fases de una cacería por intento, incluso si no existe."""
    return [dict(row) for row in db.execute(
        "SELECT * FROM hunt_phases WHERE hunt_id=? ORDER BY at_attempt,id", (hunt_id,)
    )]
