"""Chapter 11: routing as a linear programme, and choosing a model with a bandit. Chapter 9: capacity under
uncertain demand, reserved against on-demand, with expected cost and CVaR. Every parameter is ASSUMED."""
import numpy as np
from scipy.optimize import linprog


def route_lp(volumes, cost, acc, target, cap=None):
    """volumes[c]; cost[m] per request; acc[c][m]; minimise spend so that mean accuracy >= target.
    cap: optional {model index: max requests}. Returns (spend, shares[c][m], dual $ per accuracy point)."""
    C, M = len(volumes), len(cost)
    V = sum(volumes)
    c = np.array([volumes[i] * cost[m] for i in range(C) for m in range(M)])
    A_ub = [[-volumes[i] * acc[i][m] / V for i in range(C) for m in range(M)]]
    b_ub = [-target]
    if cap:
        for m, lim in cap.items():
            A_ub.append([volumes[i] if mm == m else 0 for i in range(C) for mm in range(M)])
            b_ub.append(lim)
    A_eq = [[1 if i == k else 0 for i in range(C) for m in range(M)] for k in range(C)]
    r = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=[1] * C, bounds=(0, 1), method="highs")
    if not r.success:
        return None, None, None
    dual = -r.ineqlin.marginals[0] / 100          # dollars per percentage point of mean accuracy
    return r.fun, r.x.reshape(C, M), dual


def bandit(p_true, cost, value, n, policy, seed, explore=300):
    """Choose a model per request; reward = value if correct, less its cost. policy 'thompson' or 'ab'
    (equal split for `explore` requests, then the best observed). Returns total reward."""
    rng = np.random.default_rng(seed)
    K = len(p_true)
    a, b = np.ones(K), np.ones(K)
    total = 0.0
    for t in range(n):
        if policy == "thompson":
            k = int(np.argmax(rng.beta(a, b) * value - np.array(cost)))
        elif t < explore:
            k = t % K
        else:
            k = int(np.argmax(a / (a + b) * value - np.array(cost)))
        ok = rng.random() < p_true[k]
        a[k] += ok; b[k] += 1 - ok
        total += value * ok - cost[k]
    return total


def capacity(reserve, peak_gpus, r_rate, od_rate, peak_hours=220, offpeak_share=0.5):
    """Monthly cost per demand sample. Busy hours need peak_gpus; the other 730 - peak_hours hours need
    offpeak_share of that. Reserved GPUs are paid all 730 hours; any shortfall is bought on demand."""
    off = peak_gpus * offpeak_share
    od = np.maximum(peak_gpus - reserve, 0) * peak_hours + np.maximum(off - reserve, 0) * (730 - peak_hours)
    return reserve * r_rate * 730 + od * od_rate


def cvar(x, q=0.95):
    s = np.sort(x)
    return s[int(q * len(s)):].mean()
