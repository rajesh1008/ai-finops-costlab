from decimal import Decimal as D
import pytest
from costlab.decision_views import first_period_views

BASE = dict(commitment=D('12000'), periods=12, usage=D('2400'), credit=D('400'), labour=D('1500'), attempts=5000, accepted=4000)

def run(**kwargs):
    return first_period_views(**(BASE | kwargs))

def test_worked_example():
    x = run()
    assert (x.billed, x.effective_technology, x.delivery, x.future_period_allocation, x.per_attempt, x.per_accepted) == tuple(map(D, ['14000','3000','4500','11000','.90','1.125']))

def test_failed_outcomes_in_numerator():
    assert run(accepted=3200, labour=D('1000')).per_accepted == D('1.25')

def test_no_accepted_outcome():
    assert run(accepted=0).per_accepted is None

def test_no_attempts():
    assert run(accepted=0, attempts=0).per_attempt is None

def test_no_future_period():
    assert run(periods=1).future_period_allocation == 0

@pytest.mark.parametrize('change', [dict(periods=0), dict(accepted=5001), dict(attempts=-1), dict(credit=D('2401')), dict(usage=D('-1')), dict(labour=D('NaN'))])
def test_invalid_input(change):
    with pytest.raises(ValueError): run(**change)
