"""Operaciones de cacerías; cada escritura abre una sola transacción SQLite."""
from __future__ import annotations

import json
from math import expm1, prod

from . import radar, repository, sos
from .methods import DV_CROSSES, dv_name, methods_for_game
from ..games import repository as games
from .probability import cumulative_probability
from ..storage.connection import connect


class HuntError(Exception):
    """Error de una operación de cacería que la ruta traduce a HTTP."""


class HuntNotFound(HuntError):
    """La cacería solicitada no existe."""


class InvalidHuntChange(HuntError):
    """La operación solicitada contradice los contadores o campos existentes."""


def _phase_stats(hunt, phases):
    latest = phases[-1] if phases else None
    if not latest:
        if hunt["unknown_phases"]:
            return None, None
        return hunt["attempts"], hunt["cumulative"]
    count = hunt["attempts"] - latest["at_attempt"]
    if count < 0:
        return None, None
    if count == 0:
        return 0, 0.0
    rows = hunt["instances"]
    rates = {row["probability"] for row in rows if row["attempts"]}
    if len(rates) == 1 and not (hunt["sos_chains"] or hunt["radar_chains"]):
        return count, cumulative_probability(rates.pop(), count)
    if latest["at_attempt"] == 0:
        return count, hunt["cumulative"]
    if not latest["attempts_by_save"]:
        return count, None
    baseline = json.loads(latest["attempts_by_save"])
    deltas = [row["attempts"] - baseline.get(str(row["save_id"]), 0) for row in rows]
    if min(deltas) < 0 or sum(deltas) != count:
        return count, None
    if hunt["radar_chains"]:
        chains = json.loads(hunt["radar_chains"])
        failure = 0.0
        for row, delta in zip(rows, deltas):
            config = chains[str(row["save_id"])]
            failure += radar.log_failure(config, row["attempts"])
            failure -= radar.log_failure(config, row["attempts"] - delta)
        return count, -expm1(failure)
    if hunt["sos_chains"]:
        chains = json.loads(hunt["sos_chains"])
        rolls = 0
        for row, delta in zip(rows, deltas):
            config = chains[str(row["save_id"])]
            rolls += sos.total_rolls(hunt["game"], config, row["attempts"])
            rolls -= sos.total_rolls(hunt["game"], config, row["attempts"] - delta)
        return count, cumulative_probability(sos.BASE, rolls)
    return count, 1 - prod(1 - cumulative_probability(row["probability"], n)
                           for row, n in zip(rows, deltas))


def _with_instances(db, hunt):
    # El total histórico incluye los intentos que aún no tienen partida.
    rows = repository.instances(db, hunt["id"])
    remaining = hunt["attempts"] - sum(row["attempts"] for row in rows)
    if remaining or not rows:
        rows.append({"save_id": 0, "name": "Sin partida asignada",
                     "attempts": remaining, "probability": hunt["probability"]})
    hunt["instances"] = rows
    chains = json.loads(hunt["sos_chains"]) if hunt["sos_chains"] else None
    radar_data = json.loads(hunt["radar_chains"]) if hunt["radar_chains"] else None
    failure = 1.0
    for row in rows:
        if radar_data:
            row.update(radar.stats(radar_data[str(row["save_id"])], row["attempts"]))
        elif chains:
            row.update(sos.stats(hunt["game"], chains[str(row["save_id"])], row["attempts"]))
        else:
            row["cumulative"] = cumulative_probability(row["probability"], row["attempts"])
        failure *= 1 - row["cumulative"]
    hunt["cumulative"] = rows[0]["cumulative"] if len(rows) == 1 else 1 - failure
    phases = repository.list_phases(db, hunt["id"])
    hunt["phase_attempts"], hunt["phase_cumulative"] = _phase_stats(hunt, phases)
    hunt["phases"] = [{key: phase[key] for key in ("id", "at_attempt", "note", "species", "recorded_at")}
                      for phase in phases]
    return hunt


def list_hunts() -> list[dict]:
    """Listar cacerías con fases totales y probabilidad acumulada; no escribe."""
    with connect() as db:
        db.execute("BEGIN")
        hunts = repository.list_hunts(db)
        for hunt in hunts:
            hunt["recorded_phases"] += hunt["unknown_phases"]
            _with_instances(db, hunt)
    return hunts


