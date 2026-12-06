import pytest
from costlab.glbridge import *


def test_fixture_classifies_to_180000_with_visible_suspense():
    c = classify(load_lines())
    t = totals_by_account(c)
    assert sum(t.values()) == pytest.approx(180000)
    assert t[SUSPENSE] == pytest.approx(43400 + 18000 + 16000)     # mixed, untagged Vertex, untagged GPU hours
    assert all(ln["rule_version"] == "2026-10-v1" for ln in c)


def test_mixed_line_never_lands_in_cost_of_revenue_by_rule():
    c = classify(load_lines())
    mixed = [ln for ln in c if ln["unit"] == "mixed"][0]
    assert mixed["account"] == SUSPENSE


def test_clearing_suspense_preserves_total_and_leaves_unallocated_visible():
    c = classify(load_lines())
    part = clear_suspense(c, {"generate content": 1.0})
    assert sum(totals_by_account(part).values()) == pytest.approx(180000)
    assert totals_by_account(part)[SUSPENSE] == pytest.approx(43400 + 16000)


def test_journals_balance_and_true_up_equals_gap():
    c = clear_suspense(classify(load_lines()), {"input and output mixed gpt-4o and gpt-4o-mini": 0.8,
                                                 "generate content": 1.0, "GPU inference endpoint hours": 0.6})
    w = totals_by_account(c)
    a = accrual_journal(176500, w)
    i = invoice_journal(c, 176500)
    assert balanced(a) and balanced(i)
    expense_total = sum(d - cr for acct, d, cr in a + i if acct not in (ACCRUED, AP))
    assert expense_total == pytest.approx(180000)


def test_prepaid_schedule_and_breakage():
    s = prepaid_schedule(300000, 12, [22000 + 500 * m for m in range(12)])
    assert s["breakage"] == pytest.approx(300000 - sum(22000 + 500 * m for m in range(12)))
    s2 = prepaid_schedule(100000, 3, [50000, 50000, 50000])
    assert s2["rows"][-1]["overage"] == 50000 and s2["breakage"] == 0


def test_depreciation_and_reconcile():
    assert straight_line_depreciation(250000, 25000, 48) == pytest.approx(4687.5)
    r = reconcile(1000, {"a": 600, "b": 410}, {"fx": 10})
    assert r["difference"] == 10 and r["unexplained"] == 0
