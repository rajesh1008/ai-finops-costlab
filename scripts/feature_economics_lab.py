#!/usr/bin/env python3
"""Chapter 6: feature lifecycle costs. ASSUMED inputs; no network or API calls."""
from costlab.feature_economics import fieldstone_plans, fallback_breakeven, backfill_cost

if __name__ == "__main__":
    plans = fieldstone_plans()
    print("mode: simulated; rates and stale shares are assumptions")
    print("plan                 direct      fallback      economic total")
    for name, plan in plans.items():
        print(f"{name:16} ${plan.direct():9,.2f} ${plan.fallback():11,.2f} ${plan.economic_total():14,.2f}")
    print(f"hourly vs daily break-even fallback: ${fallback_breakeven(plans['daily'], plans['hourly']):.6f}")
    print(f"stream vs hourly break-even fallback: ${fallback_breakeven(plans['hourly'], plans['stream']):.6f}")
    print(f"isolated backfill: ${backfill_cost('2.8', '6.25', 28, '1.8', 20_000_000, '0.5', 5):.2f}")
