"""Illustrative incident planning: expected loss is not a tail reserve.

Conditional on a stationary Poisson count and deterministic incremental severity.
Not a fitted production loss distribution or an accounting provision.
"""
from dataclasses import dataclass
from math import isfinite
from scipy.stats import poisson, chi2


@dataclass(frozen=True)
class Reserve:
    rate: float
    expected_loss: float
    quantile_count: int
    quantile_loss: float
    probability_above_expected: float


def rate_interval(count: int, exposure: float, confidence: float = .95) -> tuple[float, float]:
    """Equal-tailed exact Poisson rate interval, with exposure in months."""
    if type(count) is not int or count < 0:
        raise ValueError("count must be a nonnegative integer")
    if not isfinite(exposure) or exposure <= 0 or not 0 < confidence < 1:
        raise ValueError("positive exposure and confidence strictly between 0 and 1 required")
    alpha = 1 - confidence
    lower = 0.0 if count == 0 else chi2.ppf(alpha / 2, 2 * count) / (2 * exposure)
    upper = chi2.ppf(1 - alpha / 2, 2 * (count + 1)) / (2 * exposure)
    return float(lower), float(upper)


def incident_reserve(rate: float, severity: float, confidence: float = .95) -> Reserve:
    """One-month conditional quantile; severity is fixed incremental loss per event."""
    if not all(isfinite(v) and v >= 0 for v in (rate, severity)) or not 0 < confidence < 1:
        raise ValueError("finite nonnegative rate/severity and confidence in (0,1) required")
    expected = rate * severity
    n = int(poisson.ppf(confidence, rate))
    tail = float(poisson.sf(rate, rate)) if severity > 0 else 0.0
    return Reserve(rate, expected, n, n * severity, tail)
