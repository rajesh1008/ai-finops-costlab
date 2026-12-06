from decimal import Decimal as D
import pytest
from costlab.workflow_decisions import CapScenario, wake_comparison


def cap(**kw):
    p = dict(baseline_cost=D('125'), baseline_successes=D('8700.8'), affected_cost=D('44.4'),
             affected_successes=D('105.6'), affected_count=320, prefix_cost=D('.035'))
    p.update(kw)
    return CapScenario(**p).evaluate()


def test_cap12():
    a = cap()
    assert a['cost'] == D('91.8') and a['successes'] == D('8595.2')
    assert a['net_value_change'] == D('-72.4')


def test_cap20():
    a = cap(affected_cost=30, affected_successes=7.2, affected_count=80, prefix_cost='.06')
    assert a['cost'] == D('99.8') and a['successes'] == D('8693.6')
    assert a['net_value_change'] == D('18')


def test_recovery():
    a = cap(recovery_fraction='.5', recovery_cost_per_affected='.02')
    assert a['cost'] == D('98.2') and a['lost_successes'] == D('52.8')
    assert a['net_value_change'] == D('-26')


def test_zero_success_is_undefined():
    assert cap(baseline_successes=105.6)['cost_per_success'] is None


@pytest.mark.parametrize('kw', [{'recovery_fraction':1.1}, {'affected_cost':126}, {'affected_count':-1},
                                {'affected_successes':321}, {'prefix_cost':'NaN'}, {'value_per_success':-1}])
def test_invalid_cap(kw):
    with pytest.raises(ValueError):
        cap(**kw)


def test_wake_base():
    a = wake_comparison(288,3,0,'.0125','.0045','.0001')
    assert a['polling'] == D('3.6') and a['event_driven'] == D('.0135')
    assert a['status_then_event'] == D('.0423')


def test_wake_stress():
    a = wake_comparison(288,3,3,'.0125','.0045','.0001','.1')
    assert a['event_attempts'] == 6 and a['event_driven'] == D('.127')
    assert a['max_event_overhead_for_parity'] == D('3.573')


def test_wake_overhead_can_reverse_choice():
    assert wake_comparison(288,3,0,'.0125','.0045','.0001',4)['event_saving'] < 0


@pytest.mark.parametrize('counts', [(-1,3,0),(288,3,-1),(288,3,0.5)])
def test_bad_counts(counts):
    with pytest.raises(ValueError):
        wake_comparison(*counts,'.0125','.0045','.0001')
