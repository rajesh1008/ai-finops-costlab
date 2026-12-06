"""Chapter 6: three providers' billing exports into one FOCUS-shaped table, reconciled to invoices.

The column names follow the ratified FOCUS core columns (BilledCost, EffectiveCost, BillingCurrency,
ChargeCategory, ChargePeriodStart, ServiceProviderName, InvoiceIssuerName, InvoiceId, ConsumedQuantity,
ConsumedUnit, SkuId); x_ columns are this kit's own. The export shapes below are invented to resemble the
three common forms: a vendor usage export, a cloud cost-and-usage file, and an invoice in another currency.
Amounts are Fieldstone's invented October figures (fixtures/fieldstone_invoices.json)."""
from collections import defaultdict

PERIOD = "2026-10-01"


def from_vendor_export(rows, issuer):
    """A model vendor's own usage export: one row per model and token class, in USD."""
    out = []
    for r in rows:
        out.append({"ChargePeriodStart": PERIOD, "ServiceProviderName": issuer, "InvoiceIssuerName": issuer,
                    "InvoiceId": r["invoice"], "ChargeCategory": "Usage", "SkuId": r["sku"],
                    "ConsumedQuantity": r["qty"], "ConsumedUnit": r["unit"], "BillingCurrency": "USD",
                    "BilledCost": r["usd"], "EffectiveCost": r["usd"], "x_Source": "vendor-export",
                    "x_Delivery": 1, "x_Product": r.get("product")})
    return out


def from_cloud_cur(rows, delivery):
    """A cloud cost-and-usage file. The cloud is both provider and invoice issuer; the model developer
    goes in an x_ column. A later delivery of the same period restates the earlier one."""
    out = []
    for r in rows:
        out.append({"ChargePeriodStart": PERIOD, "ServiceProviderName": "AWS", "InvoiceIssuerName": "AWS",
                    "InvoiceId": r["invoice"], "ChargeCategory": r.get("category", "Usage"), "SkuId": r["sku"],
                    "ConsumedQuantity": r["qty"], "ConsumedUnit": r["unit"], "BillingCurrency": "USD",
                    "BilledCost": r["usd"], "EffectiveCost": r["usd"], "x_Source": "cloud-cur",
                    "x_Delivery": delivery, "x_ModelDeveloper": r.get("developer"), "x_Product": r.get("product")})
    return out


def from_foreign_invoice(rows, issuer, currency):
    out = []
    for r in rows:
        out.append({"ChargePeriodStart": PERIOD, "ServiceProviderName": issuer, "InvoiceIssuerName": issuer,
                    "InvoiceId": r["invoice"], "ChargeCategory": r.get("category", "Usage"), "SkuId": r["sku"],
                    "ConsumedQuantity": r["qty"], "ConsumedUnit": r["unit"], "BillingCurrency": currency,
                    "BilledCost": r["amount"], "EffectiveCost": r["amount"], "x_Source": "invoice",
                    "x_Delivery": 1, "x_Product": r.get("product")})
    return out


def latest_delivery(rows):
    """Keep only the latest delivery for each (issuer, period, source)."""
    best = {}
    for r in rows:
        k = (r["InvoiceIssuerName"], r["ChargePeriodStart"], r["x_Source"])
        best[k] = max(best.get(k, 0), r["x_Delivery"])
    return [r for r in rows if r["x_Delivery"] == best[(r["InvoiceIssuerName"], r["ChargePeriodStart"], r["x_Source"])]]


def billing_only(rows):
    """Meter rows estimate cost; they must never be summed with billed rows."""
    return [r for r in rows if r["x_Source"] != "meter"]


def to_usd(rows, rates):
    """Add x_BilledCostUSD with the rate and its source kept on the row."""
    out = []
    for r in rows:
        rate = 1.0 if r["BillingCurrency"] == "USD" else rates[r["BillingCurrency"]]
        out.append(dict(r, x_BilledCostUSD=round(r["BilledCost"] / rate, 2), x_RateUsed=rate))
    return out


def naive_total(rows):
    return round(sum(r["BilledCost"] for r in rows), 2)


def by_issuer(rows, field="x_BilledCostUSD"):
    t = defaultdict(float)
    for r in rows:
        t[r["InvoiceIssuerName"]] += r[field]
    return {k: round(v, 2) for k, v in sorted(t.items())}


def reconcile(rows, invoices: dict, tolerance=0.01):
    """invoices: issuer -> invoice total in USD. Returns issuer -> (table, invoice, difference, ok)."""
    t = by_issuer(rows)
    res = {}
    for k in sorted(set(t) | set(invoices)):
        a, b = t.get(k, 0.0), invoices.get(k, 0.0)
        res[k] = (a, b, round(a - b, 2), abs(a - b) <= tolerance)
    return res


# Conformance checks (Chapter 6). Rules read from the FOCUS column definitions on 1 December 2026; each check
# names the column and the rule. This is a subset that an ingestion job can run on every load, not a full
# conformance suite.
MANDATORY = ("BilledCost", "BillingCurrency", "ChargeCategory", "ChargePeriodStart", "ChargePeriodEnd",
             "InvoiceIssuerName", "ServiceProviderName")
ALLOWED_CATEGORY = {"Usage", "Purchase", "Tax", "Credit", "Adjustment"}


def conformance(rows, invoices: dict | None = None, tolerance: float = 0.01) -> list:
    """Return (row index or issuer, column, rule) for every violation found."""
    out = []
    for i, r in enumerate(rows):
        for c in MANDATORY:
            if r.get(c) in (None, ""):
                out.append((i, c, "mandatory column is null or missing"))
        cat = r.get("ChargeCategory")
        if cat not in (None, "") and cat not in ALLOWED_CATEGORY:
            out.append((i, "ChargeCategory", f"'{cat}' is not an allowed value"))
        q = r.get("ConsumedQuantity")
        if cat in ALLOWED_CATEGORY - {"Usage"} and q is not None:
            out.append((i, "ConsumedQuantity", f"must be null when ChargeCategory is {cat}"))
        if cat == "Usage" and q is None and r.get("ChargeClass") != "Correction":
            out.append((i, "ConsumedQuantity", "must not be null on a Usage row"))
        s, e = r.get("ChargePeriodStart"), r.get("ChargePeriodEnd")
        if s and e and e <= s:
            out.append((i, "ChargePeriodEnd", "must be after ChargePeriodStart (exclusive end)"))
    if invoices:
        for issuer, (table, invoice, diff, ok) in reconcile(rows, invoices, tolerance).items():
            if not ok:
                out.append((issuer, "BilledCost", f"sum differs from the invoice by {diff:,.2f}"))
    return out


def add_period_end(rows, end: str = "2026-11-01"):
    return [dict(r, ChargePeriodEnd=end) for r in rows]


def conform(rows, end: str = "2026-11-01"):
    """The two repairs the October table needs: an exclusive period end, and no quantity on a non-Usage row
    (the quantity moves to an x_ column so nothing is lost)."""
    out = []
    for r in add_period_end(rows, end):
        if r.get("ChargeCategory") != "Usage" and r.get("ConsumedQuantity") is not None:
            r = dict(r, x_ConsumedQuantityAsBilled=r["ConsumedQuantity"], ConsumedQuantity=None)
        out.append(r)
    return out
