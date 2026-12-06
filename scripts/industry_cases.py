#!/usr/bin/env python3
"""Chapters 8 and 25: the thirteen outside cases with baseline, allocation, implementation cost and return.
All figures INVENTED. Writes runs/simulated/industry-cases-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.cases import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

fmt = lambda x: "never" if x is None else f"{x:.1f} mo"
for title, names in (("Chapter 8", CH8), ("Chapter 25", CH25)):
    p(f"{title}, short table (USD a month; cash basis)")
    p(f"{'case':15s} {'loaded/outcome':>14s} {'benefit/outcome':>15s} {'cash net':>10s} {'build':>9s} {'payback':>8s} {'low count':>9s}")
    for n in names:
        c = CASES[n]; low = c.get("low_outcomes")
        p(f"{n:15s} {per_outcome(c['lines'], c['outcomes'], c['platform']):>14,.2f} {benefit_per_outcome(c):>15,.2f} {monthly_net(c, cash=True):>10,.0f} {c['build']:>9,.0f} {fmt(payback_months(c, cash=True)):>8s} {(fmt(payback_months(c, low, cash=True)) if low else 'n/a'):>9s}")
    p()
for title, names in (("Chapter 8", CH8), ("Chapter 25", CH25)):
    p(f"{title}: per outcome, monthly return and payback (USD; pharmaceutical per quarter, net shown per month)")
    p(f"{'case':15s} {'AI/attempt':>10s} {'loaded/outc':>12s} {'AI share':>8s} {'benefit/outc':>13s} {'paper net/mo':>12s} {'cash':>5s} {'cash net/mo':>12s} {'build':>9s} {'payback':>8s} {'yr-1 ROI':>9s} {'NPV 36m':>11s} {'low count':>9s}")
    for n in names:
        c = CASES[n]
        ai = sum(v for k, v in c["lines"].items() if k in AI_KEYS)
        low = c.get("low_outcomes")
        fmt = lambda x: "never" if x is None else f"{x:.1f} mo"
        lps = fmt(payback_months(c, low, cash=True)) if low else "n/a"
        p(f"{n:15s} ${ai / c['attempts']:>9,.4f} ${per_outcome(c['lines'], c['outcomes'], c['platform']):>11,.2f} {ai_share(c['lines']):>8.0%} ${benefit_per_outcome(c):>12,.2f} ${monthly_net(c):>11,.0f} {c['cash_share']:>5.0%} ${monthly_net(c, cash=True):>11,.0f} ${c['build']:>8,.0f} {fmt(payback_months(c, cash=True)):>8s} {first_year_roi(c, cash=True):>9.0%} ${npv36(c, cash=True):>10,.0f} {lps:>9s}")
    p()
    p("quality gates")
    for n in names:
        g = CASES[n]["gate"]
        p(f"  {n:15s} {g[0]}: observed {g[1]:.4g}, limit {g[2]:.4g}, {'pass' if gate_passes(CASES[n]) else 'FAIL'}")
    p()
ins = CASES["insurance"]
p("insurance sensitivities (cash basis)")
alt = dict(ins, lines=dict(ins["lines"], **{"adjuster handling": 0.75 * 20_000 * 37.5,
                                            "straight-through audit": 0.25 * 20_000 * 0.10 * 20.0}))
p(f"  straight-through 25% instead of 45%: cash net {monthly_net(alt, cash=True):,.0f}, payback {fmt(payback_months(alt, cash=True))}")
leak = 0.45 * 20_000 * 0.01 * 1_800
p(f"  overpayment on straight-through claims up 1 point at $1,800 a claim: ${leak:,.0f} a month against cash net {monthly_net(ins, cash=True):,.0f}")
p()
p("'cash' is the assumed share of an avoided cost that leaves a budget; payback, ROI and NPV are on that cash basis.")
p("NPV at an assumed 10 percent a year over 36 months, no ramp, no terminal value. 'low count' is the cash payback")
p("at the low outcome count where the counterfactual is a judgement (holdout, comparison month or engineers' estimate).")
out = pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/industry-cases-2026-12-01.txt"
out.write_text(buf.getvalue())
