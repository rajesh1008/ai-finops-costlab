import pytest
from costlab.dated_pool import allocate_period


def test_dated_cache():
    assert allocate_period(300000, [(19, {'support':1}), (12, {'support':40,'knowledge':35,'query':25})]) == {'support':230323,'knowledge':40645,'query':29032}


def test_month_wide():
    assert allocate_period(300000, [(31, {'support':61,'knowledge':27,'query':12})]) == {'support':183000,'knowledge':81000,'query':36000}


def test_order_and_conservation():
    a = [(1, {'b':1,'a':1}), (2, {'c':1})]
    assert allocate_period(7,a) == allocate_period(7,a[::-1])
    assert sum(allocate_period(7,a).values()) == 7


def test_zero_pool():
    assert allocate_period(0,[(1,{'a':1})]) == {'a':0}

@pytest.mark.parametrize('c,s',[(-1,[(1,{'a':1})]),(1,[]),(1,[(0,{'a':1})]),(1,[(1,{'a':0})]),(1,[(1,{'a':-1,'b':2})]),(1,[(1,{'a':1.0})])])
def test_bad_input(c,s):
    with pytest.raises(ValueError): allocate_period(c,s)
