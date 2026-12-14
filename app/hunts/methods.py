"""Métodos disponibles y denominadores por juego, sin y con Shiny Charm."""

# https://www.serebii.net/swordshield/dynamaxadventures.shtml
METHODS = {
    "dynamax_adventures": {
        "name": "Dynamax Adventures",
        "games": {"Sword": (300, 100), "Shield": (300, 100)},
    },
}


def methods_for_game(game: str) -> list[dict]:
    options = [{"key": "custom", "name": "Personalizado"}]
    for key, method in METHODS.items():
        if game in method["games"]:
            normal, charm = method["games"][game]
            options.append({"key": key, "name": method["name"],
                            "denominator": normal, "charm_denominator": charm})
    return options
