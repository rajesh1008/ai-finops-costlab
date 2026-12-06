#!/usr/bin/env python3
"""Chapter 23: the October 2026 Fieldstone invoice (synthetic fixture, $180,000) carried into the general ledger.
Account codes, the rule table, the allocation shares, the prepaid commitment and the accelerator purchase are
ASSUMED examples. The accrual figure reuses Chapter 9's rule; the arithmetic here is offline and seeded by nothing."""
from costlab.glbridge import *

lines = classify(load_lines())
print("== October lines by account, rule table 2026-10-v1")
for a, v in totals_by_account(lines).items():
    print(f"{a:52s} ${v:>10,.0f}")
print(f"{'total':52s} ${sum(totals_by_account(lines).values()):>10,.0f}")

alloc = {"input and output mixed gpt-4o and gpt-4o-mini": 0.80, "generate content": 1.00,
         "GPU inference endpoint hours": 0.60}
cleared = clear_suspense(lines, alloc)
print("\n== after the pre-close allocation (ASSUMED shares: mixed line 80% customer-facing, Vertex 100%, GPU endpoint 60%)")
for a, v in totals_by_account(cleared).items():
    print(f"{a:52s} ${v:>10,.0f}")
cor = totals_by_account(cleared)[COST_OF_REVENUE]
print(f"AI in cost of revenue: ${cor:,.0f} of $180,000 ({cor/180000:.1%})")

print("\n== gross-margin effect on an ASSUMED $11.67m month of revenue ($140m ARR / 12)")
rev = 140e6 / 12
for label, c in (("all AI spend in opex", 0.0), ("as classified", cor), ("all AI spend in cost of revenue", 180000)):
    print(f"{label:34s} AI share of revenue in COGS {c/rev:.2%}")

w = totals_by_account(cleared)
print("\n== day-three accrual (ASSUMED $176,500 from Chapter 9's meter-times-ratio rule), split by the meter's shares")
acc = accrual_journal(176_500, w)
for a, d, c in acc:
    print(f"{a:52s} Dr {d:>10,.2f}  Cr {c:>10,.2f}")
print(f"balanced: {balanced(acc)}")
print("== invoice day: reverse the accrual, book the true-up, credit payables")
inv = invoice_journal(cleared, 176_500)
for a, d, c in inv:
    print(f"{a:52s} Dr {d:>10,.2f}  Cr {c:>10,.2f}")
print(f"balanced: {balanced(inv)}; true-up ${180000-176500:,.0f} ({(180000-176500)/180000:.1%} of the invoice)")

print("\n== a prepaid commitment: $300,000 for 12 months, ASSUMED usage $22,000 rising $500 a month")
use = [22000 + 500 * m for m in range(12)]
s = prepaid_schedule(300000, 12, use)
for r in s["rows"][::3]:
    print(f"month {r['month']:2d}: drawn ${r['drawn']:>8,.0f}  balance ${r['balance']:>9,.0f}")
print(f"breakage at term end: ${s['breakage']:,.0f} ({s['breakage']/300000:.1%} of the prepayment)")

print("\n== owning the accelerator instead of renting it (ASSUMED $60,000 all-in for one device and its share of a server, residual $6,000, 36 months)")
dep = straight_line_depreciation(60000, 6000, 36)
print(f"depreciation ${dep:,.0f} a month against rental $16,000; power, space and support are extra and not in this figure")

r = reconcile(180000, {COST_OF_REVENUE: cor, RND: 25200, OPEX_PLATFORM: 180000 - cor - 25200},
              {"accrual true-up booked in November": 0.0})
print(f"\n== reconciliation: cost ledger ${r['cost_ledger']:,.0f}, GL ${r['gl']:,.0f}, unexplained ${r['unexplained']:,.2f}")
