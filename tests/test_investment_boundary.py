import pytest
from costlab.appraisal import npv, project_flows
from costlab.investment_boundary import cash_flows, break_even_gross_benefit


def test_fixed_cost_does_not_ramp():
    assert cash_flows(100, 100, 50, 10, [0, .5, 1]) == [-100, -50, -5, 40]


def test_all_variable_equals_net_ramp():
    assert cash_flows(240000, 56083, 0, 32000, [.4,.7]+[1]*34) == pytest.approx(project_flows(240000,24083))


def test_realisation_applied_to_benefits_not_cost():
    assert cash_flows(100, 100, 50, 10, [1], realised_fraction=.6) == [-100, 0]


def test_break_even_replays_to_zero():
    ramp=[.4,.7]+[1]*34
    b=break_even_gross_benefit(240000,32000,0,ramp,.10)
    assert b == pytest.approx(40862.4706432335)
    assert npv(.10,cash_flows(240000,b,32000,0,ramp)) == pytest.approx(0,abs=1e-7)


def test_partial_cash_conversion():
    ramp=[.25,.5,1]
    b=break_even_gross_benefit(100,20,5,ramp,.1,realised_fraction=.6)
    assert npv(.1,cash_flows(100,b,20,5,ramp,realised_fraction=.6)) == pytest.approx(0,abs=1e-7)


def test_zero_exposure_unfundable():
    assert break_even_gross_benefit(100,0,0,[0],.1) is None
    assert break_even_gross_benefit(100,0,0,[1],.1,realised_fraction=0) is None
    assert break_even_gross_benefit(0,0,0,[0],.1) == 0


@pytest.mark.parametrize('ramp', [[], [-.1], [1.01], [float('nan')], [True]])
def test_invalid_ramp(ramp):
    with pytest.raises(ValueError): cash_flows(100,100,20,0,ramp)


@pytest.mark.parametrize('rate', [-1,-2,float('inf'),float('nan')])
def test_invalid_discount(rate):
    with pytest.raises(ValueError): break_even_gross_benefit(100,20,0,[1],rate)


@pytest.mark.parametrize('fraction', [-1,1.01,float('nan')])
def test_invalid_fraction(fraction):
    with pytest.raises(ValueError): cash_flows(100,100,20,0,[1],realised_fraction=fraction)


def test_fixed_ramp_penalty_is_discounted_cost_difference():
    ramp=[.4,.7]+[1]*34
    f=cash_flows(240000,56083,32000,0,ramp)
    l=project_flows(240000,24083)
    assert npv(.1,l)-npv(.1,f) == pytest.approx(32000*(.6*1.1**(-1/12)+.3*1.1**(-2/12)))
