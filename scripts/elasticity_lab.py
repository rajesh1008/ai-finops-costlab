#!/usr/bin/env python3
"""Chapter 10: pricing the natural-language query add-on with elasticity in view. Arithmetic plus a seeded
simulated pilot; no API calls. ASSUMED: AI cost $6 a tenant a month at a $20 reference price; demand
elasticity -1.8; 900 of Fieldstone's 2,400 tenants take it at $20 (A chosen to match); a pilot at four
prices with 25 percent noise; adverse selection with exponent 0.6."""
from costlab.elasticity import *

c, e, ref = 6.0, -1.8, 20.0
a = 900 / demand(1.0, e, ref)          # 900 tenants take the add-on at $20
print("== profit a month at five prices (fixed costs ignored)")
for p in (12, 16, 20, 25, 30):
    print(f"${p:>2d}: {demand(a, e, p):>6.0f} tenants, profit ${profit(a, e, p, c):>9,.0f}")
ps = optimal_price(e, c)
print(f"optimal price at e = {e}: ${ps:.2f} (margin {(ps - c) / ps:.1%} = -1/e)")

print("\n== two price points from last year: $20 -> 900 tenants, $25 -> 700 tenants")
ea = arc_elasticity(20, 900, 25, 700)
print(f"arc elasticity {ea:.2f}; implied optimum ${optimal_price(ea, c):.2f}")

prices = [15, 20, 25, 30]
qs = simulate_pilot(a, e, prices, 0.25)
fe, se, _ = fit_loglog(prices, qs)
print("\n== a pilot at four prices, 25% noise (simulated, seed 11)")
print(f"fitted elasticity {fe:.2f}, standard error {se:.2f}, 95% interval {fe - 1.96 * se:.2f} to {fe + 1.96 * se:.2f}")
for edge in (fe - 1.96 * se, fe + 1.96 * se):
    try:
        print(f"  at e = {edge:.2f}: optimum ${optimal_price(edge, c):.2f}")
    except ValueError as err:
        print(f"  at e = {edge:.2f}: {err}")

print("\n== when the tenants who stay at a higher price are the heavy users (exponent 0.6)")
for p in (16, 20, 25, 30):
    cc = cost_with_usage_response(c, p, ref, 0.6)
    print(f"${p:>2d}: AI cost ${cc:.2f} a tenant, profit ${(p - cc) * demand(a, e, p):>8,.0f}")
