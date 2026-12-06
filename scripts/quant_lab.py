#!/usr/bin/env python3
"""Chapter 11: routing as an LP with its shadow price, and a bandit against fixed A/B tests.
Chapter 9: reserved against on-demand GPUs under uncertain demand. USD, invented and ASSUMED.
Writes runs/simulated/quant-2026-12-01.txt."""
import io, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.quant import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

CLASSES = ["lookup", "refund", "billing dispute", "contract question"]
VOL = [60_000, 25_000, 10_000, 5_000]                     # requests a month
COST = [0.002, 0.010, 0.045]                              # small, mid, frontier per request
ACC = [[0.97, 0.98, 0.99], [0.85, 0.93, 0.96], [0.62, 0.84, 0.93], [0.40, 0.72, 0.90]]
p("Chapter 11: route 100,000 requests a month; mix is small/mid/frontier percent per class")
p(f"{'target':>6s} {'spend':>6s} {'$/point':>7s} {'lookup':>9s} {'refund':>9s} {'dispute':>9s} {'contract':>9s}")
for target in (0.90, 0.92, 0.94, 0.95):
    spend, x, dual = route_lp(VOL, COST, ACC, target)
    mix = " ".join(f"{'/'.join(str(round(v * 100) if v > 1e-9 else 0) for v in x[i]):>9s}" for i in range(4))
    p(f"{target:>6.0%} {'$' + format(spend, ',.0f'):>6s} {'$' + format(dual, ',.0f'):>7s} {mix}")
all_mid = sum(VOL) * COST[1]; acc_mid = sum(v * a[1] for v, a in zip(VOL, ACC)) / sum(VOL)
p(f"compare: everything on mid ${all_mid:,.0f} at {acc_mid:.1%}; everything on frontier ${sum(VOL) * COST[2]:,.0f}")
spend, x, dual = route_lp(VOL, COST, ACC, 0.94, cap={2: 2_000})
p("target 94% with frontier capped at 2,000 requests (a rate limit): " + (f"${spend:,.0f}, ${dual:,.0f} per point" if spend else "infeasible"))
p()
P, C2, VAL, N = [0.70, 0.86, 0.90], [0.002, 0.010, 0.045], 2.00, 5_000
best = max(pp * VAL - c for pp, c in zip(P, C2)) * N
th = [bandit(P, C2, VAL, N, "thompson", s) for s in range(40)]
p(f"Chapter 11: bandit, 3 models, {N:,} refund decisions, $2.00 a correct decision (40 seeds)")
p(f"oracle ${best:,.0f}; Thompson mean ${np.mean(th):,.0f}, regret ${best - np.mean(th):,.0f}, worst seed ${min(th):,.0f}")
for ex in (150, 600, 1_500):
    ab = [bandit(P, C2, VAL, N, "ab", s, explore=ex) for s in range(40)]
    p(f"A/B {ex:,} then commit: mean ${np.mean(ab):,.0f}, regret ${best - np.mean(ab):,.0f}, worst seed ${min(ab):,.0f}")
p()
rng = np.random.default_rng(9)
S = 20_000
growth = rng.lognormal(np.log(1.25), 0.20, S)             # demand growth by the planned month
peak = 24 * growth * rng.normal(1.0, 0.08, S)             # GPUs needed in busy hours, today 24
R, OD = 1.60, 3.50
p("Chapter 9: reserved against on-demand GPUs")
p(f"GPUs needed in the busy hours: P50 {np.percentile(peak, 50):.1f}, P90 {np.percentile(peak, 90):.1f}, P95 {np.percentile(peak, 95):.1f}")
p(f"{'reserve':>7s} {'mean $/mo':>10s} {'P95 $/mo':>9s} {'CVaR95':>9s}")
for k in (12, 18, 24, 30, 36):
    cst = capacity(k, peak, R, OD)
    p(f"{k:>7d} {cst.mean():>10,.0f} {np.percentile(cst, 95):>9,.0f} {cvar(cst):>9,.0f}")
grid = [(k, capacity(k, peak, R, OD)) for k in range(5, 60)]
kb, cb = min(grid, key=lambda r: r[1].mean())
kc, cc = min(grid, key=lambda r: cvar(r[1]))
p(f"cheapest on average: {kb} reserved, mean ${cb.mean():,.0f}, CVaR95 ${cvar(cb):,.0f}")
p(f"lowest CVaR95: {kc} reserved, mean ${cc.mean():,.0f}, CVaR95 ${cvar(cc):,.0f}")
for k in (43,):
    c = capacity(k, peak, R, OD)
    p(f"plan on {k}: mean ${c.mean():,.0f}, CVaR95 ${cvar(c):,.0f}")
(pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/quant-2026-12-01.txt").write_text(buf.getvalue())
