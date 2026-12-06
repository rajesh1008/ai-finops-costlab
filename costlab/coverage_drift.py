"""Conditional fixed-pool tagging transitions; not a forecast of accepted ownership."""
from decimal import Decimal


def fraction(value):
    d = Decimal(str(value))
    if not d.is_finite() or not 0 <= d <= 1:
        raise ValueError('fraction must be finite and in [0, 1]')
    return d


def project(untagged, drift, cleanup, months):
    """Drift acts on tagged share, then cleanup on the entire resulting backlog."""
    u, d, c = map(fraction, (untagged, drift, cleanup))
    if type(months) is not int or months < 0:
        raise ValueError('months must be a nonnegative integer')
    values = [u]
    for _ in range(months):
        u = (1-c)*(u+d*(1-u))
        values.append(u)
    return values


def equilibrium(drift, cleanup):
    d, c = map(fraction, (drift, cleanup))
    denominator = c + d*(1-c)
    return d*(1-c)/denominator if denominator else None


def minimum_cleanup(drift, target_coverage):
    """Minimum cleanup for stationary coverage, not a finite-time guarantee."""
    d, t = map(fraction, (drift, target_coverage))
    return d*t/(1-t+d*t) if d else Decimal(0)
