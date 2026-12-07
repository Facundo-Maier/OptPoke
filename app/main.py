"""Local JSON API + lightweight frontend. Run: uvicorn app.main:app --reload."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .db import GAMES, ROOT, connect, initialize
from .bank.home_reconciliation import (
    recalculate_goal_home as _recalculate_goal_home,
    update_bank_credit as _update_bank_credit,
)
from .backups.routes import router as backups_router
from .dex.routes import router as dex_router
from .games.order import GAME_ORDER
from .games.routes import router as games_router
from .hunts.routes import router as hunts_router
from .imports.routes import router as imports_router
from .sprites.routes import router as sprites_router

@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize()
    yield


app = FastAPI(title="Opt. Poke", version="0.1.99", description="Living Shiny Dex personal", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.include_router(hunts_router)
app.include_router(games_router)
app.include_router(sprites_router)
app.include_router(imports_router)
app.include_router(backups_router)
app.include_router(dex_router)


@app.get("/api/runtime")
def runtime():
    return {"demo": os.environ.get("OPTPOKE_DEMO") == "1"}


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "static" / "index.html")


def rows(result):
    return [dict(row) for row in result]


@app.get("/api/bank/goal-options")
def bank_goal_options(search: str = Query("", max_length=100),
                      shiny: bool | None = None):
    """Candidates are shown only when the user explicitly searches the Dex."""
    search = search.strip()
    if len(search) < 2:
        return {"items": []}
    conditions = ["(f.species LIKE ? OR f.form_name LIKE ? OR CAST(f.dex_number AS TEXT) LIKE ?)"]
    params: list = [f"%{search}%"] * 3
    if shiny is not None:
        conditions.append("g.shiny=?")
        params.append(int(shiny))
    with connect() as db:
        items = rows(db.execute(
            "SELECT g.id AS goal_id,g.form_key,g.shiny,f.species,f.form_name,f.dex_number "
            "FROM goals g JOIN pokemon_forms f ON g.form_key=f.form_key "
            "WHERE " + " AND ".join(conditions) +
            " ORDER BY f.dex_number,f.form_key LIMIT 40", params))
    return {"items": items}


@app.get("/api/bank")
def list_bank(game: str = "", search: str = "", pending: bool = True, save_id: int | None = Query(None, ge=0)):
    conditions = ["1=1"]
    params: list = []
    if game:
        conditions.append("t.game=?")
        params.append(game)
    if search:
        conditions.append("(t.pokemon LIKE ? OR t.form_name LIKE ? OR t.comments LIKE ?)")
        params.extend([f"%{search}%"] * 3)
    if pending: conditions.append("t.in_home<t.required")
    if save_id is not None:
        if save_id == 0:
            conditions.append("t.save_id IS NULL")
        else:
            conditions.append("t.save_id=?")
            params.append(save_id)
    with connect() as db:
        items = rows(db.execute(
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
            " ORDER BY t.game,t.source_row,t.id", params))
        statuses = rows(db.execute("SELECT * FROM bank_game_status ORDER BY game"))
    # Preserve the SQL order of tasks inside each game while grouping games
    # consistently with the catalog and save selectors.
    items.sort(key=lambda item: (GAME_ORDER.get(item["game"], len(GAMES)), item["game"]))
    statuses.sort(key=lambda item: (GAME_ORDER.get(item["game"], len(GAMES)), item["game"]))
    return {"items": items, "games": statuses}


class BankTaskCreate(BaseModel):
    game: str = Field(min_length=1, max_length=100)
    pokemon: str = Field(min_length=1, max_length=100)
    form_name: str | None = Field(default=None, max_length=100)
    comments: str = Field(default="", max_length=1000)
    shiny: bool = True
    ot_exception: bool = False
    required: int = Field(default=1, ge=1, le=999)
    caught: int = Field(default=0, ge=0, le=999)
    in_home: int = Field(default=0, ge=0, le=999)
    goal_id: int | None = Field(default=None, ge=1)
    save_id: int | None = Field(default=None, ge=1)
    ot_origin: Literal["unspecified", "own", "other"] = "unspecified"


class BankPatch(BaseModel):
    game: str | None = Field(default=None, min_length=1, max_length=100)
    pokemon: str | None = Field(default=None, min_length=1, max_length=100)
    form_name: str | None = Field(default=None, max_length=100)
    comments: str | None = Field(default=None, max_length=1000)
    shiny: bool | None = None
    ot_exception: bool | None = None
    required: int | None = Field(default=None, ge=1, le=999)
    caught: int | None = Field(default=None, ge=0, le=999)
    in_home: int | None = Field(default=None, ge=0, le=999)
    goal_id: int | None = Field(default=None, ge=1)
    save_id: int | None = Field(default=None, ge=1)
    ot_origin: Literal["unspecified", "own", "other"] | None = None


def _bank_task_values(db, values: dict):
    """Enforce consistency even when a linked task is edited later."""
    from .bank_links import _normalized, _form

    values = dict(values)
    values["game"] = values["game"].strip()
    values["pokemon"] = values["pokemon"].strip()
    values["form_name"] = (values["form_name"] or "").strip() or None
    values["comments"] = values["comments"].strip()
    # Saved profiles determine the game. Legacy Bank rows without a profile
    # retain their original game until explicitly assigned by the user.
    if values.get("save_id") is not None:
        saved = db.execute("SELECT game FROM game_saves WHERE id=?", (values["save_id"],)).fetchone()
        if not saved:
            raise HTTPException(422, "La partida seleccionada no existe")
        values["game"] = saved["game"]
    if not values["game"] or not values["pokemon"]:
        raise HTTPException(422, "Juego y Pokémon son obligatorios")
    if not (0 <= values["in_home"] <= values["caught"] <= values["required"]):
        raise HTTPException(422, "Debe cumplirse: en HOME ≤ capturados ≤ requeridos")
    values["shiny"] = int(values["shiny"])
    # Old clients/backup imports may still supply NOT as a boolean.
    # The explicit origin takes precedence; unspecified stays truly unknown.
    values["ot_exception"] = int(values["ot_origin"] == "other")
    if values["goal_id"] is not None:
        goal = db.execute(
            "SELECT g.shiny,f.species,f.form_name FROM goals g "
            "JOIN pokemon_forms f ON f.form_key=g.form_key WHERE g.id=?",
            (values["goal_id"],)).fetchone()
        if goal is None:
            raise HTTPException(422, "El objetivo de la Pokédex no existe")
        if goal["shiny"] != values["shiny"] or _normalized(goal["species"]) != _normalized(values["pokemon"]):
            raise HTTPException(422, "El vínculo debe ser de la misma especie y del mismo tipo shiny")
        if values["form_name"] and _form(goal["form_name"]) != _form(values["form_name"]):
            raise HTTPException(422, "La forma indicada no coincide con el objetivo vinculado")
    return values


@app.post("/api/bank", status_code=201)
def create_bank_task(data: BankTaskCreate):
    with connect() as db:
        input_values = data.model_dump()
        if input_values["ot_origin"] == "unspecified" and input_values["ot_exception"]:
            input_values["ot_origin"] = "other"  # Legacy POST payload.
        values = _bank_task_values(db, input_values)
        if values["save_id"] is not None:
            enabled = db.execute(
                "SELECT g.available FROM game_saves s JOIN games g ON g.name=s.game WHERE s.id=?",
                (values["save_id"],)).fetchone()
            if not enabled or not enabled["available"]:
                raise HTTPException(422, "Elegí una partida de un juego disponible")
        db.execute("INSERT OR IGNORE INTO bank_game_status(game) VALUES (?)", (values["game"],))
        columns = list(values)
        cur = db.execute(
            "INSERT INTO bank_tasks(" + ",".join(columns) + ") VALUES (" +
            ",".join("?" for _ in columns) + ")",
            [values[col] for col in columns])
        _update_bank_credit(db, cur.lastrowid)
        return dict(db.execute("SELECT * FROM bank_tasks WHERE id=?", (cur.lastrowid,)).fetchone())


@app.patch("/api/bank/{task_id}")
def update_bank(task_id: int, patch: BankPatch):
    provided = patch.model_dump(exclude_unset=True)
    with connect() as db:
        current = db.execute("SELECT * FROM bank_tasks WHERE id=?", (task_id,)).fetchone()
        if not current:
            raise HTTPException(404, "Tarea no encontrada")
        if not provided:
            return dict(current)
        if any(v is None for key, v in provided.items() if key not in {"goal_id", "form_name", "save_id"}):
            raise HTTPException(422, "Valor nulo no permitido")
        fields = ("game", "pokemon", "form_name", "comments", "shiny", "ot_exception",
                  "required", "caught", "in_home", "goal_id", "save_id", "ot_origin")
        combined = {key: provided.get(key, current[key]) for key in fields}
        if "ot_exception" in provided and "ot_origin" not in provided:
            combined["ot_origin"] = "other" if provided["ot_exception"] else "unspecified"
        normalized = _bank_task_values(db, combined)
        if normalized["game"] != current["game"] and current["source_row"] is not None:
            # The old import row is not valid provenance for a different game.
            db.execute("UPDATE bank_tasks SET source_row=NULL WHERE id=?", (task_id,))
        db.execute("INSERT OR IGNORE INTO bank_game_status(game) VALUES (?)", (normalized["game"],))
        db.execute("UPDATE bank_tasks SET " +
                   ", ".join(f"{field}=?" for field in fields) + " WHERE id=?",
                   [normalized[key] for key in fields] + [task_id])
        if normalized["in_home"] < current["imported_home_floor"]:
            # A corrected transfer can be recorded again later.
            db.execute("UPDATE bank_tasks SET imported_home_floor=? WHERE id=?",
                       (normalized["in_home"], task_id))
        _update_bank_credit(db, task_id, current["goal_id"])
        return dict(db.execute("SELECT * FROM bank_tasks WHERE id=?", (task_id,)).fetchone())


@app.delete("/api/bank/{task_id}", status_code=204)
def delete_bank_task(task_id: int):
    with connect() as db:
        task = db.execute("SELECT goal_id FROM bank_tasks WHERE id=?", (task_id,)).fetchone()
        if not task:
            raise HTTPException(404, "Tarea no encontrada")
        db.execute("DELETE FROM bank_tasks WHERE id=?", (task_id,))
        if task["goal_id"] is not None:
            _recalculate_goal_home(db, task["goal_id"])
    return Response(status_code=204)


class BankGamePatch(BaseModel):
    started: bool | None = None
    prepared: bool | None = None


@app.patch("/api/bank-games/{name}")
def update_bank_game(name: str, patch: BankGamePatch):
    provided = patch.model_dump(exclude_unset=True)
    if any(v is None for v in provided.values()): raise HTTPException(422, "Valor nulo no permitido")
    with connect() as db:
        if not db.execute("SELECT 1 FROM bank_game_status WHERE game=?", (name,)).fetchone():
            raise HTTPException(404, "Juego no encontrado")
        if provided:
            db.execute("UPDATE bank_game_status SET " + ", ".join(f"{col}=?" for col in provided) + " WHERE game=?",
                       [*[int(v) for v in provided.values()], name])
        return dict(db.execute("SELECT * FROM bank_game_status WHERE game=?", (name,)).fetchone())
