"""Formato JSON de respaldo v1 y restauración de bases actuales y anteriores."""
from __future__ import annotations

from ..storage.catalog_seed import seed_locked_shinies
from ..storage.connection import connect


class InvalidBackup(ValueError):
    """El respaldo no tiene las tablas o campos esperados."""


TABLES = ("goals", "bank_tasks", "bank_game_status", "hunts", "hunt_phases",
          "games", "game_saves", "import_history")
WRITABLE = {
    "goals": {"id", "form_key", "shiny", "target", "in_home", "obtainability", "ot_exception", "pending_evolution", "manual_home", "own_ot_obtainability"},
    "bank_tasks": {"id", "game", "pokemon", "form_name", "comments", "shiny", "ot_exception", "required", "caught", "in_home", "source_row", "goal_id", "save_id", "ot_origin", "synced_home", "imported_home_floor"},
    "bank_game_status": {"game", "started", "prepared"},
    "hunts": {"id", "pokemon", "game", "method", "probability", "seconds_per_attempt", "attempts", "status", "shiny_found", "unknown_phases", "source", "created_at"},
    "hunt_phases": {"id", "hunt_id", "at_attempt", "note"},
    "games": {"name", "available", "shiny_charm"},
    "game_saves": {"id", "game", "name", "shiny_charm"},
    "import_history": {"digest", "kind", "imported_at"},
}


def export_backup_data() -> dict:
    """Leer todas las tablas de progreso y devolver el formato JSON v1.

    No incluye imágenes, catálogos ni archivos privados; no modifica la base.
    La ruta HTTP agrega el nombre de descarga al serializar el resultado.
    """
    with connect() as db:
        data = {name: [dict(row) for row in db.execute(f"SELECT * FROM {name}")]
                for name in TABLES}
    return {"format": "optpoke-backup", "version": 1, "data": data}


def restore_backup_data(data: dict[str, list[dict]]) -> dict:
    """Reemplazar el progreso a partir de un respaldo v1 en una transacción.

    Acepta campos y perfiles ausentes en respaldos antiguos, conserva los ids
    y valida tablas/columnas antes de borrar nada. Un error de integridad se
    propaga y revierte todos los cambios. Puede añadir bloqueos shiny iniciales
    faltantes sin sobrescribir elecciones explícitas.
    """
    # Older v1 backups had no save profiles. Do not invent any for Bank tasks.
    data.setdefault("game_saves", [])
    if set(data) != set(WRITABLE):
        raise InvalidBackup("El respaldo no tiene todas las tablas esperadas")
    for tab, items in data.items():
        for item in items:
            # Additive fields are optional in older version-1 backups.
            if tab == "goals":
                for field in ("ot_exception", "pending_evolution"):
                    item.setdefault(field, 0)
                item.setdefault("own_ot_obtainability", "unverified")
                item.setdefault("manual_home", item["in_home"])
            if tab == "bank_tasks":
                item.setdefault("goal_id", None)
                item.setdefault("save_id", None)
                item.setdefault("ot_origin", "other" if item.get("ot_exception") else "unspecified")
                item.setdefault("synced_home", 0)
                # Older v1 backups can contain eligible transfers reset by Excel.
                goal = next((g for g in data["goals"] if g["id"] == item["goal_id"]), None)
                eligible = item["ot_origin"] == "own" or (
                    item["ot_origin"] == "other" and goal is not None
                    and goal.get("own_ot_obtainability") == "unobtainable")
                item.setdefault("imported_home_floor",
                                max(0, item["in_home"] - item["synced_home"]) if eligible else 0)
            if set(item) != WRITABLE[tab]:
                raise InvalidBackup(f"Campos inválidos en {tab}")
    with connect() as db:
        for table in ("hunt_phases", "hunts", "bank_tasks", "game_saves", "bank_game_status", "goals", "games", "import_history"):
            db.execute(f"DELETE FROM {table}")
        for tab in ("goals", "games", "game_saves", "bank_game_status", "bank_tasks", "hunts", "hunt_phases", "import_history"):
            items = data[tab]
            if items:
                columns = list(items[0])
                db.executemany(f"INSERT INTO {tab}({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})",
                               [[item[col] for col in columns] for item in items])
        # Older backups predate curated locks; preserve user choices when seeding.
        seed_locked_shinies(db)
    return {"restored": True}
