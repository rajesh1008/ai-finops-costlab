#!/usr/bin/env python3
"""Chapter 21: an agent that can issue goodwill credits. Approval threshold, tenant and hourly caps. ASSUMED
volumes, error shares, review cost and incident rates."""
from costlab.authority import requests, month_cost, incident

def main():
    amt, bad = requests()
    print(f"6,000 requests a month, ${amt.sum():,.0f} asked; {bad.sum()} unjustified, ${amt[bad].sum():,.0f}")
    print(f"{'auto up to':>10}{'reviewed':>9}{'leak':>8}{'refused':>9}{'people':>8}{'total':>8}")
    for t in (0, 50, 100, 150, 200, 400, None):
        r = month_cost(amt, bad, float("inf") if t is None else t)
        lab = "no limit" if t is None else f"${t}"
        print(f"{lab:>10}{r['reviewed']:>9,}{r['leak']:>8,.0f}{r['refused']:>9,.0f}{r['people']:>8,.0f}{r['total']:>8,.0f}")
    print("\ncompromised agent: 600 credits an hour at the $150 ceiling")
    for name, kw in (("no caps, found in 4 h", dict(hours_to_detect=4)),
                     ("hourly cap $1,500, 4 h", dict(hours_to_detect=4, hourly_cap=1500)),
                     ("+ $300 a tenant, 5 tenants", dict(hours_to_detect=4, hourly_cap=1500, tenant_cap=300, tenants_hit=5)),
                     ("no caps, alert in 30 min", dict(hours_to_detect=0.5))):
        print(f"  {name:<28}${incident(600, 150, **kw):>9,.0f}")

if __name__ == "__main__": main()
