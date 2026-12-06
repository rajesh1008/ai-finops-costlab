"""Chapter 17: an agent run as a branching process.

Each step (node) costs c. A node spawns a random number of follow-up steps with mean b. When b < 1 the run
ends with probability one and the expected number of nodes is 1 / (1 - b), so the expected cost is c / (1 - b).
Two shapes with the same mean are compared: a sequential agent (each step continues with probability b,
geometric total) and a fan-out agent (each step spawns Poisson(b) children, Borel total). The arithmetic
is exact; the simulations are seeded and labelled as simulations.
"""
from __future__ import annotations
import math
import random


def expected_nodes(b: float) -> float:
    if not 0 <= b < 1:
        raise ValueError("expected size is finite only for 0 <= b < 1")
    return 1 / (1 - b)


def expected_cost(c: float, b: float) -> float:
    return c * expected_nodes(b)


def variance_nodes(b: float, offspring_var: float) -> float:
    """Var(T) = sigma^2 / (1 - b)^3 for a Galton-Watson total progeny with offspring mean b, variance sigma^2."""
    return offspring_var / (1 - b) ** 3


def geometric_pmf(n: int, b: float) -> float:
    """Sequential agent: P(T = n) = (1 - b) * b**(n - 1)."""
    return (1 - b) * b ** (n - 1)


def borel_pmf(n: int, b: float) -> float:
    """Fan-out agent with Poisson(b) children per node: P(T = n) = exp(-b n) (b n)^(n-1) / n!  (Borel)."""
    return math.exp(-b * n + (n - 1) * math.log(b * n) - math.lgamma(n + 1))


def tail(pmf, b: float, n: int) -> float:
    """P(T > n)."""
    return max(0.0, 1 - sum(pmf(k, b) for k in range(1, n + 1)))


def capped_expected_nodes(pmf, b: float, cap: int) -> float:
    """E[min(T, cap)]: what a run costs on average when the controller stops it at `cap` nodes."""
    return sum(min(k, cap) * pmf(k, b) for k in range(1, cap)) + cap * tail(pmf, b, cap - 1)


def spend_share_above(pmf, b: float, n: int, horizon: int = 5000) -> float:
    """Share of expected spend carried by runs larger than n nodes (uncapped)."""
    total = expected_nodes(b)
    below = sum(k * pmf(k, b) for k in range(1, n + 1))
    return 1 - below / total


def quantile(pmf, b: float, q: float, limit: int = 100000) -> int:
    acc = 0.0
    for k in range(1, limit):
        acc += pmf(k, b)
        if acc >= q:
            return k
    return limit


def simulate(b: float, c: float, runs: int, shape: str = "fanout", cap: int | None = None, seed: int = 17):
    """Seeded simulation of run costs. shape is 'fanout' (Poisson children) or 'sequential' (continue w.p. b).
    Returns a list of (nodes, capped) per run."""
    rng = random.Random(seed)
    out = []
    for _ in range(runs):
        pending, nodes, capped = 1, 0, False
        while pending:
            if cap is not None and nodes >= cap:
                capped = True
                break
            pending -= 1
            nodes += 1
            if shape == "sequential":
                pending += 1 if rng.random() < b else 0
            else:
                # Poisson(b) by inversion; b is small so this is cheap
                k, p, u = 0, math.exp(-b), rng.random()
                s = p
                while u > s:
                    k += 1
                    p *= b / k
                    s += p
                pending += k
        out.append((nodes, capped))
    return out


def stopping_step(hazards: list[float], value: float, step_cost: float) -> int:
    """Myopic utility stop: continue to step k while hazard_k * value >= step_cost, where hazard_k is the chance
    that step k finishes the task given that it has not finished yet. Returns the number of steps allowed."""
    for k, h in enumerate(hazards, start=1):
        if h * value < step_cost:
            return k - 1
    return len(hazards)


def run_value(hazards: list[float], value: float, step_cost: float, max_steps: int) -> dict:
    """Expected cost, expected value and success probability for a policy that stops after max_steps."""
    alive, cost, success = 1.0, 0.0, 0.0
    for h in hazards[:max_steps]:
        cost += alive * step_cost
        success += alive * h
        alive *= 1 - h
    return {"cost": cost, "success": success, "value": success * value, "net": success * value - cost}
