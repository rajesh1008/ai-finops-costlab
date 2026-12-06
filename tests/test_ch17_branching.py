import math
import pytest
from costlab.branching import *


def test_expected_cost_formula():
    assert expected_cost(0.0011, 0.8) == pytest.approx(0.0055)
    with pytest.raises(ValueError):
        expected_nodes(1.0)


@pytest.mark.parametrize("pmf", [geometric_pmf, borel_pmf])
def test_pmfs_sum_to_one_and_have_mean_1_over_1_minus_b(pmf):
    b = 0.6
    s = sum(pmf(k, b) for k in range(1, 3000))
    m = sum(k * pmf(k, b) for k in range(1, 3000))
    assert s == pytest.approx(1, abs=1e-9)
    assert m == pytest.approx(1 / (1 - b), rel=1e-6)


def test_borel_variance_matches_branching_formula():
    b = 0.5
    m = sum(k * borel_pmf(k, b) for k in range(1, 4000))
    v = sum(k * k * borel_pmf(k, b) for k in range(1, 4000)) - m * m
    assert v == pytest.approx(variance_nodes(b, b), rel=1e-6)   # Poisson offspring: sigma^2 = b


def test_fanout_tail_is_heavier_than_sequential_at_same_mean():
    assert tail(borel_pmf, 0.8, 16) > 2 * tail(geometric_pmf, 0.8, 16)
    assert spend_share_above(borel_pmf, 0.8, 16) > 3 * spend_share_above(geometric_pmf, 0.8, 16)


def test_cap_saves_more_on_fanout():
    seq = 1 - capped_expected_nodes(geometric_pmf, 0.8, 16) / 5
    fan = 1 - capped_expected_nodes(borel_pmf, 0.8, 16) / 5
    assert fan > 5 * seq


def test_capped_expectation_equals_simulation():
    r = simulate(0.8, 0.001, 20000, "fanout", cap=16, seed=3)
    sim = sum(n for n, _ in r) / len(r)
    assert sim == pytest.approx(capped_expected_nodes(borel_pmf, 0.8, 16), rel=0.03)


def test_simulation_mean_close_to_formula():
    for shape in ("sequential", "fanout"):
        r = simulate(0.8, 0.001, 20000, shape, seed=11)
        assert sum(n for n, _ in r) / len(r) == pytest.approx(5.0, rel=0.05)


def test_stopping_rule():
    haz = [0.3, 0.2, 0.1, 0.05, 0.01]
    assert stopping_step(haz, 1.0, 0.04) == 4
    assert stopping_step(haz, 1.0, 0.5) == 0
    v = run_value(haz, 1.0, 0.04, 4)
    assert v["success"] == pytest.approx(1 - 0.7 * 0.8 * 0.9 * 0.95)
