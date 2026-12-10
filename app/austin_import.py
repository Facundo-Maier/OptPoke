"""Alias de compatibilidad para la importación AustinJohn en app.imports.austin."""
import sys

from .imports import austin

sys.modules[__name__] = austin
