"""Local JSON API + lightweight frontend. Run: uvicorn app.main:app --reload."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .db import ROOT, initialize
from .bank.routes import router as bank_router
from .backups.routes import router as backups_router
from .dex.routes import router as dex_router
from .games.routes import router as games_router
from .hunts.routes import router as hunts_router
from .imports.routes import router as imports_router
from .sprites.routes import router as sprites_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Inicializar la base local antes de atender solicitudes; cerrar sin cambios."""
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
app.include_router(bank_router)


@app.get("/api/runtime")
def runtime():
    """Exponer al frontend si la instancia actual utiliza el modo demo."""
    return {"demo": os.environ.get("OPTPOKE_DEMO") == "1"}


@app.get("/", include_in_schema=False)
def home():
    """Servir el HTML principal de la aplicación local."""
    return FileResponse(ROOT / "static" / "index.html")
