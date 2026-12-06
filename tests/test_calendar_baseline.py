from decimal import Decimal
import pytest
from costlab.calendar_baseline import project
D={'weekday':22,'weekend':8}
O={'weekday':[6800]}
def test_weighted(): assert project(D,{**O,'weekend':[2100]}) == 166400
@pytest.mark.parametrize('rate,expected',[(1500,161600),(3000,173600)])
def test_scenario(rate,expected): assert project(D,O,{'weekend':rate}) == expected
def test_missing():
    with pytest.raises(ValueError): project(D,O)
def test_overlap():
    with pytest.raises(ValueError): project(D,{**O,'weekend':[2100]},{'weekend':1500})
@pytest.mark.parametrize('value',[-1,'NaN','Infinity'])
def test_invalid(value):
    with pytest.raises(ValueError): project(D,O,{'weekend':value})
def test_fractional_days():
    with pytest.raises(ValueError): project({'weekday':22.5},O)
def test_decimal(): assert project({'x':3},{'x':['0.1','0.2']}) == Decimal('0.45')
