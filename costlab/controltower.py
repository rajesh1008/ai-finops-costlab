"""Chapter 6: a control tower as one status table. Five signals per product, each with a threshold, an owner and
a dollar figure at stake, computed from daily rows. The daily rows are SIMULATED (seeded) around Fieldstone's
October product costs from Chapter 3; budgets, value floors and the injected faults are ASSUMED."""
import random
from statistics import median

PRODUCTS = {   # October cost from Chapter 3, outcomes a month, value floor per outcome (assumed)
    "support-agent": dict(oct=25_350, outcomes=41_000, floor=1.00),
    "nl-query": dict(oct=21_000, outcomes=60_000, floor=0.50),
    "knowledge-assistant": dict(oct=11_750, outcomes=90_000, floor=0.20),
    "report-pipeline": dict(oct=13_900, outcomes=12_000, floor=2.00),
    "contract-extraction": dict(oct=9_000, outcomes=8_500, floor=1.50),
    "data-prep-assistant": dict(oct=4_000, outcomes=15_000, floor=0.40),
    "alert-explainer": dict(oct=1_500, outcomes=30_000, floor=0.10),
}
OWNERS = {"budget": "product owner and finance partner", "anomaly": "on-call engineer",
          "unit cost": "product manager", "coverage": "platform team", "freshness": "data engineer"}


def simulate(day: int = 20, days_in_month: int = 30, seed: int = 11) -> dict:
    """Daily rows for days 1..day: cost, outcomes, allocated share, and hours since the last record."""
    rng = random.Random(seed)
    rows = {}
    for name, p in PRODUCTS.items():
        base_c, base_o = p["oct"] / 31, p["outcomes"] / 31
        r = []
        for d in range(1, day + 1):
            c = base_c * rng.uniform(0.92, 1.08)
            o = base_o * rng.uniform(0.95, 1.05)
            alloc = rng.uniform(0.97, 0.995)
            if name == "nl-query" and d >= 15:
                c *= 1.9                          # injected: a retry loop after a client release
            if name == "knowledge-assistant" and d >= 14:
                alloc = rng.uniform(0.80, 0.84)   # injected: a deploy dropped the tenant tag on one route
            if name == "contract-extraction" and d >= 12:
                o *= 0.45                         # injected: a template change halves accepted extractions
            r.append(dict(day=d, cost=c, outcomes=o, alloc=alloc))
        lag = 52 if name == "data-prep-assistant" else 3   # injected: one meter stopped arriving
        rows[name] = dict(rows=r if lag < 24 else r[:-2], lag_hours=lag)
    return rows


def status(rows: dict, budgets: dict, day: int = 20, days_in_month: int = 30) -> list:
    out = []
    for name, data in rows.items():
        r = data["rows"]
        mtd = sum(x["cost"] for x in r)
        last7 = r[-7:]
        rate7 = sum(x["cost"] for x in last7) / len(last7)
        forecast = mtd + rate7 * (days_in_month - len(r))
        b = budgets[name]
        sig = {}
        over = forecast - b
        sig["budget"] = ("red" if forecast > 1.15 * b else "amber" if forecast > b else "green", max(over, 0.0))
        prior = median(x["cost"] for x in r[-17:-3])
        recent = sum(x["cost"] for x in r[-3:]) / 3
        excess = (recent - prior) * (days_in_month - len(r))
        sig["anomaly"] = ("red" if recent > 1.4 * prior else "green", max(excess, 0.0) if recent > 1.4 * prior else 0.0)
        cpo = sum(x["cost"] for x in last7) / sum(x["outcomes"] for x in last7)
        fl = PRODUCTS[name]["floor"]
        gap = (cpo - fl) * sum(x["outcomes"] for x in last7) / 7 * (days_in_month - len(r))
        sig["unit cost"] = ("red" if cpo > fl else "amber" if cpo > 0.8 * fl else "green", max(gap, 0.0))
        cov = sum(x["cost"] * x["alloc"] for x in last7) / sum(x["cost"] for x in last7)
        unalloc = sum(x["cost"] * (1 - x["alloc"]) for x in r)
        sig["coverage"] = ("red" if cov < 0.90 else "amber" if cov < 0.95 else "green", unalloc if cov < 0.95 else 0.0)
        sig["freshness"] = ("amber" if data["lag_hours"] > 36 else "green", 0.0)
        out.append(dict(product=name, mtd=mtd, forecast=forecast, budget=b, cpo=cpo, coverage=cov, signals=sig))
    return out


def actions(table: list) -> list:
    """Every non-green signal as (dollars at stake, product, signal, colour, owner), largest first; a signal
    with no dollar figure (freshness) sorts last but is never dropped."""
    acts = [(usd, row["product"], s, col, OWNERS[s]) for row in table for s, (col, usd) in row["signals"].items() if col != "green"]
    return sorted(acts, key=lambda a: -a[0])
