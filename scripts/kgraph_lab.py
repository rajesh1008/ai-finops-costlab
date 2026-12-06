#!/usr/bin/env python3
"""Chapter 16: a knowledge graph beside the vector index for Fieldstone's support knowledge base, and storage
tiers for the index and the request logs. Placeholder prices; every volume, share and storage price ASSUMED."""
from costlab.kgraph import graph_index, vector_index, graph_refresh, query_cost, tier_bill

CORPUS, Q, GLOBAL = 18_000_000, 1_200_000, 0.02        # tokens; questions a month; share that are global

def main():
    ext, summ, tot = graph_index(CORPUS)
    print(f"build: vector embeddings ${vector_index(CORPUS):,.2f}; graph extraction ${ext:,.0f} + community "
          f"summaries ${summ:,.0f} = ${tot:,.0f}")
    up = graph_refresh(CORPUS, 0.05, 0.5)
    print(f"upkeep a month at 5% churn: refresh ${up:,.0f}; nightly full rebuild ${tot * 30:,.0f}")
    qv, qg = query_cost("vector"), query_cost("global")
    print(f"per question: vector or local ${qv:.3f}; global map-reduce over 200 communities ${qg:.3f}")
    g = Q * GLOBAL
    store = 1500
    rows = [("vector only", Q * qv, 0),
            ("graph for every question", Q * qg + up + tot / 12 + store, 0),
            ("graph for global only", (Q - g) * qv + g * qg + up + tot / 12 + store, g),
            ("same, router 1% false +", (Q - g) * qv + g * qg + 0.01 * (Q - g) * (qg - qv) + up + tot / 12 + store, g),
            ("same, router 10% false +", (Q - g) * qv + g * qg + 0.10 * (Q - g) * (qg - qv) + up + tot / 12 + store, g)]
    print(f"{'design':<26}{'$/month':>10}{'gain':>9}{'net':>10}")
    for name, cost, gq in rows:
        gain = gq * (0.75 - 0.45) * 6.0 if gq else (Q * GLOBAL * 0.30 * 6.0 if "every" in name else 0)
        print(f"{name:<26}{cost:>10,.0f}{gain:>9,.0f}{gain - (cost - rows[0][1]):>10,.0f}")

    print("\nlogs, 108 GB a month compressed; $/GB-month searchable 0.50, object 0.023, archive 0.002")
    prices = {"searchable": 0.50, "object": 0.023, "archive": 0.002}
    for name, pol in (("all searchable", [("searchable", None)]),
                      ("30 d / 12 m / archive", [("searchable", 1), ("object", 12), ("archive", None)])):
        for m in (36, 84):
            gb, usd = tier_bill(m, 0, 108, pol, prices)
            print(f"  month {m} {name:<22}" + ", ".join(f"{t[:6]} {v:,.0f}" for t, v in gb.items() if v) + f" GB; ${usd:,.0f}")
    print("vector index, 492 GB in memory form; $/GB-month memory 3.00, disk-based 0.25")
    for hot in (1.0, 0.3):
        print(f"  {hot:.0%} in memory: ${492 * hot * 3.00 + 492 * (1 - hot) * 0.25:,.0f} a month")

if __name__ == "__main__": main()
