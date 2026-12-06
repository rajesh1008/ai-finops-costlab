#!/usr/bin/env python3
"""Chapter 6: ingest five vendor exports, a cloud cost file delivered twice and a CAD invoice into one
FOCUS-shaped table, then reconcile by invoice issuer. Invented data; no API calls."""
import json
from pathlib import Path
from costlab.focusingest import *

fx = json.loads((Path(__file__).resolve().parent.parent / "fixtures/fieldstone_exports_2026-10.json").read_text())
rows = []
for issuer, rs in fx["vendor_exports"].items():
    rows += from_vendor_export(rs, issuer)
rows += from_cloud_cur(fx["cloud_cur_delivery_1"], 1) + from_cloud_cur(fx["cloud_cur_delivery_2"], 2)
rows += from_foreign_invoice(fx["azure_invoice_cad"], "Microsoft", "CAD")
meter = from_cloud_cur(fx["meter_rows"], 1)
for m in meter:
    m["x_Source"] = "meter"
rows += meter
print(f"== loaded {len(rows)} rows from {len({r['x_Source'] for r in rows})} kinds of source")
print(f"naive sum of BilledCost: {naive_total(rows):,.2f} (mixed currencies, both AWS deliveries, meter rows)")

step1 = billing_only(rows)
print(f"drop meter rows:          {naive_total(step1):,.2f}")
step2 = latest_delivery(step1)
print(f"keep latest AWS delivery: {naive_total(step2):,.2f}")
step3 = to_usd(step2, {"CAD": fx["rates"]["CAD"]})
print(f"convert CAD at 1.39:      {sum(r['x_BilledCostUSD'] for r in step3):,.2f} USD")

print("\n== reconciliation by invoice issuer (USD)")
for k, (a, b, d, ok) in reconcile(step3, fx["invoices_usd"]).items():
    print(f"{k:22s} table {a:>10,.2f}  invoice {b:>10,.2f}  diff {d:>9,.2f}  {'ok' if ok else 'CHECK'}")

print("\n== the same check with the first AWS delivery kept instead of the restated one")
first = [r for r in billing_only(rows) if not (r["x_Source"] == "cloud-cur" and r["x_Delivery"] == 2)]
a, b, d, ok = reconcile(to_usd(first, {"CAD": fx["rates"]["CAD"]}), fx["invoices_usd"])["AWS"]
print(f"AWS table {a:,.2f} against invoice {b:,.2f}: diff {d:,.2f}")
