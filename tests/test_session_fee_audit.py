from decimal import Decimal as D
import pytest
from costlab.session_fee_audit import Interval, running_ms, hosted_estimate

BASE = dict(uncached=10_000, cached=40_000, output=15_000,
            runtime_ms=3_600_000, billable_searches=0)


def test_public_uncached():
    assert hosted_estimate(**(BASE | dict(uncached=50_000, cached=0))).total == D('.58')


def test_public_cached():
    assert hosted_estimate(**BASE).total == D('.428')


def test_token_only_multiplier():
    result = hosted_estimate(**(BASE | dict(billable_searches=3, token_multiplier=D('1.1'))))
    assert (result.tokens, result.runtime, result.search, result.total) == (D('.3828'), D('.08'), D('.03'), D('.4928'))


def test_status_timeline():
    assert running_ms([Interval(2, 4, 'running'), Interval(0, 2, 'idle'),
                       Interval(4, 5, 'rescheduling')], start_ms=0, end_ms=5) == 2


@pytest.mark.parametrize('timeline', [[], [Interval(0, 2, 'running')],
    [Interval(0, 3, 'running'), Interval(2, 5, 'idle')],
    [Interval(0, 2, 'running'), Interval(3, 5, 'idle')],
    [Interval(0, 5, 'unknown')], [Interval(0, 6, 'running')],
    [Interval(0, 0, 'idle'), Interval(0, 5, 'running')]])
def test_reject_incomplete_timeline(timeline):
    with pytest.raises(ValueError):
        running_ms(timeline, start_ms=0, end_ms=5)


@pytest.mark.parametrize('bad', [dict(cached=-1), dict(runtime_ms=True), dict(billable_searches=None),
    dict(search_rate=D('NaN')), dict(token_multiplier=D(0)), dict(input_rate=4.0)])
def test_reject_invalid_usage(bad):
    with pytest.raises(ValueError):
        hosted_estimate(**(BASE | bad))
