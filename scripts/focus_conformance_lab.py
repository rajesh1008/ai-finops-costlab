#!/usr/bin/env python3
"""Chapter 6: conformance checks on the ingested October table, then on the same table with four injected
faults. Invented data; no API calls. Writes runs/simulated/focus-conformance-2026-12-01.txt."""
import io, json, pathlib, sys
from collections import Counter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.focusingest import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")

root = pathlib.Path(__file__).resolve().parents[1]
fx = json.loads((root / "fixtures/fieldstone_exports_2026-10.json").read_text())
rows = []
for issuer, rs in fx["vendor_exports"].items():
    rows += from_vendor_export(rs, issuer)
rows += from_cloud_cur(fx["cloud_cur_delivery_1"], 1) + from_cloud_cur(fx["cloud_cur_delivery_2"], 2)
rows += from_foreign_invoice(fx["azure_invoice_cad"], "Microsoft", "CAD")
table = to_usd(latest_delivery(billing_only(rows)), {"CAD": fx["rates"]["CAD"]})

def summary(label, t):
    v = conformance(t, fx["invoices_usd"])
    p(f"{label}: {len(t)} rows, {len(v)} violations")
    for (col, rule), n in Counter((c, r) for _, c, r in v).most_common():
        p(f"  {n:>3d} x {col}: {rule}")

summary("as ingested", table)
pr = [r for r in table if r["ChargeCategory"] == "Purchase"][0]
p(f"  the Purchase row: InvoiceIssuerName={pr['InvoiceIssuerName']}, SkuId={pr['SkuId']},")
p(f"  ConsumedQuantity={pr['ConsumedQuantity']}, ConsumedUnit={pr['ConsumedUnit']}, x_BilledCostUSD={pr['x_BilledCostUSD']}")
fixed = conform(table)
summary("after conform()", fixed)
bad = [dict(r) for r in fixed]
bad[0]["ChargeCategory"] = "Discount"                                   # a vendor's own label
bad[1] = dict(bad[1], ChargeCategory="Tax")                             # a tax line that kept its quantity
bad[2] = dict(bad[2], BilledCost=None)                                  # an empty amount
bad.append(dict(bad[3], ChargePeriodStart="2026-10-01", ChargePeriodEnd="2026-10-01", ConsumedQuantity=None))
summary("with four injected faults", bad)
p("(the invoice rule fires on the duplicated row; the conformed table reconciles to every invoice)")
(root / "runs/simulated/focus-conformance-2026-12-01.txt").write_text(buf.getvalue())
