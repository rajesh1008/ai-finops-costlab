from decimal import Decimal as D, ROUND_DOWN
import pytest
from costlab.tariff_audit import tier_cost, TierPolicy as P, rounding_bridge

@pytest.mark.parametrize('policy,expected', [(P.WHOLE_REQUEST,'1.2165'),(P.MARGINAL_INPUT,'0.612'),(P.HYBRID,'0.6165')])
def test_three_policies(policy, expected):
    assert tier_cost(200500,600,200000,policy=policy) == D(expected)

@pytest.mark.parametrize('policy',list(P))
def test_exact_boundary(policy):
    assert tier_cost(200000,600,200000,policy=policy) == D('0.609')

def test_inclusive_boundary():
    assert tier_cost(200000,600,200000,policy=P.WHOLE_REQUEST,inclusive=True) == D('1.2135')

def test_rounding_repeated():
    assert rounding_bridge(D('.003407'),6_000_000) == (D('20400'),D('20442'),D('42'))

def test_rounding_sign():
    assert rounding_bridge(D('.00346'),100) == (D('.35'),D('.346'),D('-.004'))

def test_truncation():
    assert rounding_bridge(D('.00346'),100,mode=ROUND_DOWN) == (D('.34'),D('.346'),D('.006'))

@pytest.mark.parametrize('counts', [(-1,0,1),(1.5,0,1),(True,0,1),(1,1,0)])
def test_invalid_counts(counts):
    with pytest.raises(ValueError): tier_cost(*counts,policy=P.WHOLE_REQUEST)

def test_reject_ambiguous_policy():
    with pytest.raises(ValueError): tier_cost(10,1,10,policy='whole_request')

def test_reject_non_decimal_rate():
    with pytest.raises(ValueError): tier_cost(10,1,10,policy=P.WHOLE_REQUEST,low_in=3.0)

def test_reject_non_power_of_ten():
    with pytest.raises(ValueError): rounding_bridge(D('1'),1,D('.05'))
