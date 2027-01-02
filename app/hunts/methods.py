"""Métodos disponibles y denominadores por juego, sin y con Shiny Charm."""

from . import radar, sos

# Gen II: https://bulbapedia.bulbagarden.net/wiki/Shiny_Pok%C3%A9mon
# Defense 10, Special 2/10: 1/2 Special x 1/16 Speed x eligible Attack DVs / 16.
# Without Ditto the opposite-sex parent supplies DVs. For 12.5% female
# species both female Attack values (0, 1) are incompatible with shininess.
DV_METHOD = "Cría con DVs"
DV_CROSSES = {
    "ditto": ("Ditto", 8),
    "female_125": ("Madre · especie con 12,5 % hembras", 8),
    "female_25": ("Madre · especie con 25 % hembras", 6),
    "male_25": ("Padre · especie con 25 % hembras", 2),
    "equal": ("Madre o padre · especie 50/50", 4),
    "female_75": ("Madre · especie con 75 % hembras", 2),
    "male_75": ("Padre · especie con 75 % hembras", 6),
    "male_100": ("Padre · especie solo hembra", 8),
}


def dv_name(key):
    return f"{DV_METHOD} · {DV_CROSSES[key][0]}"


DV_GAMES = ("Gold", "Silver", "Crystal")

# https://www.serebii.net/swordshield/dynamaxadventures.shtml
METHODS = {
    "dynamax_adventures": {
        "name": "Dynamax Adventures",
        "games": {"Sword": (300, 100), "Shield": (300, 100)},
    },
}


def methods_for_game(game: str) -> list[dict]:
    options = [{"key": "custom", "name": "Personalizado"}]
    if game in DV_GAMES:
        options.append({"key": "dv_breeding", "name": DV_METHOD,
                        "crosses": [{"key": key, "name": name, "denominator": 512 / eligible}
                                    for key, (name, eligible) in DV_CROSSES.items()]})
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
