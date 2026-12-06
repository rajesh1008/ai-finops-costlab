#!/usr/bin/env python3
"""Chapter 25: energy and carbon per support-agent request on the Chapter 14 endpoint. Arithmetic only.
ASSUMED: 0.2840 device-seconds a request (Chapter 14 lab); 700 W busy, 100 W idle; host factor 1.3;
PUE 1.2; grid intensities 30, 400 and 700 gCO2e/kWh as three illustrative grids, not measurements of any
named grid; embodied 2,500 kgCO2e for the device and its share of a server over 4 years; internal carbon
price $100 a tonne; 3,500 resolved tickets a day at 1.6 requests each."""
from costlab.carbon import *

t = 0.2840
print("== energy per request (Wh)")
for u in (1.0, 0.5, 0.35, 0.125):
    print(f"utilisation {u:>5.1%}: {energy_per_request_wh(t, u, 700, 100, 1.3, 1.2):.4f} Wh")
e = energy_per_request_wh(t, 0.35, 700, 100, 1.3, 1.2)
req_year = 9_126_936 * 12 * 0.35
emb = embodied_g_per_request(2500, 4, req_year)
print(f"\n== at 35% utilisation: {e:.4f} Wh a request; embodied {emb:.4f} g a request")
for g in (30, 400, 700):
    print(f"grid {g:>3d} g/kWh: operational {grams_co2e(e, g):.4f} g, SCI {sci_g(e, g, emb):.4f} g a request")

per_day = 3500 * 1.6
print(f"\n== a month of the support agent: {per_day * 30:,.0f} requests")
for g in (30, 700):
    kg = sci_g(e, g, emb) * per_day * 30 / 1000
    print(f"grid {g:>3d}: {kg:,.1f} kgCO2e a month; at $100 a tonne ${kg / 1000 * 100:,.2f}")
print(f"per 1,000 resolved tickets at 700 g/kWh: {sci_g(e, 700, emb) * 1.6:.2f} kgCO2e")
