import pytest
from costlab.carbon import *
from costlab.cases import CASES, CH8, CH25, per_outcome, ai_share, monthly_net, payback_months, gate_passes, benefit_per_outcome


def test_energy_rises_as_utilisation_falls():
    e = [energy_per_request_wh(0.284, u, 700, 100, 1.3, 1.2) for u in (1.0, 0.5, 0.125)]
    assert e[0] < e[1] < e[2]
    assert e[0] == pytest.approx(700 * 0.284 / 3600 * 1.56)


def test_sci_is_operational_plus_embodied():
    assert sci_g(1.0, 400, 0.05) == pytest.approx(0.4 + 0.05)
    assert embodied_g_per_request(1, 1, 1000) == pytest.approx(1.0)


def test_cases_are_twelve_and_outcomes_positive():
    assert len(CASES) == 13
    for c in CASES.values():
        assert 0 < c["outcomes"] <= c["attempts"]
        assert per_outcome(c["lines"], c["outcomes"]) > 0 and 0 < ai_share(c["lines"]) <= 1


def test_every_case_carries_the_full_spec():
    assert set(CH8) | set(CH25) == set(CASES)
    for c in CASES.values():
        for key in ("build", "platform", "basis", "gate", "cash_share"):
            assert key in c
        assert gate_passes(c)


def test_cash_basis_never_exceeds_paper_basis():
    for c in CASES.values():
        assert monthly_net(c, cash=True) <= monthly_net(c) + 1e-9


def test_counterfactual_cases_lose_on_low_count():
    assert payback_months(CASES["retail"], CASES["retail"]["low_outcomes"], cash=True) is None
    assert payback_months(CASES["pharmaceutical"], cash=True) is None
    assert abs(benefit_per_outcome(CASES["legal"]) - 112.5) < 1e-9
