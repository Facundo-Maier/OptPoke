"""Respaldos JSON v1 y v2 con instancias de cacería."""
from __future__ import annotations

import json
from ..hunts import radar, sos
from ..hunts.methods import DV_CROSSES, DV_GAMES

from ..storage.catalog_seed import seed_locked_shinies
from ..storage.connection import connect


class InvalidBackup(ValueError):
    """El respaldo no tiene las tablas o campos esperados."""


TABLES = ("goals", "bank_tasks", "bank_game_status", "hunts", "hunt_phases",
          "games", "game_saves", "hunt_instances", "import_history")
WRITABLE = {
    "goals": {"id", "form_key", "shiny", "target", "in_home", "obtainability", "ot_exception", "pending_evolution", "manual_home", "own_ot_obtainability"},
    "bank_tasks": {"id", "game", "pokemon", "form_name", "comments", "shiny", "ot_exception", "required", "caught", "in_home", "source_row", "goal_id", "save_id", "ot_origin", "synced_home", "imported_home_floor"},
    "bank_game_status": {"game", "started", "prepared"},
    "hunts": {"id", "pokemon", "game", "method", "probability", "seconds_per_attempt", "attempts", "status", "shiny_found", "unknown_phases", "source", "created_at", "sos_chains", "radar_chains", "dv_cross"},
    "hunt_phases": {"id", "hunt_id", "at_attempt", "note", "recorded_at", "attempts_by_save", "species"},
    "hunt_instances": {"hunt_id", "save_id", "attempts", "probability"},
    "games": {"name", "available", "shiny_charm"},
    "game_saves": {"id", "game", "name", "shiny_charm"},
    "import_history": {"digest", "kind", "imported_at"},
}


def export_backup_data() -> dict:
    """Exportar v2 cuando hay instancias y v1 para el resto.

    No incluye imágenes, catálogos ni archivos privados; no modifica la base.
    La ruta HTTP agrega el nombre de descarga al serializar el resultado.
    """
    with connect() as db:
        db.execute("BEGIN")
        data = {name: [dict(row) for row in db.execute(f"SELECT * FROM {name}")]
                for name in TABLES}
    version = 2 if data["hunt_instances"] else 1
    if version == 1:
        del data["hunt_instances"]
    return {"format": "optpoke-backup", "version": version, "data": data}


def restore_backup_data(data: dict[str, list[dict]]) -> dict:
    """Reemplazar el progreso a partir de un respaldo en una transacción.

    Acepta campos y perfiles ausentes en respaldos antiguos, conserva los ids
    y valida tablas/columnas antes de borrar nada. Un error de integridad se
    propaga y revierte todos los cambios. Puede añadir bloqueos shiny iniciales
    faltantes sin sobrescribir elecciones explícitas.
    """
    # Older v1 backups had no save profiles. Do not invent any for Bank tasks.
    data.setdefault("game_saves", [])
    data.setdefault("hunt_instances", [])
    if set(data) != set(WRITABLE):
        raise InvalidBackup("El respaldo no tiene todas las tablas esperadas")
    for tab, items in data.items():
        for item in items:
            # Additive fields are optional in older version-1 backups.
            if tab == "hunts":
                item.setdefault("sos_chains", None)
                item.setdefault("radar_chains", None)
                cross = item.setdefault("dv_cross", None)
                if cross is not None and (
                    not isinstance(cross, str) or cross not in DV_CROSSES
                    or item.get("game") not in DV_GAMES
                    or item.get("probability") != DV_CROSSES[cross][1] / 512
                ):
                    raise InvalidBackup("Cruce de DVs inválido")
            if tab == "hunt_phases":
                item.setdefault("recorded_at", None)
                item.setdefault("attempts_by_save", None)
                item.setdefault("species", None)
                species = item["species"]
                if species is not None and (
                    not isinstance(species, str) or not species.strip()
                    or len(species) > 100
                ):
                    raise InvalidBackup("Especie de phase inválida")
                if item["attempts_by_save"] is not None:
                    try:
                        counts = json.loads(item["attempts_by_save"])
                    except (TypeError, ValueError) as exc:
                        raise InvalidBackup("Registro de phase inválido") from exc
                    if (not isinstance(counts, dict)
                            or any(not key.isdecimal() or type(n) is not int or n < 0
                                   for key, n in counts.items())
                            or sum(counts.values()) != item["at_attempt"]):
                        raise InvalidBackup("Intentos de phase inconsistentes")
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
        for table in ("hunt_instances", "hunt_phases", "hunts", "bank_tasks", "game_saves", "bank_game_status", "goals", "games", "import_history"):
            db.execute(f"DELETE FROM {table}")
        for tab in ("goals", "games", "game_saves", "bank_game_status", "bank_tasks", "hunts", "hunt_instances", "hunt_phases", "import_history"):
            items = data[tab]
            if items:
                columns = list(items[0])
                db.executemany(f"INSERT INTO {tab}({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})",
                               [[item[col] for col in columns] for item in items])
        if db.execute("""SELECT 1 FROM hunt_instances i JOIN hunts h ON h.id=i.hunt_id
                         JOIN game_saves s ON s.id=i.save_id GROUP BY h.id
                         HAVING SUM(i.attempts)>h.attempts OR MAX(s.game<>h.game)
                            OR MAX(typeof(i.attempts)<>'integer')""").fetchone():
            raise InvalidBackup("Partidas o intentos incompatibles con la cacería")
        for hunt in db.execute("SELECT * FROM hunts WHERE sos_chains IS NOT NULL OR radar_chains IS NOT NULL"):
            counts = {str(row["save_id"]): row["attempts"] for row in db.execute(
                "SELECT save_id, attempts FROM hunt_instances WHERE hunt_id=?", (hunt["id"],))}
            counts["0"] = hunt["attempts"] - sum(counts.values())
            try:
                chains = json.loads(hunt["sos_chains"] or hunt["radar_chains"])
            except (TypeError, ValueError) as exc:
                raise InvalidBackup("Cadena inválida") from exc
            if hunt["radar_chains"] is not None:
                if (hunt["sos_chains"] is not None or hunt["game"] not in radar.GAMES
                        or not sos.valid_breaks(chains, counts)):
                    raise InvalidBackup("Cadena de Poké Radar inválida")
            elif not sos.valid_chains(hunt["game"], chains, counts):
                raise InvalidBackup("Cadena SOS incompatible con la cacería")
        # Older backups predate curated locks; preserve user choices when seeding.
        seed_locked_shinies(db)
    return {"restored": True}
