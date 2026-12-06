"""Chapter 20: real options on a binomial lattice. The value of waiting before a commitment, and of a portability
layer that allows a switch when a rival's price falls. Every parameter is ASSUMED and passed in."""
import math


def lattice(s0, vol_annual, months, drift_annual=0.0):
    """Monthly recombining lattice for a relative price s (rival price / incumbent price, or the market price
    index). Returns (u, d, p) for the up and down factors and the up probability."""
    dt = 1 / 12
    u = math.exp(vol_annual * math.sqrt(dt))
    d = 1 / u
    p = (math.exp(drift_annual * dt) - d) / (u - d)
    return u, d, p


def switch_option(spend_month, s0, vol, months, switch_cost, threshold=1.0, rate=0.10, drift=0.0):
    """Value now of the right, at any month, to move spend to a rival whose relative price is s, paying
    switch_cost once; after a switch the saving (1 - s_t) * spend accrues to the horizon (s frozen at the switch
    price, a simplification). Backward induction; compare with the static expected value of switching now."""
    u, d, p = lattice(s0, vol, months, drift)
    disc = math.exp(-rate / 12)
    def pv_saving(s, t):                                 # saving from t to the horizon if switched at price s
        left = months - t
        ann = sum(disc ** k for k in range(left))
        return (1 - s) * spend_month * ann - switch_cost
    vals = [max(pv_saving(s0 * u ** j * d ** (months - j), months), 0.0) for j in range(months + 1)]
    for t in range(months - 1, -1, -1):
        vals = [max(pv_saving(s0 * u ** j * d ** (t - j), t), disc * (p * vals[j + 1] + (1 - p) * vals[j]))
                for j in range(t + 1)]
    return vals[0], max(pv_saving(s0, 0), 0.0)


def usage_paths(u0, vol_annual, months, n_paths=20_000, seed=20, drift_annual=0.0, jump_month=None,
                jump_prob=0.0, jump_factor=1.0):
    """Monthly usage (list-price dollars) on a lognormal random walk, with an optional one-off event: from
    jump_month on, with probability jump_prob, usage is multiplied by jump_factor (a migration to a cheaper
    model, say, whose outcome is known at that month). Returns an array [paths, months+1]."""
    import numpy as np
    rng = np.random.default_rng(seed)
    s = vol_annual / math.sqrt(12)
    steps = rng.normal(drift_annual / 12 - s * s / 2, s, (n_paths, months))
    out = u0 * np.exp(np.concatenate([np.zeros((n_paths, 1)), np.cumsum(steps, axis=1)], axis=1))
    if jump_month is not None:
        hit = rng.random(n_paths) < jump_prob
        out[hit, jump_month:] *= jump_factor
    return out


def _best_commit(u, discount, disc):
    """u: [paths, term] usage. A monthly commitment C costs (1 - discount) * C and covers usage up to C; the
    saving against list in a month is min(u, C) - (1 - discount) * C. Returns (best C, expected PV saving)."""
    import numpy as np
    w = disc ** np.arange(u.shape[1])
    grid = np.quantile(u, np.linspace(0.0, 0.95, 96))
    best = (0.0, 0.0)
    for c in grid:
        v = float(np.mean(((np.minimum(u, c) - (1 - discount) * c) * w).sum(axis=1)))
        if v > best[1]:
            best = (float(c), v)
    return best


def wait_option(paths, discount, term, wait, rate=0.10, buckets=20):
    """Commit now for months 1..term, or wait `wait` months, see usage, then commit for the next `term` months
    at a level chosen for that observed usage. Returns (C now, PV now, PV after waiting, value of waiting).
    Both PVs are savings against list price; the wait forgoes the discount during the wait."""
    import numpy as np
    disc = math.exp(-rate / 12)
    c_now, v_now = _best_commit(paths[:, 1:term + 1], discount, disc)
    seen = paths[:, wait]
    edges = np.quantile(seen, np.linspace(0, 1, buckets + 1))
    v_wait = 0.0
    for b in range(buckets):
        m = (seen >= edges[b]) & (seen <= edges[b + 1]) if b == buckets - 1 else (seen >= edges[b]) & (seen < edges[b + 1])
        _, v = _best_commit(paths[m, wait + 1:wait + term + 1], discount, disc)
        v_wait += m.mean() * v * disc ** wait
    return c_now, v_now, v_wait, v_wait - v_now
