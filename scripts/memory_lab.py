#!/usr/bin/env python3
"""Chapter 13: a long-term memory store for the support agent under four lifecycle policies, twelve months.
Chapter 5: a three-day onboarding workflow woken by polling or by events. All inputs ASSUMED.
Writes runs/simulated/memory-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.memorylife import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

USERS = 2_000
p("Chapter 13: memory store per user at month 12 (40 items written a month, half durable, volatile items go stale")
p("at 15% a month; 8 sessions of 8 turns; 8 items of 60 tokens injected a turn; placeholder prices; USD)")
p(f"{'policy':12s} {'items':>6s} {'stale':>6s} {'true lost':>9s} {'tokens':>8s} {'consol.':>8s} {'escal.':>8s} {'per user':>9s} {'2,000 users':>11s}")
for pol in ("keep-all", "ttl", "cap", "consolidate"):
    s = simulate_store(pol)[-1]
    c = monthly_cost(s)
    p(f"{pol:12s} {s['items']:>6.0f} {s['stale_share']:>6.1%} {s['dropped_true']:>9.0f} ${c['extraction'] + c['injection'] + c['storage']:>7.4f} ${c['consolidation']:>7.4f} ${c['escalations']:>7.4f} ${c['total']:>8.4f} ${c['total'] * USERS:>10,.0f}")
p("(tokens = extraction + injection + storage; consol. = the consolidation pass; escal. = escalations from stale items)")
p()
p("stale share by month, keep-all vs consolidate")
ka, co = simulate_store("keep-all"), simulate_store("consolidate")
p("  month " + " ".join(f"{m:>5d}" for m in (1, 3, 6, 9, 12)))
p("  keep  " + " ".join(f"{ka[m - 1]['stale_share']:>5.0%}" for m in (1, 3, 6, 9, 12)))
p("  cons. " + " ".join(f"{co[m - 1]['stale_share']:>5.0%}" for m in (1, 3, 6, 9, 12)))
p()
p("injection as k rises (keep-all store at month 12): per user per month")
for k in (4, 8, 16, 32):
    c = monthly_cost(ka[-1], k=k)
    p(f"  k={k:>2d}  injection ${c['injection']:.4f}  total ${c['total']:.4f}")
p()
p("Chapter 5: one onboarding workflow waiting 72 hours for 3 outside events (USD)")
p(f"{'context':>8s} {'polls':>6s} {'polling':>8s} {'events':>8s} {'check+event':>11s} {'600/mo polling':>14s} {'600/mo events':>13s}")
for ctx in (12_000, 40_000):
    w = wake_cost(72, 3, ctx, status_check_usd=0.0001)
    p(f"{ctx:>8,} {w['polls']:>6d} ${w['polling']:>7.2f} ${w['events']:>7.4f} ${w['status_check_then_event']:>10.4f} ${w['polling'] * 600:>13,.0f} ${w['events'] * 600:>12,.2f}")
out = pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/memory-2026-12-01.txt"
out.write_text(buf.getvalue())
