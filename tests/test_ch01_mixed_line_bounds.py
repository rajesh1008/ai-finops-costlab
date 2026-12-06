from decimal import Decimal as D
import pytest
from costlab.mixed_line_bounds import mixed_line_bounds

BASE = dict(total=D('180000'), known_input=D('33600'), known_output=D('30750'), mixed=D('43400'))


def run(**kwargs):
    return mixed_line_bounds(**(BASE | kwargs))


def test_unconditional_accounting_bounds():
    b = run()
    assert b.output_low == D(30750)/D(180000)
    assert b.output_high == D(74150)/D(180000)
    assert b.input_low == D(33600)/D(180000)
    assert b.input_high == D(77000)/D(180000)
    assert b.output_decision == 'unresolved'

@pytest.mark.parametrize('lo,hi,decision', [('.20','.60','unresolved'),('.20','.45','not_above'),('.55','.60','above')])
def test_screening(lo,hi,decision):
    b = run(low=D(lo),high=D(hi))
    assert b.output_decision == decision
    assert b.mixed_share_threshold == D(23250)/D(43400)
    for out, inp in [(b.output_low,b.input_high),(b.output_high,b.input_low)]:
        assert abs(out+inp-D(107750)/D(180000)) < D('1e-26')


def test_equal_threshold_not_above():
    b = mixed_line_bounds(total=D(100),known_input=D(10),known_output=D(20),mixed=D(20),low=D('.5'),high=D('.5'))
    assert b.output_decision == 'not_above'


def test_no_mixed_amount():
    b = run(mixed=D(0))
    assert b.mixed_share_threshold is None and b.output_low == b.output_high
    assert b.output_decision == 'not_above'

@pytest.mark.parametrize('kwargs', [dict(total=D(0)),dict(mixed=D(-1)),dict(low=D('.8'),high=D('.2')),dict(high=D('1.1')),dict(known_input=D('180000')),dict(known_output=D('NaN')),dict(threshold=D('-.01'))])
def test_reject_invalid_or_signed_costs(kwargs):
    with pytest.raises(ValueError): run(**kwargs)
