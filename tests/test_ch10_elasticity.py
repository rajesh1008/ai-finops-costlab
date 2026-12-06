import pytest
from costlab.elasticity import *


def test_lerner_optimum_is_the_profit_maximum():
    a, e, c = 1e5, -1.8, 6.0
    ps = optimal_price(e, c)
    assert (ps - c) / ps == pytest.approx(-1 / e)
    assert profit(a, e, ps, c) > max(profit(a, e, ps * 0.9, c), profit(a, e, ps * 1.1, c))


def test_inelastic_has_no_optimum():
    with pytest.raises(ValueError):
        optimal_price(-0.8, 6)


def test_fit_recovers_elasticity_without_noise():
    prices = [10, 15, 20, 30]
    e, se, a = fit_loglog(prices, [demand(500, -1.5, p) for p in prices])
    assert e == pytest.approx(-1.5) and se == pytest.approx(0, abs=1e-9) and a == pytest.approx(500)


def test_arc_elasticity_symmetric():
    assert arc_elasticity(20, 900, 25, 700) == pytest.approx(arc_elasticity(25, 700, 20, 900))
