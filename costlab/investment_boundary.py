"""Chapter 3: prospective investment with separate benefit and cost ramps.

Inputs are assumptions, not observations. Month 0 is incremental implementation
cash; month-end operating flows exclude sunk cost and financing cash flows.
The benefit fraction represents the attributable, cash-realised share only
when gross_benefit itself is a defensible gross cash benefit opportunity.
"""
from math import isfinite
from collections.abc import Sequence


def _nonnegative(x: float, label: str) -> float:
    if isinstance(x, bool) or not isfinite(x) or x < 0:
        raise ValueError(f"{label} must be finite and nonnegative")
    return float(x)


def _weights(ramp: Sequence[float], annual_rate: float) -> tuple[tuple[float, ...], tuple[float, ...]]:
    if isinstance(annual_rate, bool) or not isfinite(annual_rate) or annual_rate <= -1:
        raise ValueError("annual effective discount rate must exceed -1")
    shares = tuple(_nonnegative(s, "ramp share") for s in ramp)
    if not shares or any(s > 1 for s in shares):
        raise ValueError("ramp must contain at least one share in [0, 1]")
    return shares, tuple((1 + annual_rate) ** (-m / 12) for m in range(1, len(shares) + 1))


def cash_flows(build: float, gross_benefit: float, fixed_cost: float,
               variable_cost: float, ramp: Sequence[float], *,
               realised_fraction: float = 1.0) -> list[float]:
    """Full fixed run cost each month, variable cost scales with active volume.

    Assumes the same ramp for gross benefit opportunity and variable activity.
    No terminal value, tax, or working-capital movement is included.
    """
    build, gross_benefit, fixed_cost, variable_cost = (
        _nonnegative(x, name) for x, name in zip(
            (build, gross_benefit, fixed_cost, variable_cost),
            ("build", "benefit", "fixed cost", "variable cost")))
    q = _nonnegative(realised_fraction, "realised fraction")
    if q > 1:
        raise ValueError("realised fraction exceeds one")
    shares, _ = _weights(ramp, 0)
    return [-build] + [s * (q * gross_benefit - variable_cost) - fixed_cost for s in shares]


def break_even_gross_benefit(build: float, fixed_cost: float, variable_cost: float,
                             ramp: Sequence[float], annual_rate: float, *,
                             realised_fraction: float = 1.0) -> float | None:
    """Full-use monthly gross opportunity required for NPV >= 0.

    None means no positive discounted benefit exposure; if both sides are
    zero, zero is already sufficient. Fractions greater than one are rejected.
    """
    build, fixed_cost, variable_cost = (_nonnegative(x, n) for x, n in zip(
        (build, fixed_cost, variable_cost), ("build", "fixed cost", "variable cost")))
    q = _nonnegative(realised_fraction, "realised fraction")
    if q > 1:
        raise ValueError("realised fraction exceeds one")
    shares, discounts = _weights(ramp, annual_rate)
    exposure = sum(s * d for s, d in zip(shares, discounts))
    pv_cost = build + fixed_cost * sum(discounts) + variable_cost * exposure
    denominator = q * exposure
    if denominator == 0:
        return 0.0 if pv_cost == 0 else None
    return pv_cost / denominator
