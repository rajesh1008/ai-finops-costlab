#!/usr/bin/env python3
"""Chapter 19: how many evaluation cases a model switch is worth. Chapter 7: sizing a red-team campaign.
All inputs ASSUMED and stated here. Writes runs/simulated/voi-redteam-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.voi import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

SAVING, LOSS, MU, SD, CASE_SD = 36_000, 6_000, 4.0, 2.5, 30.0     # $/month saved; $/month per point of quality lost; prior drop
COST_CASE, FIXED, MONTHS = 1.50 + 0.50, 400, 12                    # label + judge per case; set-up; months the decision lasts
now, perfect, evpi = switch_value(SAVING, LOSS, MU, SD)
p("Chapter 19: switch $90,000 a month of traffic to a model 40 percent cheaper (USD, assumed)")
p(f"act on the prior: expected net ${now:,.0f} a month; with perfect information ${perfect:,.0f}")
p(f"EVPI ${evpi:,.0f} a month, ${evpi * MONTHS:,.0f} over {MONTHS} months")
p(f"{'cases':>6s} {'EVSI/month':>11s} {'EVSI x 12':>10s} {'eval cost':>10s} {'net':>9s}")
grid = [0, 50, 100, 200, 400, 800, 1600, 3200]
(best_n, best_net), rows = best_sample(SAVING, LOSS, MU, SD, CASE_SD, COST_CASE, FIXED, MONTHS, grid)
for n, net in rows:
    e = evsi(n, SAVING, LOSS, MU, SD, CASE_SD)
    p(f"{n:>6d} ${e:>10,.0f} ${e * MONTHS:>9,.0f} ${(FIXED + COST_CASE * n) if n else 0:>9,.0f} ${net:>8,.0f}")
p(f"best of the grid: {best_n} cases")
for sd in (1.0, 4.0):
    (bn, bv), _ = best_sample(SAVING, LOSS, MU, sd, CASE_SD, COST_CASE, FIXED, MONTHS, grid)
    p(f"  prior sd {sd:.1f} points: EVPI ${switch_value(SAVING, LOSS, MU, sd)[2] * MONTHS:,.0f} a year; best {bn} cases, net ${bv:,.0f}")
p()
A = attempt_cost(attacker=0.003, target=0.0434, judge=0.002, review_share=0.05, review_usd=4.0)
VULNS = [(0.004, 14_000), (0.0015, 28_000), (0.0005, 60_000)]
p(f"Chapter 7: red-team campaign against the support agent (attempt ${A:.4f}: attacker 0.003, target 0.0434, judge 0.002, 5% human review at $4)")
p(f"{'attempts':>8s} {'P(find) v1/v2/v3':>20s} {'value':>9s} {'cost':>8s} {'net':>9s}")
for n in (500, 1_000, 2_000, 5_000, 10_000, 20_000):
    c = campaign(n, VULNS, 0.9, A, 3_400)
    p(f"{n:>8,} {' / '.join(f'{f:.0%}' for f in c['found']):>20s} ${c['value']:>8,.0f} ${c['cost']:>7,.0f} ${c['net']:>8,.0f}")
best = max((campaign(n, VULNS, 0.9, A, 3_400) for n in range(100, 40_001, 100)), key=lambda c: c["net"])
p(f"best on a 100-attempt grid: {best['n']:,} attempts, net ${best['net']:,.0f}")
A2 = attempt_cost(0.003, 0.0434, 0.002, 0.01, 4.0)
best2 = max((campaign(n, VULNS, 0.9, A2, 3_400) for n in range(100, 40_001, 100)), key=lambda c: c["net"])
p(f"with review cut to 1% (attempt ${A2:.4f}): best {best2['n']:,} attempts, net ${best2['net']:,.0f}")
out = pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/voi-redteam-2026-12-01.txt"
out.write_text(buf.getvalue())
