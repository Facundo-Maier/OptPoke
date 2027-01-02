"""DPPt, four rings without capture bonus. https://bulbapedia.bulbagarden.net/wiki/Pok%C3%A9_Radar"""
from math import ceil, expm1, log1p, prod

GAMES = ("Diamond", "Pearl", "Platinum")
LIMIT = 40


def probability(chain):
    check = ceil(65535 / (8200 - min(chain, LIMIT) * 200)) / 65536
    return 1 - prod(1 - check * ring for ring in (.28, .48, .68, .88))


# Each encounter generates a set of patches. Further scans keep the chain at 40.
PREFIX = [0.0]
for length in range(1, LIMIT + 1):
    PREFIX.append(PREFIX[-1] + log1p(-probability(length)))


def log_failure(config, attempts):
    start = 0
    result = 0.0
    for end in [*config["breaks"], attempts]:
        length = min(end, attempts) - start
        result += PREFIX[min(length, LIMIT)] + max(0, length - LIMIT) * log1p(-probability(LIMIT))
        if end >= attempts:
            break
        start = end
    return result


def stats(config, attempts):
    length = attempts - (config["breaks"] or [0])[-1]
    return {"chain": min(length, LIMIT), "scans": max(0, length - LIMIT),
            "next_probability": probability(length + 1),
            "cumulative": -expm1(log_failure(config, attempts))}
