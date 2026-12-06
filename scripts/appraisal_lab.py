#!/usr/bin/env python3
"""Chapter 3: the support agent as an investment (NPV, IRR, payback, benefits realisation).
Chapter 25: capital allocation across seven invented 2027 proposals under a build budget.
Every input is ASSUMED and stated here. Writes runs/simulated/appraisal-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.appraisal import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

RATE, MONTHS, BUILD, LOADED = 0.10, 36, 240_000, 32_000      # assumed: hurdle rate, horizon, build cost, loaded run cost a month
RESOLVED = 6_598                                             # agent-only resolutions a month (Chapter 3 simulation)
p("Chapter 3: support agent as an investment (USD, assumed)")
p(f"build ${BUILD:,}; loaded run cost ${LOADED:,} a month; hurdle {RATE:.0%} a year; {MONTHS} months; ramp 40% then 70% then 100%")
p(f"{'human cost/ticket':>18s} {'benefit/mo':>11s} {'net/mo':>9s} {'NPV':>11s} {'IRR':>8s} {'payback':>8s} {'disc. payback':>13s}")
for cost in (6.0, 8.5, 11.0):
    net = RESOLVED * cost - LOADED
    f = project_flows(BUILD, net, MONTHS)
    i = irr(f)
    p(f"${cost:>17.2f} ${RESOLVED * cost:>10,.0f} ${net:>8,.0f} ${npv(RATE, f):>10,.0f} {('n/a' if i is None else f'{i:.0%}'):>8s} {str(payback_month(f)):>8s} {str(payback_month(f, RATE)):>13s}")
p()
planned = [RESOLVED * 8.5 * s for s in (0.4, 0.7, 1, 1, 1, 1)]
measured = [21_100, 37_900, 55_400, 56_800, 57_300, 56_200]
realised = [0, 0, 18_000, 18_000, 36_000, 36_000]
p("benefits realisation, months 1 to 6 (planned at $8.50; measured = avoided handling; realised = contractor invoices reduced)")
p(f"{'month':>5s} {'planned':>9s} {'measured':>9s} {'realised':>9s} {'cum. realised/planned':>22s}")
for m, (pl, me, re, ratio) in enumerate(realisation(planned, measured, realised), 1):
    p(f"{m:>5d} ${pl:>8,.0f} ${me:>8,.0f} ${re:>8,.0f} {ratio:>22.0%}")
cash = [-BUILD] + [r - LOADED for r in realised] + [36_000 - LOADED] * (MONTHS - 6)
p(f"NPV if realised stays at $36,000 a month: ${npv(RATE, cash):,.0f}; payback month {payback_month(cash)}")
p()

PROPOSALS = {   # 2027 proposals, all invented: build cost, monthly net if it works, probability it works
    "support-agent memory":      dict(build=220_000, net=18_000, p=0.80),
    "nl-query self-hosting":     dict(build=300_000, net=14_000, p=0.90),
    "contract-extraction resale": dict(build=400_000, net=35_000, p=0.50),
    "knowledge reranker":        dict(build=150_000, net=6_000, p=0.70),
    "evaluation platform":       dict(build=180_000, net=9_000, p=0.95),
    "alert-explainer batch":     dict(build=90_000, net=5_000, p=0.90),
    "voice support pilot":       dict(build=260_000, net=20_000, p=0.40),
}
BUDGET = 900_000
p(f"Chapter 25: seven proposals, build budget ${BUDGET:,} (all figures invented)")
p(f"{'proposal':27s} {'build':>9s} {'net/mo':>8s} {'p':>5s} {'NPV if it works':>16s} {'expected NPV':>13s} {'PI':>6s}")
for n, q in PROPOSALS.items():
    ok = npv(RATE, project_flows(q["build"], q["net"], MONTHS))
    e = expected_npv(q, RATE, MONTHS)
    p(f"{n:27s} ${q['build']:>8,.0f} ${q['net']:>7,.0f} {q['p']:>5.0%} ${ok:>15,.0f} ${e:>12,.0f} {(e + q['build']) / q['build']:>6.2f}")
p()
rules = {
    "rank by NPV if it works": greedy(PROPOSALS, BUDGET, key=lambda n: npv(RATE, project_flows(PROPOSALS[n]["build"], PROPOSALS[n]["net"], MONTHS))),
    "rank by expected NPV": greedy(PROPOSALS, BUDGET, key=lambda n: expected_npv(PROPOSALS[n], RATE, MONTHS)),
    "rank by profitability index": greedy(PROPOSALS, BUDGET, key=lambda n: expected_npv(PROPOSALS[n], RATE, MONTHS) / PROPOSALS[n]["build"]),
}
best, val = best_portfolio(PROPOSALS, BUDGET, RATE, MONTHS)
rules["exact search (expected NPV)"] = best
for name, combo in rules.items():
    spent = sum(PROPOSALS[n]["build"] for n in combo)
    e = sum(expected_npv(PROPOSALS[n], RATE, MONTHS) for n in combo)
    p(f"{name:29s} spend ${spent:>8,.0f}  expected NPV ${e:>10,.0f}  P(NPV<0) {loss_probability(PROPOSALS, combo, RATE, MONTHS):>5.1%}")
    p(f"{'':29s} {', '.join(combo)}")
p()
p("loss probability of the exact-search portfolio if one proposal is known to work or to fail")
for n in best:
    for pc in (1.0, 0.0):
        q = dict(PROPOSALS); q[n] = dict(PROPOSALS[n], p=pc)
        p(f"  {n:27s} {'works' if pc else 'fails':5s}  P(NPV<0) {loss_probability(q, best, RATE, MONTHS):>5.1%}")
out = pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/appraisal-2026-12-01.txt"
out.write_text(buf.getvalue())
