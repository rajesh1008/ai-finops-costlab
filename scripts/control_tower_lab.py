#!/usr/bin/env python3
"""Chapter 6: the control tower status table on day 20 of a 30-day month. Daily rows SIMULATED (seed 11)
around Chapter 3's October product costs; budgets = October cost x 1.05 (assumed); four faults injected.
Writes runs/simulated/control-tower-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.controltower import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

rows = simulate()
budgets = {n: q["oct"] * 30 / 31 * 1.05 for n, q in PRODUCTS.items()}
table = status(rows, budgets)
abbrev = {"green": "G", "amber": "A", "red": "R"}
p("day 20 of 30, USD (simulated rows, assumed budgets and value floors)")
p(f"{'product':20s} {'MTD':>8s} {'forecast':>9s} {'budget':>8s} {'$/outcome':>9s} {'coverage':>8s}  budget anomaly unit-cost coverage fresh")
for t in table:
    s = t["signals"]
    p(f"{t['product']:20s} {t['mtd']:>8,.0f} {t['forecast']:>9,.0f} {t['budget']:>8,.0f} {t['cpo']:>9.3f} {t['coverage']:>8.1%}  " +
      "  ".join(f"{abbrev[s[k][0]]:>6s}" for k in ("budget", "anomaly", "unit cost", "coverage", "freshness")))
p()
p("actions, largest dollars at stake first")
for usd, prod, sig, col, owner in actions(table):
    p(f"  {col:5s} {prod:20s} {sig:9s} ${usd:>8,.0f}  -> {owner}")
tot = sum(t["mtd"] for t in table)
p()
p(f"month to date across seven products ${tot:,.0f}; forecast ${sum(t['forecast'] for t in table):,.0f}; budget ${sum(budgets.values()):,.0f}")
out = pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/control-tower-2026-12-01.txt"
out.write_text(buf.getvalue())
