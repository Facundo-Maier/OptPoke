"""API de vista previa y confirmación de Excel AustinJohn."""
from typing import Literal

from fastapi import APIRouter, HTTPException, Request

from ..austin_import import build_austin_plan, apply_austin_plan

router = APIRouter()


@router.post("/api/austin/preview")
async def preview_austin(request: Request, mode: Literal["merge", "replace"] = "merge",
                         source: Literal["shiny", "normal"] | None = None):
    """Validar tamaño y Excel, y mostrar cambios sin escribir progreso."""
    if request.headers.get("content-length") and int(request.headers["content-length"]) > 12_000_000:
        raise HTTPException(413, "El Excel supera los 12 MB")
    payload = await request.body()
    try:
        plan = build_austin_plan(payload, mode, source)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"digest": plan["digest"], "mode": mode, "sheets": plan.get("sheets", []), "counts": plan["counts"],
            "changes": plan["changes"][:30], "warnings": plan["warnings"],
            "warnings_total": plan["warnings_total"]}


@router.post("/api/austin/apply")
async def apply_austin(request: Request, digest: str, mode: Literal["merge", "replace"] = "merge",
                       source: Literal["shiny", "normal"] | None = None):
    """Releer el Excel y aplicar el plan solo si coincide con la vista previa."""
    if request.headers.get("content-length") and int(request.headers["content-length"]) > 12_000_000:
        raise HTTPException(413, "El Excel supera los 12 MB")
    payload = await request.body()
    try:
        plan = build_austin_plan(payload, mode, source)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if digest != plan["digest"]:
        raise HTTPException(409, "El archivo cambió desde la vista previa; volvé a revisarlo")
    return apply_austin_plan(plan)
