"""Chapter 21: delegated spending authority for an agent that can pay out money (here, goodwill credits).
A per-transaction threshold above which a person approves, a per-tenant monthly cap and an aggregate hourly
cap, priced against ordinary errors and a compromised-agent incident. Every parameter is ASSUMED."""
from __future__ import annotations
import numpy as np


def requests(n=6000, median=40.0, spread=1.0, bad_share=0.03, bad_scale=3.0, seed=21):
    """Monthly credit requests: lognormal amounts; a share are unjustified and drawn larger (manipulation
    aims high). Returns (amounts, is_bad)."""
    rng = np.random.default_rng(seed)
    bad = rng.random(n) < bad_share
    amt = np.exp(rng.normal(np.log(median), spread, n)) * np.where(bad, bad_scale, 1.0)
    return amt, bad


def month_cost(amt, bad, threshold, review_usd=4.0, catch=0.9, delay_usd=1.5, false_reject=0.02, margin=1.0):
    """Expected monthly cost of a threshold: unjustified credits auto-approved below it; above it, review cost,
    a delay cost per reviewed request, the unjustified ones reviewers miss, and justified ones wrongly refused
    (counted at `margin` times the amount, the goodwill the credit was meant to buy)."""
    auto = amt <= threshold
    leak_auto = amt[auto & bad].sum()
    rev = ~auto
    leak_rev = (1 - catch) * amt[rev & bad].sum()
    refused = false_reject * margin * amt[rev & ~bad].sum()
    people = rev.sum() * (review_usd + delay_usd)
    return dict(threshold=threshold, reviewed=int(rev.sum()), leak=leak_auto + leak_rev, refused=refused,
                people=people, total=leak_auto + leak_rev + refused + people)


def incident(rate_per_hour, max_auto, hours_to_detect, hourly_cap=None, tenant_cap=None, tenants_hit=None):
    """A compromised agent issues credits at the auto-approval ceiling as fast as it can until someone notices.
    Loss = rate x ceiling x hours, cut by an aggregate hourly cap and by per-tenant caps if it spreads over a
    limited number of tenants."""
    per_hour = rate_per_hour * max_auto
    if hourly_cap is not None:
        per_hour = min(per_hour, hourly_cap)
    loss = per_hour * hours_to_detect
    if tenant_cap is not None and tenants_hit is not None:
        loss = min(loss, tenant_cap * tenants_hit)
    return loss
