from costlab.entitlements import usage, flat_seats, allowance_seats, pooled, mixed, best_mix, breakeven_requests


def test_usage_shape():
    u = usage()
    assert len(u) == 400 and sum(1 for x in u if x > 0) == 312 and u == sorted(u, reverse=True)


def test_reclaiming_never_costs_more():
    u = usage()
    assert flat_seats(u, reclaim=True) < flat_seats(u)
    assert allowance_seats(u, reclaim=True) <= allowance_seats(u)
    assert pooled(u, reclaim=True) <= pooled(u)


def test_commitment_only_binds_above_need():
    u = usage()
    need = sum(u) * 0.04
    assert pooled(u, commit=need * 0.5) == pooled(u)
    assert abs(pooled(u, commit=need + 1000) - pooled(u) - 1000) < 1e-6


def test_best_mix_beats_both_extremes():
    u = usage()
    k, c = best_mix(u)
    assert c <= mixed(u, 0) and c <= mixed(u, sum(1 for x in u if x > 0))
    assert all(x >= breakeven_requests() - 1 for x in u[:k])
