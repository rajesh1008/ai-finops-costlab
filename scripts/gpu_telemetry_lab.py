#!/usr/bin/env python3
"""Chapter 24: a 16-GPU pool for a month charged three ways from Slurm accounting and DCGM gauges, and the
cost of keeping the telemetry. USD, invented and ASSUMED. Writes runs/simulated/gpu-telemetry-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.gputelemetry import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")
GPUS, RATE = 16, 2.50
POOL_H = GPUS * 730
POOL = POOL_H * RATE
JOBS = [  # held GPUs, hours, GPU_UTIL ratio, GR_ENGINE ratio, mean watts
    dict(team="training", gpus=8, hours=400, util=0.96, engine=0.82, watts=610),
    dict(team="batch inference", gpus=4, hours=600, util=0.88, engine=0.55, watts=480),
    dict(team="notebooks", gpus=4, hours=500, util=0.30, engine=0.06, watts=140),
    dict(team="evaluation", gpus=2, hours=300, util=0.75, engine=0.40, watts=380),
]
held = sum(j["gpus"] * j["hours"] for j in JOBS)
p(f"pool: {GPUS} GPUs x 730 h = {POOL_H:,} GPU-hours at ${RATE:.2f} = ${POOL:,.0f}; held by jobs {held:,} ({held / POOL_H:.0%})")
p(f"{'team':16s} {'held GPU-h':>10s} {'by alloc':>9s} {'by util':>9s} {'by engine':>10s} {'kWh':>6s}")
a, idle = allocate(JOBS, POOL, POOL_H, "alloc")
u, _ = allocate(JOBS, POOL, POOL_H, "util")
e, _ = allocate(JOBS, POOL, POOL_H, "engine")
k = energy_kwh(JOBS)
for t in a:
    h = sum(j["gpus"] * j["hours"] for j in JOBS if j["team"] == t)
    p(f"{t:16s} {h:>10,} {a[t]:>9,.0f} {u[t]:>9,.0f} {e[t]:>10,.0f} {k[t]:>6,.0f}")
p(f"{'idle pool':16s} {POOL_H - held:>10,} {idle:>9,.0f} {'(spread)':>9s} {'(spread)':>10s}")
p()
p("telemetry, 12 gauges a GPU; managed ingest at an assumed $0.15 per million samples")
p(f"{'GPUs':>5s} {'scrape':>6s} {'labels':>6s} {'series':>7s} {'samples/mo':>11s} {'ingest $/mo':>11s} {'stored GB':>9s}")
for g, sc, lab, ret in ((16, 15, 1, 30), (16, 15, 6, 30), (1_024, 15, 1, 30), (1_024, 15, 6, 30), (1_024, 60, 6, 30), (1_024, 15, 6, 395)):
    ser, smp, gb, st, ing = telemetry_month(g, 12, lab, sc, retention_days=ret)
    p(f"{g:>5,} {str(sc) + 's':>6s} {lab:>6d} {ser:>7,} {smp / 1e6:>10,.0f}M {ing:>11,.0f} {gb:>9,.1f}" + ("  (13 months kept)" if ret > 30 else ""))
(pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/gpu-telemetry-2026-12-01.txt").write_text(buf.getvalue())
