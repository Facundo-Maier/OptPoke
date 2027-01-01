"""Métodos disponibles y denominadores por juego, sin y con Shiny Charm."""

from . import radar, sos

# https://www.serebii.net/swordshield/dynamaxadventures.shtml
METHODS = {
    "dynamax_adventures": {
        "name": "Dynamax Adventures",
        "games": {"Sword": (300, 100), "Shield": (300, 100)},
    },
}


def methods_for_game(game: str) -> list[dict]:
    options = [{"key": "custom", "name": "Personalizado"}]
    if game in radar.GAMES:
        odds = 1 / radar.probability(1)
        options.append({"key": "poke_radar", "name": "Poké Radar", "denominator": odds,
                        "charm_denominator": odds})
    if game in sos.GAMES:
        options.append({"key": "sos", "name": "SOS Hunt", "denominator": 4096,
                        "charm_denominator": 1 / sos.cumulative_probability(sos.BASE, 3)})
    for key, method in METHODS.items():
        if game in method["games"]:
            normal, charm = method["games"][game]
            options.append({"key": key, "name": method["name"],
                            "denominator": normal, "charm_denominator": charm})
    return options
