#!/usr/bin/env python3
"""Chapter 9: per-tenant cost per request, raw against partially pooled. SIMULATED tenants, ASSUMED parameters."""
import numpy as np
from costlab.pooling import simulate, pool, rmse, flagged

def main():
    sigma, thr = 0.060, 0.055
    true, n, obs = simulate(n_tenants=2400, mu=0.040, tau=0.010, sigma=sigma, seed=4)
    est, grand, tau, b = pool(obs, n, sigma)
    print(f"2,400 tenants; requests a month from {n.min():,} to {n.max():,} (median {int(np.median(n)):,})")
    print(f"estimated population mean ${grand:.4f}, spread between tenants ${tau:.4f} (true $0.0400, $0.0100)")
    print(f"{'tenants':<16}{'count':>6}{'raw err':>9}{'pooled':>8}{'weight':>8}")
    for name, m in (("< 100 requests", n < 100), ("100 to 1,000", (n >= 100) & (n < 1000)), (">= 1,000", n >= 1000)):
        print(f"{name:<16}{m.sum():>6}{rmse(obs[m], true[m]):>9.4f}{rmse(est[m], true[m]):>8.4f}{b[m].mean():>8.2f}")
    t = flagged(true, thr)
    print(f"\nflag rule: cost per request above ${thr:.3f}; truly above: {len(t)}")
    for name, e in (("raw means", obs), ("pooled", est)):
        f = flagged(e, thr)
        print(f"  {name:<10} flagged {len(f):>3}, of which truly above {len(f & t):>3}, false {len(f - t):>3}, missed {len(t - f):>3}")

if __name__ == "__main__": main()
