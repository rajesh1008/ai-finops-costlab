from fractions import Fraction as F
import pytest
from costlab.session_policy import context_cost, review_policy

@pytest.mark.parametrize('n',[0,1,2,4,8,20,50,163])
def test_partition(n):
    a=context_cost(n,613,300,80,cache=True)
    assert a['ordinary']+a['read']+a['written']==a['total_input']
    assert a['total_input']==sum(613+i*300 for i in range(n))
    assert a['read']==sum(613+i*300 for i in range(max(0,n-1)))

def test_cold_start():
    assert context_cost(1,613,300,80,cache=True)['cost']==F('0.00116625')

def test_long():
    assert context_cost(163,613,300,80,cache=True)['cost']==F('0.52787685')
    assert context_cost(163,613,300,80)['cost']==F('4.126019')

@pytest.mark.parametrize('args',[(-1,1,1,1),(1,1.5,1,1),(True,1,1,1)])
def test_invalid(args):
    with pytest.raises(ValueError): context_cost(*args)

def test_review_policy():
    a=review_policy('.01058','1.50',1,'.04')
    b=review_policy('.01472','1.50','.2','.04')
    assert a['cost']==F('1.51058')/F('.96')
    assert b['cost']==F('.31472')+F('.008')*F('1.51472')/F('.96')
    assert b['leakage']==F('.032')
    assert a['leakage']==0

def test_resample():
    b=review_policy('.01472','1.50','.2','.04',forced_recheck=False)
    assert b['cost']==F('.31472')/F('.992')
    assert b['leakage']==F('.032')/F('.992')

@pytest.mark.parametrize('q,p',[(2,0),(0,1),(-1,0),(0,-1)])
def test_bad_prob(q,p):
    with pytest.raises(ValueError): review_policy(1,1,q,p)
