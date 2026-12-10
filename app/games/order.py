"""Orden estable del catálogo de juegos, compartido con los selectores Bank."""
from ..storage.catalog_seed import GAMES

# El catálogo se agrupa por generación; los juegos ajenos quedan al final.
GAME_ORDER = {game: position for position, game in enumerate(GAMES)}


def game_sort_key(game: str) -> tuple[int, str]:
    """Devolver la posición del catálogo y el nombre como desempate."""
    return GAME_ORDER.get(game, len(GAMES)), game
