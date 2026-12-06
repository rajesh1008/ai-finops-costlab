"""Chapter 10: price elasticity for an AI add-on whose cost rises with use. Constant-elasticity demand
Q = A * P**e (e < 0). With a constant cost per unit c, profit is maximised at P* = c * e / (1 + e) when
e < -1 (the Lerner condition (P - c) / P = -1 / e). All inputs are the caller's assumptions."""
import math
import random


def demand(a: float, e: float, price: float) -> float:
    return a * price ** e


def profit(a: float, e: float, price: float, unit_cost: float, fixed: float = 0.0) -> float:
    q = demand(a, e, price)
    return (price - unit_cost) * q - fixed


def optimal_price(e: float, unit_cost: float) -> float:
    if e >= -1:
        raise ValueError("no finite optimum when demand is inelastic (e >= -1)")
    return unit_cost * e / (1 + e)


def arc_elasticity(p1: float, q1: float, p2: float, q2: float) -> float:
    """Midpoint (arc) elasticity between two observed price points."""
    return ((q2 - q1) / ((q1 + q2) / 2)) / ((p2 - p1) / ((p1 + p2) / 2))


def fit_loglog(prices, quantities) -> tuple[float, float, float]:
    """Least squares on log Q = log A + e log P. Returns (e, standard error of e, A)."""
    x = [math.log(p) for p in prices]
    y = [math.log(q) for q in quantities]
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((xi - mx) ** 2 for xi in x)
    e = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y)) / sxx
    a = math.exp(my - e * mx)
    resid = [yi - (math.log(a) + e * xi) for xi, yi in zip(x, y)]
    se = math.sqrt(sum(r * r for r in resid) / (n - 2) / sxx)
    return e, se, a


def simulate_pilot(a: float, e: float, prices, noise_sd: float, seed: int = 11):
    rng = random.Random(seed)
    return [demand(a, e, p) * math.exp(rng.gauss(0, noise_sd)) for p in prices]


def cost_with_usage_response(base_cost: float, price: float, ref_price: float, usage_elasticity: float) -> float:
    """Cost per subscriber when heavier users stay at higher prices and lighter users leave: cost per
    remaining subscriber scales with (price / ref_price) ** usage_elasticity (positive = adverse selection)."""
    return base_cost * (price / ref_price) ** usage_elasticity
