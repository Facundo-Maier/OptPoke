"""API HTTP de sprites; conserva el origen, bytes y errores del caché local."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from ..sprite_cache import (
    cached_image, cached_variety, cache_status, InvalidSpriteSource,
    MissingRemoteSprite, RemoteSpriteUnavailable,
)

router = APIRouter()


@router.get("/api/sprites/image", include_in_schema=False)
def sprite_image(url: str):
    """Servir los bytes exactos de una imagen permitida o traducir errores a HTTP."""
    try:
        data, media_type = cached_image(url)
        return Response(data, media_type=media_type,
                        headers={"Cache-Control": "private, max-age=2592000"})
    except InvalidSpriteSource as exc:
        raise HTTPException(400, str(exc)) from exc
    except MissingRemoteSprite as exc:
        raise HTTPException(404, "Esta imagen no existe en la fuente") from exc
    except RemoteSpriteUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc


@router.get("/api/sprites/variety/{key}", include_in_schema=False)
def sprite_variety(key: str):
    """Servir metadatos de variedad de la caché o el proveedor permitido."""
    try:
        return cached_variety(key)
    except InvalidSpriteSource as exc:
        raise HTTPException(400, str(exc)) from exc
    except MissingRemoteSprite as exc:
        raise HTTPException(404, "Variedad no encontrada") from exc
    except RemoteSpriteUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc


@router.get("/api/sprites/cache-status")
def sprite_cache_status():
    """Exponer recuentos de imágenes, faltantes, variedades y modo sin conexión."""
    return cache_status()
