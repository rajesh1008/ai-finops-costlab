import pytest
from costlab.outcome_audit import Stratum, stratified_rate, wilson, adjusted_rate, credit_amount


def test_wilson_known():
    assert wilson(164,200) == pytest.approx((.760883,.867057), abs=.00001)

@pytest.mark.parametrize('k,n', [(0,1),(1,1),(0,200),(200,200)])
def test_wilson_boundary(k,n):
    lo,hi=wilson(k,n)
    assert 0 <= lo < hi <= 1
    assert lo <= k/n <= hi

@pytest.mark.parametrize('k,n', [(-1,3),(4,3),(0,0),(1.0,2),(True,3)])
def test_invalid_counts(k,n):
    with pytest.raises(ValueError): wilson(k,n)


def test_two_strata():
    p,se=stratified_rate([Stratum(4000,200,164),Stratum(6000,100,5)])
    assert p == pytest.approx(.358)
    assert se > 0
    assert p != pytest.approx(169/300)


def test_census():
    assert stratified_rate([Stratum(1,1,1),Stratum(2,2,0)]) == pytest.approx((1/3,0))

@pytest.mark.parametrize('s', [[],[Stratum(2,1,0)],[Stratum(2,3,0)],[Stratum(5,0,0)]])
def test_bad_design(s):
    with pytest.raises(ValueError): stratified_rate(s)


def test_calibration():
    assert adjusted_rate(.689,.95,.92) == pytest.approx(.7)
    assert adjusted_rate(.7,1,1) == pytest.approx(.7)

@pytest.mark.parametrize('q,se,sp',[(.8,.5,.5),(.8,.4,.4),(.99,.8,.9),(-.1,.95,.92),(.6,float('nan'),.9)])
def test_bad_calibration(q,se,sp):
    with pytest.raises(ValueError): adjusted_rate(q,se,sp)


def test_credit():
    assert credit_amount(6000,.99,.07) == pytest.approx(415.8)
    assert credit_amount(6000,.99,.07,.03) == pytest.approx(237.6)
    assert credit_amount(6000,.99,.02,.03) == 0
