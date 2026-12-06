from costlab.memorylife import simulate_store, monthly_cost, wake_cost


def test_keep_all_grows_and_goes_stale():
    s = simulate_store("keep-all")
    assert abs(s[-1]["items"] - 480) < 1e-6
    assert s[-1]["stale_share"] > s[5]["stale_share"] > s[0]["stale_share"]


def test_ttl_bounds_store_but_drops_true_items():
    s = simulate_store("ttl")[-1]
    assert s["items"] <= 120 + 1e-6 and s["dropped_true"] > 0


def test_cap_holds_cap():
    assert simulate_store("cap")[-1]["items"] <= 200 + 1e-6


def test_consolidation_lowest_stale_share_and_has_a_cost():
    shares = {p: simulate_store(p)[-1]["stale_share"] for p in ("keep-all", "ttl", "cap", "consolidate")}
    assert min(shares, key=shares.get) == "consolidate"
    assert monthly_cost(simulate_store("consolidate")[-1])["consolidation"] > 0


def test_injection_linear_in_k():
    s = simulate_store("keep-all")[-1]
    assert abs(monthly_cost(s, k=16)["injection"] - 2 * monthly_cost(s, k=8)["injection"]) < 1e-12


def test_polling_dwarfs_events():
    w = wake_cost(72, 3, 12_000)
    assert w["polls"] == 288 and abs(w["polling"] - 3.60) < 1e-9 and w["events"] < 0.02
