from decimal import Decimal as D
import pytest
from costlab.value_mix import Segment, evaluate, rate_bridge


def test_equal_rates_different_value():
    a = evaluate([Segment(5000,'.9',2,'.8','.5'),Segment(5000,'.3',10,'.8','.5')],1000)
    b = evaluate([Segment(5000,'.6',2,'.8','.5'),Segment(5000,'.6',10,'.8','.5')],1000)
    assert a['success_rate'] == b['success_rate'] == D('.6')
    assert a['gross'] == 24000 and b['gross'] == 36000
    assert a['cost'] == b['cost'] == 11000
    assert a['net'] == 13000 and b['net'] == 25000
    assert a['value_weighted_success'] == D('.4')
    assert b['value_weighted_success'] == D('.6')

@pytest.mark.parametrize('args', [(0,.5,2,1,0),(True,.5,2,1,0),(1,1.1,2,1,0),(1,-.1,2,1,0),(1,.5,-2,1,0),(1,.5,2,'NaN',0),(1,.5,2,1,-1)])
def test_invalid_segment(args):
    with pytest.raises(ValueError): Segment(*args)

def test_no_outcomes():
    assert evaluate([Segment(1,0,2,1,0)])['cost_per_success'] is None

def test_zero_value():
    assert evaluate([Segment(1,1,0,1,0)])['value_weighted_success'] is None

@pytest.mark.parametrize('segments,fixed', [([],0),([Segment(1,1,1,1,1)],-1)])
def test_invalid_evaluation(segments,fixed):
    with pytest.raises(ValueError): evaluate(segments,fixed)

def test_bridge():
    b=rate_bridge('.62','.67','.71')
    assert b['definition_change']==D('.05') and b['remaining_change']==D('.04')
    assert b['total_change']==D('.09')
    assert b['fixed_cost_per_attempt_change']==D('.67')/D('.71')-1

def test_bridge_zero():
    assert rate_bridge(0,0,0)['fixed_cost_per_attempt_change'] is None

def test_invalid_bridge():
    with pytest.raises(ValueError): rate_bridge(0,1.1,1)
