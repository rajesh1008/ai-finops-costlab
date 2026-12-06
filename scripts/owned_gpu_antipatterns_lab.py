#!/usr/bin/env python3
"""Chapter 28: owned accelerators and the procurement and accounting entries A49 to A55. ASSUMED prices, rates,
lives and volumes; the interruption rate is derived from the Llama 3 report (419 unexpected interruptions in
54 days on up to 16,384 GPUs)."""
from costlab.ownedgpu import annual_owned, per_busy_hour, book_vs_market, impairment, opex_to_capex, breakage, failures

def main():
    a = annual_owned(64, 37_500, 5, 1.275, 1.3, 0.12, 180, 240_000)
    print("64 GPUs at $37,500, 5-year life; 1.275 kW each; PUE 1.3; $0.12/kWh;")
    print("colo $180/kW-month; ops $240,000")
    print("  " + ", ".join(f"{k} ${v:,.0f}" for k, v in a.items()))
    for u in (0.22, 0.60):
        print(f"  per busy GPU-hour at {u:.0%} utilisation: ${per_busy_hour(a['total'], 64, u):.2f}")
    run = a["total"] - a["depreciation"]
    print(f"\nowned against renting the same busy hours (60%), market $3.50/GPU-h falling 30% a year; running ${run:,.0f}")
    print(f"{'year':>4}{'owned':>11}{'rent':>11}{'owned-rent':>12}{'run-rent':>11}")
    tot_o = tot_r = 0
    for y, o, r, d in book_vs_market(64, 37_500, 5, 3.50, 0.30, 64 * 8760 * 0.6, run):
        tot_o += o; tot_r += r
        print(f"{y:>4}{o:>11,.0f}{r:>11,.0f}{d:>12,.0f}{run - r:>11,.0f}")
    print(f"  five years: owned ${tot_o:,.0f}, rent ${tot_r:,.0f}")
    c, w = impairment(64 * 37_500, 5, 2, 64 * 37_500 * 0.25)
    print(f"\nyear 2 carrying value ${c:,.0f}; resale 25% of cost; write-down ${w:,.0f}")
    o = opex_to_capex(1_200_000, 2_400_000, 5, 500_000)
    m = lambda v: f"{'-' if v < 0 else ''}${abs(v):,.0f}"
    print(f"API to owned, year one: operating expense {m(o['opex_before'])} -> {m(o['opex_after'])} "
          f"(reported saving {m(o['reported_saving'])})")
    print(f"  cash out {m(o['cash_after'])} against {m(o['opex_before'])} (cash saving {m(o['cash_saving'])})")
    print(f"$1,000,000 commitment drawn 78%: breakage ${breakage(1_000_000, 0.78):,.0f}")
    rate = 419 / 54 / 16_384
    n, usd = failures(512, 30, rate, 1.5, per_busy_hour(a['total'], 64, 0.60))
    print(f"interruptions a GPU-day {rate:.5f}; 512-GPU job for 30 days: {n:.1f} interruptions, ${usd:,.0f} of lost work")

if __name__ == "__main__": main()
