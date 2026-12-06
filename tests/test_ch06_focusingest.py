import json
from pathlib import Path
import pytest
from costlab.focusingest import *

FX = json.loads((Path(__file__).resolve().parent.parent / "fixtures/fieldstone_exports_2026-10.json").read_text())


def _rows():
    rows = []
    for issuer, rs in FX["vendor_exports"].items():
        rows += from_vendor_export(rs, issuer)
    rows += from_cloud_cur(FX["cloud_cur_delivery_1"], 1) + from_cloud_cur(FX["cloud_cur_delivery_2"], 2)
    rows += from_foreign_invoice(FX["azure_invoice_cad"], "Microsoft", "CAD")
    m = from_cloud_cur(FX["meter_rows"], 1)
    for r in m:
        r["x_Source"] = "meter"
    return rows + m


def test_clean_table_reconciles_to_every_invoice_and_180000():
    clean = to_usd(latest_delivery(billing_only(_rows())), {"CAD": FX["rates"]["CAD"]})
    assert sum(r["x_BilledCostUSD"] for r in clean) == pytest.approx(180_000)
    assert all(ok for *_, ok in reconcile(clean, FX["invoices_usd"]).values())


def test_each_trap_is_caught_by_reconciliation():
    rows = _rows()
    no_dedupe = to_usd(billing_only(rows), {"CAD": 1.39})
    assert reconcile(no_dedupe, FX["invoices_usd"])["AWS"][2] == pytest.approx(36_400)
    with_meter = to_usd(latest_delivery(rows), {"CAD": 1.39})
    assert reconcile(with_meter, FX["invoices_usd"])["AWS"][2] == pytest.approx(20_580)
    raw = latest_delivery(billing_only(rows))
    assert naive_total(raw) - 180_000 == pytest.approx(19_321 - 13_900)


def test_rate_is_kept_on_the_row():
    r = to_usd(from_foreign_invoice(FX["azure_invoice_cad"], "Microsoft", "CAD"), {"CAD": 1.39})[0]
    assert r["x_RateUsed"] == 1.39 and r["BilledCost"] == 19_321.0 and r["x_BilledCostUSD"] == 13_900.0