def create_hunt(pokemon: str, game: str, method: str, probability: float | None,
                seconds_per_attempt: float | None, method_key: str | None = None,
                save_id: int | None = None, shiny_charm: bool = False,
                dv_cross: str | None = None) -> dict:
    """Fijar la tasa inicial y admitir altas antiguas con método de texto libre."""
    game = game.strip()
    method = method.strip()
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if save_id is not None:
            save = games.get_save(db, save_id)
            if not save or save["game"] != game:
                raise InvalidHuntChange("La partida debe pertenecer al juego elegido")
            shiny_charm = bool(save["shiny_charm"])
        if method_key is not None:
            if not games.get_game(db, game):
                raise InvalidHuntChange("Elegí un juego del catálogo")
            options = methods_for_game(game)
            rule = next((item for item in options if item["key"] == method_key), None)
            if not rule:
                raise InvalidHuntChange("Método incompatible con el juego")
            if method_key == "custom":
                method = method or rule["name"]
            elif method_key == "dv_breeding":
                if dv_cross not in DV_CROSSES:
                    raise InvalidHuntChange("Elegí un cruce de DVs compatible")
                method = dv_name(dv_cross)
                probability = DV_CROSSES[dv_cross][1] / 512
            else:
                method = rule["name"]
                probability = 1 / rule["charm_denominator" if shiny_charm else "denominator"]
        if probability is None:
            raise InvalidHuntChange("Indicá la probabilidad por intento")
        hunt = repository.create_hunt(db, pokemon.strip(), game, method, probability, seconds_per_attempt)
        if method_key == "dv_breeding":
            hunt = repository.update_hunt(db, hunt["id"], {"dv_cross": dv_cross})
        if method_key == "poke_radar":
            chains = {str(save_id or 0): {"breaks": []}}
            hunt = repository.update_hunt(db, hunt["id"], {"radar_chains": json.dumps(chains)})
        if method_key == "sos":
            chains = {str(save_id or 0): {"charm": shiny_charm, "breaks": []}}
            hunt = repository.update_hunt(db, hunt["id"], {"sos_chains": json.dumps(chains)})
        if save_id is not None:
            repository.add_instance(db, hunt["id"], save_id, 0, probability)
        return hunt


def delete_hunt(hunt_id: int) -> dict:
    with connect() as db:
        if not repository.delete_hunt(db, hunt_id):
            raise HuntNotFound("Cacería no encontrada")
    return {"deleted": hunt_id}


def add_instance(hunt_id: int, save_id: int, assign_history: bool) -> dict:
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        hunt = repository.get_hunt(db, hunt_id)
        if not hunt:
            raise HuntNotFound("Cacería no encontrada")
        save = games.get_save(db, save_id)
        if not save or (hunt["game"] and hunt["game"] != save["game"]):
            raise InvalidHuntChange("Elegí una partida del mismo juego")
        rows = repository.instances(db, hunt_id)
        if any(row["save_id"] == save_id for row in rows):
            raise InvalidHuntChange("La partida ya está vinculada")
        remaining = hunt["attempts"] - sum(row["attempts"] for row in rows)
        attempts = remaining if assign_history else 0
        probability = hunt["probability"]
        if hunt["sos_chains"]:
            chains = json.loads(hunt["sos_chains"])
            if attempts:
                config = chains.pop("0")
            else:
                config = {"charm": bool(save["shiny_charm"]), "breaks": []}
                probability = cumulative_probability(sos.BASE, 3 if config["charm"] else 1)
            chains[str(save_id)] = config
            hunt = repository.update_hunt(db, hunt_id, {"sos_chains": json.dumps(chains)})
        if hunt["radar_chains"]:
            chains = json.loads(hunt["radar_chains"])
            chains[str(save_id)] = chains.pop("0") if attempts else {"breaks": []}
            if not remaining:
                chains.pop("0", None)
            hunt = repository.update_hunt(db, hunt_id, {"radar_chains": json.dumps(chains)})
        if hunt["method"] == "Dynamax Adventures":
            rule = next((item for item in methods_for_game(save["game"])
                         if item["key"] == "dynamax_adventures"), None)
            if not rule:
                raise InvalidHuntChange("Juego incompatible con Dynamax Adventures")
            if not attempts:
                probability = 1 / rule["charm_denominator" if save["shiny_charm"] else "denominator"]
        if not hunt["game"]:
            hunt = repository.update_hunt(db, hunt_id, {"game": save["game"]})
        repository.add_instance(db, hunt_id, save_id, attempts, probability)
        return _with_instances(db, hunt)


