"""Consultas de juegos y partidas; reciben la transacción abierta del servicio."""
from __future__ import annotations

import sqlite3


def list_games(db: sqlite3.Connection) -> list[dict]:
    """Leer todos los juegos sin imponer el orden de presentación."""
    return [dict(row) for row in db.execute("SELECT * FROM games ORDER BY name")]


def get_game(db: sqlite3.Connection, name: str) -> dict | None:
    """Devolver el juego indicado o None si no existe en el catálogo."""
    row = db.execute("SELECT * FROM games WHERE name=?", (name,)).fetchone()
    return dict(row) if row else None


def update_game(db: sqlite3.Connection, name: str, values: dict) -> dict:
    """Actualizar los campos recibidos y devolver la fila; no hace commit."""
    if values:
        db.execute("UPDATE games SET " + ", ".join(f"{key}=?" for key in values) + " WHERE name=?",
                   [*[int(value) for value in values.values()], name])
    return dict(db.execute("SELECT * FROM games WHERE name=?", (name,)).fetchone())


def list_saves(db: sqlite3.Connection, available_only: bool) -> list[dict]:
    """Leer partidas con la disponibilidad del juego y aplicar el filtro pedido."""
    query = """SELECT sv.id,sv.game,sv.name,sv.shiny_charm,
                g.available AS game_available
                FROM game_saves sv JOIN games g ON g.name=sv.game"""
    if available_only:
        query += " WHERE g.available=1"
    return [dict(row) for row in db.execute(query)]


def get_save(db: sqlite3.Connection, save_id: int) -> dict | None:
    """Devolver una partida por id o None si no existe."""
    row = db.execute("SELECT * FROM game_saves WHERE id=?", (save_id,)).fetchone()
    return dict(row) if row else None


def insert_save(db: sqlite3.Connection, game: str, name: str, shiny_charm: bool) -> dict:
    """Insertar una partida y devolverla; propaga conflictos de SQLite sin commit."""
    cur = db.execute("INSERT INTO game_saves(game,name,shiny_charm) VALUES(?,?,?)",
                     (game, name, int(shiny_charm)))
    return dict(db.execute("SELECT * FROM game_saves WHERE id=?", (cur.lastrowid,)).fetchone())


def update_save(db: sqlite3.Connection, save_id: int, values: dict) -> dict:
    """Actualizar nombre o amuleto y devolver la partida, sin hacer commit."""
    if values:
        db.execute("UPDATE game_saves SET " + ", ".join(f"{col}=?" for col in values) + " WHERE id=?",
                   [*values.values(), save_id])
    return dict(db.execute("SELECT * FROM game_saves WHERE id=?", (save_id,)).fetchone())


def count_bank_tasks_for_save(db: sqlite3.Connection, save_id: int) -> int:
    """Consultar el vínculo Bank necesario para impedir borrar una partida en uso."""
    return db.execute("SELECT COUNT(*) FROM bank_tasks WHERE save_id=?", (save_id,)).fetchone()[0]


def delete_save(db: sqlite3.Connection, save_id: int) -> None:
    """Eliminar la partida ya validada por el servicio; no hace commit."""
    db.execute("DELETE FROM game_saves WHERE id=?", (save_id,))
