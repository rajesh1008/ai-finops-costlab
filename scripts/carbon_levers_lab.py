#!/usr/bin/env python3
"""Chapter 25: four levers on an invented self-hosted fleet, each with tonnes avoided a year and what it costs.
ASSUMED: 64 devices at 35% busy (demand fixed); 700 W busy, 100 W idle, host factor 1.3, PUE 1.2 (as carbon_lab);
grid 700 gCO2e/kWh; device rental $2.50 an hour; one-off work spread over 2 years. USD, invented.
Writes runs/simulated/carbon-levers-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.carbon import fleet_kwh_year, lever

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

DEMAND = 64 * 3600 * 0.35               # busy device-seconds an hour
G, RENT, H = 700, 2.50, 8760
def t(kwh, g=G): return kwh * g / 1e6
d0, k0 = fleet_kwh_year(DEMAND, 0.35, 700, 100, 1.3, 1.2)
base = t(k0)
p(f"baseline: {d0:.0f} devices, {k0:,.0f} kWh a year, {base:,.1f} tCO2e a year at {G} g/kWh")
p(f"rent ${d0 * RENT * H:,.0f} a year; at $100 a tonne the carbon is worth ${base * 100:,.0f} a year")
rows = []
d1, k1 = fleet_kwh_year(DEMAND, 0.70, 700, 100, 1.3, 1.2)
rows.append(lever("batch to 70% busy", base, t(k1), -(d0 - d1) * RENT * H + 18_000 / 2))
rows.append(lever("move to a 30 g/kWh region", base, t(k0, 30), d0 * 0.30 * H + 1_500 * 12))
shift = 0.30
rows.append(lever("shift 30% of work to 450 g/kWh hours", base, t(k0 * (1 - shift)) + t(k0 * shift, 450), 6_000 / 2))
small_share, small_ratio, retry = 0.60, 0.35, 0.04      # 4% of routed requests fail the check and rerun large
work = 1 - small_share + small_share * small_ratio + small_share * retry
d4, k4 = fleet_kwh_year(DEMAND * work, 0.35, 700, 100, 1.3, 1.2)
rows.append(lever("route 60% to a smaller model", base, t(k4), -(d0 - d4) * RENT * H + 24_000 / 2))
def fmt(x): return "n/a" if x is None else f"{x:,.0f}"
p(f"{'lever':38s} {'t avoided':>9s} {'cash a year':>12s} {'$ per t':>9s}")
for r in rows:
    p(f"{r['name']:38s} {r['avoided_t']:>9.1f} {r['cash']:>12,.0f} {fmt(r['usd_per_t']):>9s}")
p("negative cash means the lever saves money; $ per t below zero is a saving per tonne")
p(f"smaller model: device time falls to {work:.1%} of baseline (4% of routed requests rerun large)")
p(f"devices: baseline {d0:.0f}, batched {d1:.0f}, routed {d4:.1f}")
(pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/carbon-levers-2026-12-01.txt").write_text(buf.getvalue())