def update_hunt(hunt_id: int, values: dict) -> dict:
    """Aplicar intentos absolutos o delta y devolver la cacería con probabilidad.

    Rechaza nulos, deltas combinados con intentos, resultados negativos e ids
    ausentes. La escritura y la lectura se realizan en una misma transacción.
    """
    values = dict(values)
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        old = repository.get_hunt(db, hunt_id)
        if not old:
            raise HuntNotFound("Cacería no encontrada")
        if any(value is None for value in values.values()):
            raise InvalidHuntChange("Valor nulo no permitido")
        delta = values.pop("delta", 0)
        reset = values.pop("reset_chain", False)
        chain_field = "radar_chains" if old["radar_chains"] else "sos_chains"
        if reset and old["radar_chains"] and old["status"] != "active":
            raise InvalidHuntChange("Activá la cacería para reiniciar la cadena")
        if reset and (not old[chain_field] or delta or "attempts" in values):
            raise InvalidHuntChange("El reinicio requiere una cadena sin cambios de intentos")
        if old["dv_cross"] and "probability" in values:
            raise InvalidHuntChange("La probabilidad depende del cruce de DVs")
        if old[chain_field] and "probability" in values:
            raise InvalidHuntChange("La probabilidad depende de la cadena")
        if "attempts" in values and delta:
            raise InvalidHuntChange("Elegí delta o attempts, no ambos")
        save_id = values.pop("save_id", None)
        if reset or delta or "attempts" in values or "probability" in values:
            rows = _with_instances(db, old)["instances"]
            if save_id is None and len(rows) == 1:
                save_id = rows[0]["save_id"]
            row = next((item for item in rows if item["save_id"] == save_id), None)
            if not row:
                raise InvalidHuntChange("Seleccioná la partida para registrar intentos")
            count = values.get("attempts", row["attempts"] + delta)
            if count != row["attempts"] and (
                old["status"] != "active" or values.get("status", "active") != "active"
            ):
                raise InvalidHuntChange("Activá la cacería para modificar los intentos")
            if count < 0:
                raise InvalidHuntChange("Los intentos no pueden ser negativos")
            if old[chain_field]:
                chains = json.loads(old[chain_field])
                config = chains[str(save_id)]
                config["breaks"] = [end for end in config["breaks"] if end <= count]
                if reset and row["chain"]:
                    config["breaks"].append(count)
                values[chain_field] = json.dumps(chains)
            values["attempts"] = old["attempts"] + count - row["attempts"]
            if values["attempts"] < old["attempts"] and any(
                    phase["at_attempt"] > values["attempts"]
                    for phase in repository.list_phases(db, hunt_id)):
                raise InvalidHuntChange("El total quedaría por debajo de una phase registrada")
            if save_id:
                probability = values.pop("probability", row["probability"])
                repository.update_instance(db, hunt_id, save_id, count, probability)
        if "shiny_found" in values:
            values["shiny_found"] = int(values["shiny_found"])
        updated = repository.update_hunt(db, hunt_id, values) if values else old
        return _with_instances(db, updated)


def add_phase(hunt_id: int, at_attempt: int, note: str,
              species: str | None = None) -> dict:
    """Registrar una fase con especie opcional y nota independiente.

    Valida la cacería y el intento, normaliza espacios de la especie y
    escribe dentro de una transacción. No cambia intentos ni probabilidades.
    """
    species = species.strip() or None if species is not None else None
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        hunt = repository.get_hunt(db, hunt_id)
        if not hunt:
            raise HuntNotFound("Cacería no encontrada")
        if at_attempt > hunt["attempts"]:
            raise InvalidHuntChange("La phase no puede estar en el futuro")
        snapshot = None
        rows = _with_instances(db, hunt)["instances"]
        if at_attempt == hunt["attempts"]:
            snapshot = json.dumps({row["save_id"]: row["attempts"] for row in rows})
        elif len(rows) == 1:
            snapshot = json.dumps({rows[0]["save_id"]: at_attempt})
        phase_id = repository.create_phase(db, hunt_id, at_attempt, note, snapshot, species)
        return {"id": phase_id, "at_attempt": at_attempt, "note": note, "species": species}


def delete_phase(hunt_id: int, phase_id: int) -> dict:
    with connect() as db:
        if not repository.delete_phase(db, hunt_id, phase_id):
            raise HuntNotFound("Phase no encontrada en esta cacería")
        return {"deleted": phase_id}


def remove_unknown_phase(hunt_id: int, expected: int) -> dict:
    with connect() as db:
        if not repository.remove_unknown_phase(db, hunt_id, expected):
            raise InvalidHuntChange("Revisá la cantidad actual de phases sin intento")
        return {"unknown_phases": expected - 1}


def list_phases(hunt_id: int) -> list[dict]:
    """Listar fases ordenadas; devolver lista vacía para un id inexistente."""
    with connect() as db:
        return repository.list_phases(db, hunt_id)
