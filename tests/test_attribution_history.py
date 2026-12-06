from datetime import date
import pytest
from costlab.attribution_history import *
d=date.fromisoformat

def snap(day, start, end, owner, accepted=False):
    return RegistrySnapshot('p',d(day),day,(OwnerInterval(d(start),d(end) if end else None,owner,accepted),))

def test_bitemporal():
    a=snap('2026-10-01','2026-10-01',None,'A',True)
    b=snap('2026-11-05','2026-10-01',None,'B')
    assert resolve([b,a],'p',d('2026-10-12'),d('2026-10-31')).owner=='A'
    assert resolve([a,b],'p',d('2026-10-12'),d('2026-11-05')).accepted is False

def test_exclusive_end_and_gap():
    a=snap('2026-10-01','2026-10-01','2026-10-16','A')
    assert resolve([a],'p',d('2026-10-16'),d('2026-10-31')) is None

def test_future_snapshot():
    assert resolve([snap('2026-11-05','2026-10-01',None,'A')],'p',d('2026-10-12'),d('2026-10-31')) is None

def test_idempotent_and_conflicting():
    a=snap('2026-10-01','2026-10-01',None,'A')
    assert resolve([a,a],'p',d('2026-10-12'),d('2026-10-31')).owner=='A'
    with pytest.raises(ValueError): resolve([a,snap('2026-10-01','2026-10-01',None,'B')],'p',d('2026-10-12'),d('2026-10-31'))

def test_overlap():
    with pytest.raises(ValueError): RegistrySnapshot('p',d('2026-10-01'),'1',(OwnerInterval(d('2026-10-01'),None,'A'),OwnerInterval(d('2026-10-16'),None,'B')))

def test_invalid_interval():
    with pytest.raises(ValueError): snap('2026-10-01','2026-10-16','2026-10-16','A')

def test_rounding():
    assert split_cents(100,{'c':1,'b':1,'a':1})=={'a':34,'b':33,'c':33}

def test_hybrid():
    a=split_cents(600000,{'search':14,'support':30,'sales':6}); b=split_cents(1200000,{'search':62,'support':23,'sales':5})
    assert sum(a.values())+sum(b.values())==1800000

def test_idle():
    assert capacity_allocation(600000,100,{'A':35,'B':25,'C':10})=={'A':210000,'B':150000,'C':60000,'__idle__':180000}

def test_all_idle():
    assert capacity_allocation(100,100,{'A':0})=={'A':0,'__idle__':100}

@pytest.mark.parametrize('amount,weights',[(-1,{'a':1}),(1,{'a':0}),(1,{'a':-1}),(1,{'a':True}),(1,{})])
def test_bad_weights(amount,weights):
    with pytest.raises(ValueError): split_cents(amount,weights)

@pytest.mark.parametrize('capacity,units',[(0,{'A':1}),(1,{'A':2}),(1,{'__idle__':0}),(1,{'A':-1})])
def test_bad_capacity(capacity,units):
    with pytest.raises(ValueError): capacity_allocation(1,capacity,units)
