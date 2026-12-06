"""Alias de compatibilidad para el lector XLSX en app.imports.xlsx_reader."""
import sys

from .imports import xlsx_reader

sys.modules[__name__] = xlsx_reader
