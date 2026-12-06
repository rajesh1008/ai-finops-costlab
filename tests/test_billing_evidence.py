from datetime import datetime, timezone, timedelta
from decimal import Decimal
from dataclasses import replace
import pytest
from costlab.billing_evidence import *

T = datetime(2026, 10, 1, tzinfo=timezone.utc)
O = Observation(('acct','cred','attempt'),1,T,(1000,100,0,0),'v1')
R = {'v1': ('1','5','.1','1.25'), 'v2': ('2','5','.1','1.25')}
P = ('issuer','account','October','feed')
S = Snapshot(P,1,True,(('r1','i1','USD','100'),('r2','i2','USD','200')))
K = (*P[:3],'i1','USD')
K2 = (*P[:3],'i2','USD')


def test_price_and_unknown():
    assert O.estimate(R) == Decimal('.0015')
    assert replace(O, quantities=(1000,None,0,0)).estimate(R) is None
    assert replace(O, quantities=(0,0,0,0)).estimate(R) == 0


def test_as_of_and_repricing():
    new = replace(O,revision=2,recorded_at=T+timedelta(days=1),tariff_version='v2')
    assert observations_as_of([new,O,O],T)[O.scope].estimate(R) == Decimal('.0015')
    assert observations_as_of([O,new],new.recorded_at)[O.scope].estimate(R) == Decimal('.0025')


def test_conflicting_revision():
    with pytest.raises(ValueError): observations_as_of([O,replace(O,quantities=(1,2,3,4))],T)


@pytest.mark.parametrize('q', [(-1,0,0,0),(True,0,0,0),(1.2,0,0,0),(1,2,3)])
def test_invalid_tokens(q):
    with pytest.raises(ValueError): replace(O, quantities=q)


@pytest.mark.parametrize('v', [float('nan'),1.1,'NaN','Infinity',True])
def test_invalid_money(v):
    with pytest.raises(ValueError): amount(v)


def test_offset_errors_do_not_cancel():
    r = reconcile_native([S],{K:'110',K2:'190'})
    assert sum(x[2] for x in r.values()) == 0
    assert [x[2] for x in r.values()] == [Decimal(-10),Decimal(10)]
    assert not any(x[3] for x in r.values())


def test_latest_per_account_and_replay():
    other = replace(S,partition=('issuer','other','October','feed'))
    new = replace(S,revision=2,rows=(('r1','i1','USD','110'),('r2','i2','USD','190')))
    assert select_snapshots([new,S,other,new]) == {P:new,other.partition:other}
    assert all(x[3] for x in reconcile_native([S,new,new],{K:'110',K2:'190'}).values())


def test_incomplete_and_conflicting():
    with pytest.raises(ValueError): select_snapshots([S,replace(S,revision=2,complete=False)])
    with pytest.raises(ValueError): select_snapshots([S,replace(S,rows=())])


def test_missing_zero_is_not_matched():
    z = replace(S,rows=(('r1','i1','USD','0'),))
    assert not reconcile_native([z],{})[K][3]
    assert not reconcile_native([],{K:'0'})[K][3]
    assert reconcile_native([z],{K:'0'})[K][3]


def test_native_currencies_separate_and_overlap():
    cad = replace(S,rows=(('r3','i1','CAD','139'),))
    assert not reconcile_native([cad],{K:'100'})[K][3]
    with pytest.raises(ValueError): reconcile_native([S,replace(S,partition=(*P[:3],'other-feed'))],{})
