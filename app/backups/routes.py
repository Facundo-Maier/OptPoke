"""API HTTP de respaldos JSON v1 y v2 con instancias de cacería."""
from __future__ import annotations

import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .json_backup import InvalidBackup, export_backup_data, restore_backup_data

router = APIRouter()


@router.get("/api/backup")
def export_backup():
    """Enviar el respaldo con el nombre de descarga histórico."""
    return JSONResponse(export_backup_data(),
                        headers={"Content-Disposition": 'attachment; filename="optpoke-backup.json"'})


class BackupIn(BaseModel):
    format: Literal["optpoke-backup"]
    version: Literal[1, 2]
    data: dict[str, list[dict]]


@router.post("/api/backup")
def restore_backup(payload: BackupIn):
    """Verificar que los respaldos con instancias estén completos."""
    if (payload.version == 2) != ("hunt_instances" in payload.data):
        raise HTTPException(422, "Versión incompatible con las instancias de cacería")
    try:
        return restore_backup_data(payload.data)
    except InvalidBackup as exc:
        raise HTTPException(422, str(exc)) from exc
    except sqlite3.IntegrityError as exc:
        raise HTTPException(422, f"Respaldo inconsistente: {exc}") from exc
