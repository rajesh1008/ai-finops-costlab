from decimal import Decimal as D
import pytest
from costlab.scoped_runs import Run, Attempt, Totals, summarize
S=('tenant','product','session'); T=('other','product','session')

def a(r='root', i='a', cost=D('.1'), retry=False, scope=S):
    return Attempt(scope,r,i,cost,retry)

def test_nested_retry_and_unknown():
    runs=[Run(S,'root'),Run(S,'child','root')]
    x=a(); y=a('child','b',D('.2'),True); z=a('child','c',None)
    roll,s=summarize(runs,[x,y,z,y]); assert s[S]==Totals(D('.3'),1,3,D('.2')); assert roll[S,'child']==Totals(D('.2'),1,2,D('.2'))

def test_scoped_identity():
    _,s=summarize([Run(S,'root'),Run(T,'root')],[a(),a(scope=T)]); assert s[S].known==s[T].known==D('.1')

def test_multiple_roots_and_empty_root():
    _,s=summarize([Run(S,'root'),Run(S,'empty'),Run(S,'other')],[a(),a('other','b')]); assert s[S].known==D('.2')

def test_orphan():
    with pytest.raises(ValueError,match='undeclared parent'): summarize([Run(S,'child','root')],[])

def test_conflicting_parent():
    with pytest.raises(ValueError,match='conflicting run'): summarize([Run(S,'root'),Run(S,'root','other')],[])

def test_cycle():
    with pytest.raises(ValueError,match='cycle'): summarize([Run(S,'a','b'),Run(S,'b','a')],[])

def test_self_cycle():
    with pytest.raises(ValueError,match='cycle'): summarize([Run(S,'a','a')],[])

def test_conflicting_attempt():
    with pytest.raises(ValueError,match='conflicting attempt'): summarize([Run(S,'root')],[a(),a(cost=None)])

def test_missing_run():
    with pytest.raises(ValueError,match='undeclared run'): summarize([], [a()])

@pytest.mark.parametrize('cost',[D('-1'),D('NaN'),D('Infinity'),1.0])
def test_invalid_cost(cost):
    with pytest.raises(ValueError,match='invalid cost'): summarize([Run(S,'root')],[a(cost=cost)])

def test_zero_not_unknown():
    _,s=summarize([Run(S,'root')],[a(cost=D(0))]); assert s[S]==Totals(D(0),0,1,D(0))

def test_deep_graph():
    runs=[Run(S,str(i),str(i-1) if i else None) for i in range(1500)]
    _,s=summarize(runs,[a('1499')]); assert s[S].known==D('.1')

def test_cross_scope_parent():
    with pytest.raises(ValueError,match='undeclared parent'): summarize([Run(S,'root'),Run(T,'child','root')],[])

def test_blank_scope():
    with pytest.raises(ValueError,match='invalid scope'): summarize([Run(('','p','s'),'root')],[])
