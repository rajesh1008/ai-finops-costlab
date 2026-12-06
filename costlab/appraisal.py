"""Chapters 3 and 25: investment appraisal (NPV, IRR, payback, benefits realisation) and capital allocation
across a portfolio of proposals under a build budget. Every input in the scripts is ASSUMED and labelled;
the functions are plain finance arithmetic on monthly cash flows."""
from itertools import combinations, product


def monthly_rate(annual: float) -> float:
    return (1 + annual) ** (1 / 12) - 1


def npv(annual_rate: float, flows: list) -> float:
    """flows[0] is today (month 0); flows[m] arrives at the end of month m."""
    r = monthly_rate(annual_rate)
    return sum(f / (1 + r) ** m for m, f in enumerate(flows))


def irr(flows: list, lo: float = -0.99, hi: float = 10.0) -> float | None:
    """Annual internal rate of return by bisection on the monthly flows; None if NPV does not change sign."""
    f = lambda a: npv(a, flows)
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def payback_month(flows: list, annual_rate: float = 0.0) -> int | None:
    r = monthly_rate(annual_rate)
    cum = 0.0
    for m, f in enumerate(flows):
        cum += f / (1 + r) ** m
        if cum >= 0 and m > 0:
            return m
    return None


def project_flows(build: float, monthly_net: float, months: int = 36, ramp=(0.4, 0.7)) -> list:
    """Build cost at month 0, then a net benefit that ramps over the first len(ramp) months."""
    flows = [-build]
    for m in range(1, months + 1):
        share = ramp[m - 1] if m - 1 < len(ramp) else 1.0
        flows.append(monthly_net * share)
    return flows


def realisation(planned: list, measured: list, realised: list) -> list:
    """Per month: (planned, measured, realised, cumulative realised / cumulative planned)."""
    out, cp, cr = [], 0.0, 0.0
    for p, m, r in zip(planned, measured, realised):
        cp += p
        cr += r
        out.append((p, m, r, cr / cp if cp else 0.0))
    return out


def expected_npv(p: dict, rate: float, months: int = 36) -> float:
    ok = npv(rate, project_flows(p["build"], p["net"], months))
    fail = -p["build"] + npv(rate, [0.0] + [p.get("fail_net", 0.0)] * months)
    return p["p"] * ok + (1 - p["p"]) * fail


def best_portfolio(projects: dict, budget: float, rate: float, months: int = 36):
    """Exact search over every subset whose build cost fits the budget; maximises expected NPV."""
    names = list(projects)
    best = ((), 0.0)
    for k in range(1, len(names) + 1):
        for combo in combinations(names, k):
            if sum(projects[n]["build"] for n in combo) <= budget:
                v = sum(expected_npv(projects[n], rate, months) for n in combo)
                if v > best[1]:
                    best = (combo, v)
    return best


def greedy(projects: dict, budget: float, key) -> tuple:
    chosen, spent = [], 0.0
    for n in sorted(projects, key=key, reverse=True):
        if spent + projects[n]["build"] <= budget:
            chosen.append(n)
            spent += projects[n]["build"]
    return tuple(chosen)


def loss_probability(projects: dict, combo, rate: float, months: int = 36) -> float:
    """Exact probability that the portfolio's NPV is below zero, over every success/failure outcome."""
    ok = {n: npv(rate, project_flows(projects[n]["build"], projects[n]["net"], months)) for n in combo}
    bad = {n: -projects[n]["build"] + npv(rate, [0.0] + [projects[n].get("fail_net", 0.0)] * months) for n in combo}
    prob = 0.0
    for outcome in product([True, False], repeat=len(combo)):
        pr, v = 1.0, 0.0
        for n, s in zip(combo, outcome):
            pr *= projects[n]["p"] if s else 1 - projects[n]["p"]
            v += ok[n] if s else bad[n]
        if v < 0:
            prob += pr
    return prob
