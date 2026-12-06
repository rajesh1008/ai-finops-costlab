import pytest
from costlab.edos import *

P = Prices()


def test_history_resend_is_quadratic_in_steps():
    one = request_cost(P, 0, 0, steps=1, growth_per_step=1000)
    ten = request_cost(P, 0, 0, steps=10, growth_per_step=1000)
    assert one == 0
    assert ten == pytest.approx(1000 * 45 / 1e6)          # g * n(n-1)/2


def test_request_cost_components():
    assert request_cost(P, 1000, 100, steps=2, system_tokens=500) == pytest.approx((2 * 1500) / 1e6 + 200 * 5 / 1e6)


def test_controls_shrink_per_request_cost_in_order():
    args = dict(attacker_prompt=30000, attacker_output=4000, attacker_steps=6, growth_per_step=900,
                rps=2, hours=12, system_tokens=1500)
    a = attack_loss(P, Controls(), **args)["per_request"]
    b = attack_loss(P, Controls(max_input_tokens=4000), **args)["per_request"]
    c = attack_loss(P, Controls(max_input_tokens=4000, max_output_tokens=800, max_steps=4), **args)["per_request"]
    assert a > b > c


def test_principal_budget_binds_and_scales_with_accounts():
    args = dict(attacker_prompt=4000, attacker_output=800, attacker_steps=4, growth_per_step=900,
                rps=2, hours=12, system_tokens=1500)
    r = attack_loss(P, Controls(per_principal_daily_usd=2, principals=50), **args)
    assert r["binding"] == "principal budgets" and r["loss"] == pytest.approx(100)
    r2 = attack_loss(P, Controls(per_principal_daily_usd=2, principals=5000), **args)
    assert r2["binding"] == "volume"                     # enough fake accounts and the budget stops binding


def test_detection_bound():
    args = dict(attacker_prompt=30000, attacker_output=4000, attacker_steps=6, growth_per_step=900,
                rps=2, hours=12, system_tokens=1500)
    r = attack_loss(P, Controls(detect_minutes=30), **args)
    assert r["loss"] == pytest.approx(r["per_request"] * 2 * 1800)


def test_injection_multiple_grows_faster_than_steps():
    r6 = injection_extra_cost(P, 3, 6, 400, 350, 900, 1500)
    r12 = injection_extra_cost(P, 3, 12, 400, 350, 900, 1500)
    assert r12["multiple"] > 2 * r6["multiple"] * 0.9
    assert r12["multiple"] > (3 + 12) / 3
