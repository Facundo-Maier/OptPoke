"""SOS counts answered calls. https://bulbapedia.bulbagarden.net/wiki/SOS_Battle"""
from .probability import cumulative_probability

GAMES = ("Sun", "Moon", "Ultra Sun", "Ultra Moon")
BASE = 1 / 4096


def valid_chains(game, chains, counts):
    return game in GAMES and valid_breaks(chains, counts, require_charm=True)


def valid_breaks(chains, counts, require_charm=False):
    if not isinstance(chains, dict):
        return False
    if counts["0"] == 0 and len(counts) > 1 and "0" not in chains:
        counts.pop("0")
    if chains.keys() != counts.keys():
        return False
    for key, config in chains.items():
        if not isinstance(config, dict) or (require_charm and type(config.get("charm")) is not bool):
            return False
        ends = config.get("breaks")
        if not isinstance(ends, list) or any(type(n) is not int or not 0 < n <= counts[key] for n in ends):
            return False
        if ends != sorted(set(ends)):
            return False
    return True


def chain_rolls(game, length, charm):
    """Total rolls for allies 1..length, including the Gen VII counter rollover."""
    def rolls(n):
        return n + 4 * sum(max(0, n - threshold) for threshold in (10, 20, 30))

    extra = 2 * length if charm else 0
    if game in ("Sun", "Moon"):
        cycles, rest = divmod(length, 256)
        return extra + cycles * (rolls(255) + 1) + rolls(rest)
    return extra + rolls(length)


def total_rolls(game, config, attempts):
    start = total = 0
    for end in config["breaks"]:
        if end > attempts:
            break
        total += chain_rolls(game, end - start, config["charm"])
        start = end
    return total + chain_rolls(game, attempts - start, config["charm"])


def stats(game, config, attempts):
    length = attempts - (config["breaks"] or [0])[-1]
    current = chain_rolls(game, length, config["charm"])
    following = chain_rolls(game, length + 1, config["charm"]) - current
    return {
        "chain": length,
        "next_rolls": following,
        "next_probability": cumulative_probability(BASE, following),
        "cumulative": cumulative_probability(BASE, total_rolls(game, config, attempts)),
    }
