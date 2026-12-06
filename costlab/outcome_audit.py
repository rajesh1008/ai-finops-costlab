"""Chapter 3: explicitly scoped outcome estimates, calibration and contract credits.

All worked inputs are synthetic. Sampling intervals assume the specified design,
not reviewer correctness or complete financial attribution.
"""
from dataclasses import dataclass
from math import isfinite, sqrt
from statistics import NormalDist


def _counts(k: int, n: int) -> None:
    if type(k) is not int or type(n) is not int or n <= 0 or not 0 <= k <= n:
        raise ValueError('require integer counts 0 <= k <= n, n > 0')


def _prob(p: float) -> float:
    if not isfinite(p) or not 0 <= p <= 1:
        raise ValueError('probability outside [0,1]')
    return p


def wilson(k: int, n: int, confidence: float = .95) -> tuple[float, float]:
    """Binomial score interval; approximate for low sampling fractions of a finite list."""
    _counts(k, n)
    if not 0 < confidence < 1:
        raise ValueError('confidence outside (0,1)')
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    p = k/n
    a = 1 + z*z/n
    centre = (p + z*z/(2*n))/a
    half = z*sqrt(p*(1-p)/n + z*z/(4*n*n))/a
    return (0.0 if k == 0 else max(0.0, centre-half),
            1.0 if k == n else min(1.0, centre+half))


@dataclass(frozen=True)
class Stratum:
    population: int
    reviewed: int
    accepted: int


def stratified_rate(strata: list[Stratum]) -> tuple[float, float]:
    """Population-weighted estimate and design-based SE for independent SRSWOR strata.

    Every stratum must have >=2 sampled items unless fully enumerated. The variance
    estimate is not a reliable interval at boundary rates or for tiny samples.
    """
    if not strata:
        raise ValueError('empty population')
    for s in strata:
        _counts(s.accepted, s.reviewed)
        if type(s.population) is not int or s.population < s.reviewed:
            raise ValueError('invalid frame size')
        if s.reviewed < 2 and s.reviewed != s.population:
            raise ValueError('cannot estimate within-stratum variance from one review')
    N = sum(s.population for s in strata)
    estimate = variance = 0.0
    for s in strata:
        w = s.population/N
        p = s.accepted/s.reviewed
        estimate += w*p
        if s.reviewed != s.population:
            variance += w*w*(1-s.reviewed/s.population)*p*(1-p)/(s.reviewed-1)
    return estimate, sqrt(variance)


def adjusted_rate(observed: float, sensitivity: float, specificity: float) -> float:
    """Invert a fixed, transportable binary confusion matrix; not an interval."""
    q, se, sp = map(_prob, (observed, sensitivity, specificity))
    J = se+sp-1
    if J <= 1e-12:
        raise ValueError('judge not positively informative')
    p = (q+sp-1)/J
    if not -1e-12 <= p <= 1+1e-12:
        raise ValueError('observed rate incompatible with calibration')
    return min(1.0, max(0.0, p))


def credit_amount(billed: int, unit_price: float, dispute_rate: float, deductible: float = 0) -> float:
    """Illustrative contract with credit for estimated disputes ABOVE a deductible.

    Not a supplier entitlement or invoice posting. A trigger with retroactive full
    credit is a different contract.
    """
    _counts(0, billed)
    if not isfinite(unit_price) or unit_price < 0:
        raise ValueError('invalid rate')
    return billed*unit_price*max(0.0, _prob(dispute_rate)-_prob(deductible))
