"""Reglas de texto y correspondencia para vínculos explícitos Bank → Dex."""
from __future__ import annotations

import unicodedata


class InvalidBankValues(ValueError):
    """Datos de tarea inconsistentes con sus contadores, partida o vínculo."""


def normalized(value: str | None) -> str:
    """Igualar mayúsculas, acentos y espacios para comparar especies y formas."""
    value = unicodedata.normalize("NFKD", str(value or "").strip().casefold())
    return " ".join("".join(ch for ch in value if not unicodedata.combining(ch)).split())


def normalized_form(value: str | None) -> str:
    """Tratar denominaciones vacías o base como la misma forma."""
    name = normalized(value)
    return "" if name in {"", "base", "forma base", "normal"} else name


def validate(values: dict, save_game: str | None, goal: dict | None) -> dict:
    """Normalizar tarea y comprobar contadores, partida y vínculo Dex.

    Recibe la identidad de la partida/objetivo ya consultada por el servicio;
    no accede a SQLite ni modifica el diccionario original.
    """
    values = dict(values)
    values["game"] = values["game"].strip()
    values["pokemon"] = values["pokemon"].strip()
    values["form_name"] = (values["form_name"] or "").strip() or None
    values["comments"] = values["comments"].strip()
    if values.get("save_id") is not None:
        if save_game is None:
            raise InvalidBankValues("La partida seleccionada no existe")
        values["game"] = save_game
    if not values["game"] or not values["pokemon"]:
        raise InvalidBankValues("Juego y Pokémon son obligatorios")
    if not (0 <= values["in_home"] <= values["caught"] <= values["required"]):
        raise InvalidBankValues("Debe cumplirse: en HOME ≤ capturados ≤ requeridos")
    values["shiny"] = int(values["shiny"])
    # Un cliente antiguo puede enviar NOT como booleano; el origen explícito manda.
    values["ot_exception"] = int(values["ot_origin"] == "other")
    if values["goal_id"] is not None:
        if goal is None:
            raise InvalidBankValues("El objetivo de la Pokédex no existe")
        if goal["shiny"] != values["shiny"] or normalized(goal["species"]) != normalized(values["pokemon"]):
            raise InvalidBankValues("El vínculo debe ser de la misma especie y del mismo tipo shiny")
        if values["form_name"] and normalized_form(goal["form_name"]) != normalized_form(values["form_name"]):
            raise InvalidBankValues("La forma indicada no coincide con el objetivo vinculado")
    return values
