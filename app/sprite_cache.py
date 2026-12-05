"""Compatibilidad para importaciones antiguas de la caché de sprites.

Ambas rutas nombran el mismo módulo: los consumidores que sustituyen el
descargador en pruebas siguen afectando la caché utilizada por la API.
"""
import sys

from .sprites import cache

sys.modules[__name__] = cache
