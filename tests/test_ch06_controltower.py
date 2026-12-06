from costlab.controltower import PRODUCTS, simulate, status, actions


def _table():
    rows = simulate()
    budgets = {n: q["oct"] * 30 / 31 * 1.05 for n, q in PRODUCTS.items()}
    return {t["product"]: t for t in status(rows, budgets)}


def test_injected_faults_are_found():
    t = _table()
    assert t["nl-query"]["signals"]["anomaly"][0] == "red"
    assert t["nl-query"]["signals"]["budget"][0] == "red"
    assert t["knowledge-assistant"]["signals"]["coverage"][0] == "red"
    assert t["contract-extraction"]["signals"]["unit cost"][0] == "red"
    assert t["data-prep-assistant"]["signals"]["freshness"][0] == "amber"


def test_quiet_products_stay_green():
    t = _table()
    for n in ("support-agent", "report-pipeline", "alert-explainer"):
        assert all(col == "green" for col, _ in t[n]["signals"].values())


def test_actions_sorted_and_keep_zero_dollar_signals():
    a = actions(list(_table().values()))
    assert [x[0] for x in a] == sorted([x[0] for x in a], reverse=True)
    assert any(x[2] == "freshness" for x in a)
