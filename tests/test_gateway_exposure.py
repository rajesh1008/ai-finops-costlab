from decimal import Decimal as D
import pytest
from costlab.gateway_exposure import *


def test_outage():
    assert outage_exposure(20_000_000,'.001','.009') == D('180')


def test_bound():
    assert conditional_exposure_bound(6,500,'.08',120,20) == D('269.60')


def test_zero_bound():
    assert conditional_exposure_bound(0,500,'.08',0) == 0


def test_cancel():
    assert cancellation_saving(30000,'.02','.03','.4') == D('540')
    assert cancellation_saving(30000,'.02','.03','.7') == D('270')


def test_prefix():
    assert prefix_cost(2000,1,'.075','.006') == D('12.069')
    assert prefix_cost(2000,101,'.075','.006') == D('18.969')
    assert prefix_cost(2000,2000,'.075','.006') == D('150')

@pytest.mark.parametrize('args', [(-1,1,'.08',0),(True,1,'.08',0),(1,1,'NaN',0),(1,1,'.08',-1),(1,1,'.08',0,-1)])
def test_invalid_bound(args):
    with pytest.raises(ValueError): conditional_exposure_bound(*args)

@pytest.mark.parametrize('f', ['1.1','-.1','Infinity'])
def test_invalid_fraction(f):
    with pytest.raises(ValueError): outage_exposure(10,f,1)
    with pytest.raises(ValueError): cancellation_saving(10,1,1,f)


def test_invalid_write_count():
    with pytest.raises(ValueError): prefix_cost(1,2,1,0)
