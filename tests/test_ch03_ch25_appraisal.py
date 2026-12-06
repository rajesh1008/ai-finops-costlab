from costlab.appraisal import npv, irr, payback_month, project_flows, realisation, expected_npv, best_portfolio, greedy, loss_probability


def test_npv_zero_rate_is_sum():
    assert abs(npv(0.0, [-100, 50, 60]) - 10) < 1e-9


def test_irr_makes_npv_zero():
    f = project_flows(240_000, 24_083)
    r = irr(f)
    assert r is not None and abs(npv(r, f)) < 1.0


def test_payback_and_discounted_payback_order():
    f = project_flows(240_000, 24_083)
    assert payback_month(f) == 11 and payback_month(f, 0.10) == 12


def test_low_case_npv_negative_high_positive():
    lo, hi = project_flows(240_000, 7_588), project_flows(240_000, 40_578)
    assert npv(0.10, lo) < 0 < npv(0.10, hi)


def test_realisation_ratio_cumulative():
    rows = realisation([10, 10], [10, 10], [0, 10])
    assert rows[-1][3] == 0.5


P = {"a": dict(build=100, net=10, p=0.5), "b": dict(build=60, net=4, p=1.0), "c": dict(build=60, net=4, p=1.0)}


def test_exact_search_never_worse_than_greedy():
    best, v = best_portfolio(P, 120, 0.10, 36)
    for key in (lambda n: P[n]["net"], lambda n: expected_npv(P[n], 0.10, 36)):
        g = greedy(P, 120, key)
        assert v >= sum(expected_npv(P[n], 0.10, 36) for n in g) - 1e-9


def test_loss_probability_bounds():
    assert loss_probability(P, ("b",), 0.10) == 0.0
    assert abs(loss_probability(P, ("a",), 0.10) - 0.5) < 1e-12
