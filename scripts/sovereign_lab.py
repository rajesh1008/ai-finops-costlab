#!/usr/bin/env python3
"""Chapter 14: the EU slice of Fieldstone's support agent, five places to run it. USD, invented and ASSUMED:
2,400 input and 300 output tokens a request; placeholder prices $1/$5 per million; in-region API premium 10%;
sovereign-cloud GPU at $3.10 an hour plus 25%, two devices minimum, 50% busy target, 0.2840 device-seconds a
request (Chapter 14 lab); $4,000 a month of operations; TEE overhead 7% and $1,500 a month of attestation and key-management work.
Writes runs/simulated/sovereign-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.sovereign import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")
TIN, TOUT, DS = 2_400, 300, 0.2840
OPS = 4_000                                  # a quarter of an engineer to run it, a month
opts = {
    "global API": lambda r: api_month(r, TIN, TOUT),
    "in-region API (+10%)": lambda r: api_month(r, TIN, TOUT, premium=0.10),
    "sovereign self-hosted": lambda r: selfhost_month(r, DS, 3.10, premium=0.25, fixed=OPS)[0],
    "sovereign + TEE": lambda r: selfhost_month(r, DS, 3.10, premium=0.25, tee_overhead=0.07, fixed=OPS + 1_500)[0],
}
SHORT = ["global API", "in-region", "sovereign", "sov. + TEE"]
p(f"{'requests/mo':>11s} " + " ".join(f"{k:>11s}" for k in SHORT))
for r in (120_000, 1_000_000, 5_000_000, 20_000_000, 60_000_000):
    p(f"{r:>11,} " + " ".join(f"${f(r):>10,.0f}" for f in opts.values()))
for k in ("sovereign self-hosted", "sovereign + TEE"):
    b = breakeven(opts["in-region API (+10%)"], opts[k])
    p(f"{k} matches the in-region API at {b:,} requests a month" if b else f"{k}: never matches")
c, d = selfhost_month(60_000_000, DS, 3.10, premium=0.25, fixed=OPS)
c2, d2 = selfhost_month(60_000_000, DS, 3.10, premium=0.25, tee_overhead=0.07, fixed=OPS + 1_500)
p(f"at 60,000,000: {d} devices without TEE, {d2} with; TEE adds ${c2 - c:,.0f} a month ({(c2 - c) / c:.0%})")
p()
U, REQ = 400, 400 * 22 * 30                                  # employees; 30 requests a working day
p(f"internal assistant, {U} employees, {REQ:,} requests a month, 1,500 in / 400 out tokens")
p(f"cloud API: ${api_month(REQ, 1_500, 400):,.0f} a month")
for up, fb in ((300, 0.25), (300, 0.10), (0, 0.25)):
    p(f"on-device: ${up} uplift over 36 months, {fb:.0%} fallback, $400/mo to manage: ${edge_month(U, up, 36, REQ, fb, 1_500, 400, mgmt=400):,.0f}")
(pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/sovereign-2026-12-01.txt").write_text(buf.getvalue())
