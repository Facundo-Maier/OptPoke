"""Alias de compatibilidad para los importadores históricos en app.imports.legacy."""
import sys

from .imports import legacy

sys.modules[__name__] = legacy
