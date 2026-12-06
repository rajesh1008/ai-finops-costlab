from datetime import datetime, timezone
from decimal import Decimal
import pytest
from costlab.period_evidence import ChargeRevision, period_as_of, fx_bridge, stop_evidence

def t(month, day):
    return datetime(2026, month, day, tzinfo=timezone.utc)

def row(key, revision, recorded, value, event=None, currency='USD'):
    return ChargeRevision(('source',key), revision,event or t(10,30),recorded,currency,value)

def report(rows, cutoff):
    return period_as_of(rows,t(10,1),t(11,1),cutoff,'USD')

def test_close_and_credit():
    rows=[row('a',1,t(11,1),'100'),row('b',1,t(11,4),'20'),row('a',2,t(11,6),'90')]
    assert [report(rows,t(11,d))['known_subtotal'] for d in (3,4,6)] == [100,120,110]
    assert not report(rows,t(11,6))['completeness_proven']

def test_replay_and_unknown():
    a=row('a',1,t(11,1),'0'); b=row('b',1,t(11,1),None)
    assert report([a,a,b],t(11,3)) == {'known_subtotal':Decimal(0),'observed_rows':2,'unknown_rows':1,'completeness_proven':False}

def test_conflict():
    with pytest.raises(ValueError): report([row('a',1,t(11,1),'10'),row('a',1,t(11,1),'11')],t(11,3))

def test_move_period():
    a=row('a',1,t(11,1),'100'); b=row('a',2,t(11,6),'100',t(11,2))
    assert report([a,b],t(11,3))['known_subtotal']==100
    assert report([a,b],t(11,6))['observed_rows']==0

def test_separate_currency():
    assert report([row('a',1,t(11,1),'100',currency='EUR')],t(11,3))['observed_rows']==0

def test_signed_credit():
    assert report([row('a',1,t(11,1),'-2.35')],t(11,3))['known_subtotal']==Decimal('-2.35')

def test_fx_bridge():
    r=fx_bridge('200000','203000','.92','.89')
    assert r=={'native_gap':Decimal(3000),'common_rate_gap':Decimal(2760),'fx_component':Decimal(-6090),'mixed_rate_gap':Decimal(-3330)}
    assert r['common_rate_gap']+r['fx_component']==r['mixed_rate_gap']

@pytest.mark.parametrize('rate',['0','-1','NaN'])
def test_bad_rate(rate):
    with pytest.raises(ValueError): fx_bridge('100','105',rate,'.89')

def test_stop_unknown_bounds():
    r=stop_evidence([{'stop':'max_tokens','out':100},{'stop':'end_turn','out':50},{'stop':None,'out':50}])
    assert r['call_bounds']==(1/3,2/3) and r['token_bounds']==(.5,.75)

def test_missing_tokens_no_share():
    assert stop_evidence([{'stop':'max_tokens','out':100},{'stop':None,'out':None}])['token_bounds'] is None

def test_zero_and_empty():
    assert stop_evidence([])['call_bounds'] is None
    assert stop_evidence([{'stop':'end_turn','out':0}])['token_bounds'] is None

def test_invalid_count():
    with pytest.raises(ValueError): stop_evidence([{'stop':'end_turn','out':-1}])
