"""Chapter 19: the value of information for an evaluation (expected value of perfect and of sample information
under a normal prior). Chapter 7: what a red-team campaign costs and what it is worth, as a search for latent
vulnerabilities. Closed-form arithmetic; every parameter is ASSUMED and passed in by the scripts."""
import math


def _phi(z: float) -> float:
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def _Phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def e_max0(mean: float, sd: float) -> float:
    """E[max(0, X)] for X ~ Normal(mean, sd)."""
    if sd <= 0:
        return max(mean, 0.0)
    z = mean / sd
    return mean * _Phi(z) + sd * _phi(z)


def switch_value(saving: float, loss_per_point: float, mu: float, sd: float) -> tuple:
    """Net monthly value of switching = saving - loss_per_point * d, with the quality drop d ~ Normal(mu, sd).
    Returns (value acting now on the prior, value with perfect information, EVPI), all per month."""
    m, s = saving - loss_per_point * mu, loss_per_point * sd
    now = max(m, 0.0)
    perfect = e_max0(m, s)
    return now, perfect, perfect - now


def evsi(n: int, saving: float, loss_per_point: float, mu: float, sd: float, case_sd: float) -> float:
    """Expected value of sample information per month from n paired cases, each measuring the drop with noise
    case_sd (in points). The posterior mean is Normal(mu, sqrt(sd^2 - posterior variance)) before sampling."""
    if n <= 0:
        return 0.0
    post_var = 1 / (1 / sd ** 2 + n / case_sd ** 2)
    pre_sd = math.sqrt(max(sd ** 2 - post_var, 0.0))
    m = saving - loss_per_point * mu
    return e_max0(m, loss_per_point * pre_sd) - max(m, 0.0)


def best_sample(saving, loss_per_point, mu, sd, case_sd, cost_per_case, fixed, months, grid) -> tuple:
    rows = [(n, evsi(n, saving, loss_per_point, mu, sd, case_sd) * months - (fixed + cost_per_case * n if n else 0.0)) for n in grid]
    return max(rows, key=lambda r: r[1]), rows


def campaign(n: int, vulns: list, fix_rate: float, attempt_usd: float, fixed_usd: float) -> dict:
    """vulns: list of (per-attempt chance of finding it, expected annual loss if it stays unfound)."""
    found = [1 - (1 - p) ** n for p, _ in vulns]
    value = sum(f * loss * fix_rate for f, (_, loss) in zip(found, vulns))
    cost = fixed_usd + n * attempt_usd
    return dict(n=n, found=found, value=value, cost=cost, net=value - cost)


def attempt_cost(attacker: float, target: float, judge: float, review_share: float, review_usd: float) -> float:
    return attacker + target + judge + review_share * review_usd
