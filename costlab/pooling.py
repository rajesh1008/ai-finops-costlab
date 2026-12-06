"""Chapter 9: partial pooling of per-tenant cost per request (empirical Bayes, normal-normal). A tenant with few
requests gets an estimate pulled towards the population mean in proportion to how noisy its own mean is.
Simulated tenants only; every parameter is ASSUMED and passed in."""
import numpy as np


def simulate(n_tenants=200, mu=0.040, tau=0.010, sigma=0.060, seed=4, min_req=5, max_req=20_000):
    """True tenant means ~ Normal(mu, tau); requests per tenant log-uniform; each request's cost has
    spread sigma around its tenant's mean. Returns (true means, request counts, observed means)."""
    rng = np.random.default_rng(seed)
    true = rng.normal(mu, tau, n_tenants)
    n = np.exp(rng.uniform(np.log(min_req), np.log(max_req), n_tenants)).astype(int)
    obs = true + rng.normal(0, 1, n_tenants) * sigma / np.sqrt(n)
    return true, n, obs


def pool(obs, n, sigma):
    """Method-of-moments estimate of the between-tenant spread, then shrink each tenant mean.
    Returns (pooled estimates, grand mean, tau estimate, shrinkage weights on the tenant's own mean)."""
    se2 = sigma ** 2 / n
    w0 = 1 / se2
    grand = np.sum(w0 * obs) / np.sum(w0)
    tau2 = max(np.var(obs) - np.mean(se2), 1e-12)
    for _ in range(50):                                   # a few fixed-point steps for the weighted mean
        w = 1 / (tau2 + se2)
        grand = np.sum(w * obs) / np.sum(w)
        tau2 = max(np.sum(w ** 2 * ((obs - grand) ** 2 - se2)) / np.sum(w ** 2), 1e-12)
    b = tau2 / (tau2 + se2)
    return grand + b * (obs - grand), grand, np.sqrt(tau2), b


def rmse(est, true):
    return float(np.sqrt(np.mean((est - true) ** 2)))


def flagged(est, threshold):
    return set(np.flatnonzero(est > threshold))
