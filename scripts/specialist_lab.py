#!/usr/bin/env python3
"""Specialist cost lines, one block per owning chapter. Every price, volume and share is ASSUMED.
Run with an argument (4, 6, 11, 14, 20 or 22) to print one block, or none for all."""
import sys
from costlab.specialist import *

def money(v):
    return f"{'-' if v < 0 else ''}${abs(v):,.0f}"

def show(d):
    return ", ".join(f"{k.replace('_', ' ')} {money(v)}" for k, v in d.items())

def ch6():
    print("cost record: 12M rows a month at 600 bytes = 7.2 GB a month; 24 months held = 173 GB")
    print("dashboard of 40 tiles refreshed every 15 minutes (2,880 refreshes a month); $6.25 per TB scanned")
    for name, tb in (("full table each refresh", 0.173), ("partitioned, last 30 days", 0.0072),
                     ("daily roll-up table", 0.0072 / 50)):
        print(f"  {name:<28}${scan_bill(40, 2880, tb, 6.25):>10,.0f} a month")
    print(f"  {'roll-up, refreshed hourly':<28}${scan_bill(40, 720, 0.0072 / 50, 6.25):>10,.0f} a month")
    f = feature_store_month(12e6, 3, 0.25, 40, 0.30, 2000, 0.023)
    print("feature store for retrieval and routing features: " + ", ".join(f"{k} ${v:,.0f}" for k, v in f.items()))

def ch4():
    lines = [("individual chat subscriptions", 340, 25.0), ("team plans on cards", 12, 300.0),
             ("API accounts on cards", 3, 4_200.0), ("AI features in other SaaS, uplift", 9, 900.0)]
    s, cov = shadow_estimate(250_000, lines)
    print(f"gateway spend $250,000 a month; outside it ${s:,.0f}; gateway coverage {cov:.1%}")
    for d, n, u in lines:
        print(f"  {d:<36}{n:>4} x ${u:>7,.0f} = ${n * u:>9,.0f}")
    b, a = consolidate(340, 25.0, 30.0, 0.6)
    print(f"340 individual seats ${b:,.0f} a month -> enterprise plan for 60% uptake at $30: ${a:,.0f}")

def ch11():
    n = 1_200_000
    for name, pin, pout in (("placeholder $1/$5", 1.0, 5.0), ("frontier $3/$15", 3.0, 15.0)):
        print(f"language model, {name}: ${llm_month(n, 600, 10, pin, pout):,.0f} a month for 1.2M tickets")
    c = classical_month(8_000, 0.60, 12, 1_800, 250, relabel_share=0.05)
    per = llm_month(1, 600, 10, 3.0, 15.0)
    print("classical: 8,000 labels at $0.60 over 12 months, 5% relabelled a month,")
    print(f"  $1,800 upkeep, $250 serving = ${c:,.0f} a month")
    print(f"break-even volume against the frontier price: {breakeven_volume(c, per):,.0f} tickets a month")
    print(f"cascade, classical confident on 85%: ${cascade_month(n, 0.85, c, per):,.0f} a month")
    for v in (300_000, 1_200_000, 5_000_000):
        print(f"  {v:>9,} tickets: model ${llm_month(v, 600, 10, 3, 15):>8,.0f}  classical ${c:>6,.0f}  "
              f"cascade ${cascade_month(v, 0.85, c, per):>7,.0f}")

def ch14():
    print("licence review: 6 open-weight models a year, 12 hours of counsel at $400,")
    print("terms re-read once a year")
    for name, p, usd in (("no claim allowance", 0.0, 0), ("1% a year, $2,000,000 claim", 0.01, 2_000_000)):
        c = licence_cost(6, 12, 400, 1, p, usd)
        print(f"  {name:<30}review ${c['review']:,.0f}, expected claim ${c['expected_claim']:,.0f}, total ${c['total']:,.0f}")
    print("against an indemnified API costing 8% more on $480,000 a year of traffic: $38,400")
    print(f"traffic at which the 8% premium equals the $77,600: ${77_600 / 0.08:,.0f} a year")

def ch20():
    m = marketplace(1_000_000, 780_000, 300_000, 1.0, 0.03)
    print("cloud commitment $1,000,000, organic draw $780,000;")
    print("buy $300,000 of a model vendor through the marketplace")
    print("  " + show(m))
    m2 = marketplace(1_000_000, 1_050_000, 300_000, 1.0, 0.03)
    print("  commitment already met by organic draw of $1,050,000:")
    print("  " + show(m2))
    print("supply risk a year, one vendor against a warm second vendor:")
    one = supply_loss(6, 3.0, 4_000, 2, 60_000, 10, 2_500)
    two = supply_loss(6, 0.25, 4_000, 2, 15_000, 0, 0)
    for name, d in (("one vendor", one), ("second vendor warm", two)):
        print(f"  {name:<20}" + show(d) + f"; total {money(sum(d.values()))}")

def ch22():
    print("candidate-shortlist feature, high-risk under Annex III point 4(a); 120 tenants at $500 a month")
    for name, changes, usd in (("model changes reassessed", 3, 40_000), ("changes pre-determined", 3, 8_000)):
        c = compliance(420_000, 15_000, 200_000, 8, 0.023, 6, 0.02, 3.0, changes, usd)
        margin = 120 * 500 * 0.70 - c["month"]
        pay = c["one_off"] / margin if margin > 0 else float("inf")
        print(f"  {name:<26}${c['month']:,.0f} a month, ${c['per_decision']:.3f} a decision")
        print(f"  {'':<26}margin after ${margin:,.0f}; payback {pay:.0f} months")
    for t in (60, 120, 240):
        c = compliance(420_000, 15_000, 200_000 * t / 120, 8, 0.023, 6, 0.02, 3.0, 3, 8_000)
        margin = t * 500 * 0.70 - c["month"]
        print(f"  {t:>3} tenants: margin after compliance {money(margin):>8} a month" +
              (f", payback {c['one_off'] / margin:.0f} months" if margin > 0 else ", never pays back"))

BLOCKS = {"4": ch4, "6": ch6, "11": ch11, "14": ch14, "20": ch20, "22": ch22}
if __name__ == "__main__":
    for k in (sys.argv[1:] or BLOCKS):
        print(f"== Chapter {k}"); BLOCKS[k]()
