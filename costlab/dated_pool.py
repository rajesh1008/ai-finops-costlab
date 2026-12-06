"""Synthetic effective-dated pool allocation, with exact arithmetic and one final cent split."""
from fractions import Fraction
from .attribution_history import split_cents


def allocate_period(cents: int, segments: list[tuple[int, dict[str, int]]]) -> dict[str, int]:
    """Allocate a uniform daily pool by days and within-segment weights; round only once.

    Does not infer actual daily spend or authorise the policy. Segment completeness is caller-owned.
    """
    if type(cents) is not int or cents < 0 or not segments:
        raise ValueError('invalid pool')
    exact = {}
    days = 0
    for n, weights in segments:
        if type(n) is not int or n <= 0 or not weights or any(
            not k or type(w) is not int or w < 0 for k, w in weights.items()
        ) or not sum(weights.values()):
            raise ValueError('invalid segment')
        days += n
        for k, w in weights.items():
            exact[k] = exact.get(k, Fraction(0)) + Fraction(n*w, sum(weights.values()))
    from math import lcm
    scale = lcm(*(v.denominator for v in exact.values()))
    return split_cents(cents, {k: int(v*scale) for k,v in exact.items()})
