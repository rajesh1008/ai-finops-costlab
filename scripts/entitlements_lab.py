#!/usr/bin/env python3
"""Chapter 20: 400 employees' monthly use of a coding and drafting assistant (SIMULATED, seed 20) priced under
invented plans. Writes runs/simulated/entitlements-2026-12-01.txt."""
import io, pathlib, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.entitlements import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

u = usage()
active = [x for x in u if x > 0]
p(f"employees {len(u)}; active {len(active)}; median requests (active) {statistics.median(active):.0f}; top 10% share of requests {sum(u[:40]) / sum(u):.0%}")
p(f"{'plan (USD a month, invented prices)':44s} {'all seats':>10s} {'reclaimed':>10s}")
p(f"{'flat seat $39':44s} {flat_seats(u):>10,.0f} {flat_seats(u, reclaim=True):>10,.0f}")
p(f"{'seat $19 + 300 included + $0.04 overage':44s} {allowance_seats(u):>10,.0f} {allowance_seats(u, reclaim=True):>10,.0f}")
p(f"{'pool $0.04 a request + $4 a user':44s} {pooled(u):>10,.0f} {pooled(u, reclaim=True):>10,.0f}")
need = sum(u) * 0.04
for c in (round(need * 0.9, -2), round(need * 1.3, -2)):
    p(f"{'pool with a $' + format(c, ',.0f') + ' monthly commitment':44s} {pooled(u, commit=c):>10,.0f} {pooled(u, commit=c, reclaim=True):>10,.0f}")
k, c = best_mix(u)
p(f"mixed: {k} heaviest on flat seats, the rest on the pool: ${c:,.0f}; break-even {breakeven_requests():.0f} requests a month")
p(f"cost per active employee: flat {flat_seats(u, reclaim=True) / len(active):.2f}, mixed {c / len(active):.2f}")
out = pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/entitlements-2026-12-01.txt"
out.write_text(buf.getvalue())
