from decimal import Decimal as D
import pytest
from costlab.cohort_ledger import Verdict, as_of


def view(rows=(), ids=('a', 'b'), cost=D('100'), cutoff=10):
    return as_of(ids, rows, cutoff=cutoff, total_cost=cost)


def test_pending_bounds():
    v = view([Verdict('a', 7, 1, 'verified')])
    assert (v.verified, v.failed, v.unknown, v.lower_cost, v.upper_cost) == (1, 0, 1, D('50'), D('100'))


def test_late_revision_and_asof():
    rows = [Verdict('a', 7, 1, 'verified'), Verdict('a', 11, 2, 'failed')]
    assert view(rows).verified == 1
    assert view(rows, cutoff=11).failed == 1


def test_retries_idempotent():
    r = Verdict('a', 7, 1, 'verified')
    assert view([r, r]) == view([r])


def test_revision_not_delivery_order():
    a, b = Verdict('a', 9, 1, 'verified'), Verdict('a', 8, 2, 'failed')
    assert view([a, b]) == view([b, a])
    assert view([a, b]).failed == 1


def test_conflict_rejected():
    with pytest.raises(ValueError):
        view([Verdict('a', 7, 1, 'verified'), Verdict('a', 7, 1, 'failed')])


def test_other_definition_excluded():
    assert view([Verdict('a', 7, 1, 'verified', 'v2')]).unknown == 2


def test_all_failed_undefined():
    v = view([Verdict(i, 7, 1, 'failed') for i in ('a', 'b')])
    assert v.lower_cost is None and v.upper_cost is None


def test_no_verified_upper_unbounded():
    v = view()
    assert v.lower_cost == D('50') and v.upper_cost is None


@pytest.mark.parametrize('ids', [(), ('a','a'), ('',), (1,)])
def test_invalid_cohort(ids):
    with pytest.raises(ValueError): view(ids=ids)


@pytest.mark.parametrize('cost', [D('-1'), D('NaN'), D('Infinity'), 100])
def test_invalid_cost(cost):
    with pytest.raises(ValueError): view(cost=cost)


@pytest.mark.parametrize('v', [Verdict('c', 7, 1, 'verified'), Verdict('a', 7, 0, 'verified'), Verdict('a', 7, 1, 'yes'), Verdict('a', -1, 1, 'verified')])
def test_invalid_verdict(v):
    with pytest.raises(ValueError): view([v])


def test_explicit_unknown_revision():
    v = view([Verdict('a', 7, 1, 'verified'), Verdict('a', 8, 2, 'unknown')])
    assert v.unknown == 2 and v.verified == 0
