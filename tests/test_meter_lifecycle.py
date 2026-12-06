from dataclasses import replace
from decimal import Decimal as D
import pytest
from costlab.meter_lifecycle import reduce_snapshots
from scripts.ch04_meter_lifecycle import fixture, run


def test_example():
    r = run()
    assert r['initial']['known_cost'] == '0.28'
    assert r['late_usage']['known_cost'] == '0.32'
    assert r['initial']['provisional_cost'] == '0.08'
    assert r['late_usage']['provisional_cost'] == '0'


def test_order_independent():
    rows, final, ids = fixture()
    a = reduce_snapshots([*rows, final], expected_attempt_ids=ids)
    b = reduce_snapshots([final, *reversed(rows)], expected_attempt_ids=ids)
    assert a == b
    assert a.duplicate_deliveries == 1
    assert a.missing_attempt_ids == ('a5',)
    assert a.unknown_cost_ids == ('a3',)
    assert len(a.attempts) == 4


def test_same_event_conflict():
    rows, _, ids = fixture()
    with pytest.raises(ValueError, match='conflicting event'):
        reduce_snapshots([*rows, replace(rows[1], cost=D('0.09'))], expected_attempt_ids=ids)


def test_same_revision_conflict():
    rows, _, ids = fixture()
    with pytest.raises(ValueError, match='conflicting attempt revision'):
        reduce_snapshots([*rows, replace(rows[1], event_id='new', cost=D('0.09'))], expected_attempt_ids=ids)


def test_equivalent_revision_not_double_counted():
    rows, _, ids = fixture()
    v = reduce_snapshots([*rows, replace(rows[1], event_id='new')], expected_attempt_ids=ids)
    assert v.known_cost == D('.28')


def test_event_namespace():
    rows, _, ids = fixture()
    v = reduce_snapshots([*rows, replace(rows[1], source='other')], expected_attempt_ids=ids)
    assert v.known_cost == D('.28')


def test_unexpected_id():
    rows, _, _ = fixture()
    assert reduce_snapshots(rows, expected_attempt_ids=['a1']).unexpected_attempt_ids == ('a2','a3','a4')


@pytest.mark.parametrize('value', [D('NaN'), D('Infinity'), D('-1'), 0.1])
def test_invalid_cost(value):
    rows, _, _ = fixture()
    with pytest.raises(ValueError):
        replace(rows[1], cost=value)


def test_unknown_is_not_zero():
    rows, _, _ = fixture()
    with pytest.raises(ValueError):
        replace(rows[0], cost=D(0))


def test_reject_not_dispatched():
    rows, _, _ = fixture()
    with pytest.raises(ValueError):
        replace(rows[4], cost=D('.01'))


def test_cross_request_retry():
    rows, _, ids = fixture()
    with pytest.raises(ValueError, match='cross-request'):
        reduce_snapshots([rows[0], replace(rows[2], logical_id='other')], expected_attempt_ids=ids)


def test_retry_cycle():
    rows, _, ids = fixture()
    with pytest.raises(ValueError, match='cyclic'):
        reduce_snapshots([replace(rows[0], retry_of='a2'), rows[2]], expected_attempt_ids=ids)


def test_attempt_identity_change():
    rows, _, ids = fixture()
    with pytest.raises(ValueError, match='identity changed'):
        reduce_snapshots([rows[0], replace(rows[1], logical_id='other')], expected_attempt_ids=ids)


def test_nonzero_meter_with_zero_invoice_fails():
    from costlab.reconcile import reconcile
    [(v, ok)] = reconcile({'a': 20.0}, {'a': 0.0})
    assert not ok
    assert v.gap_usd == -20


def test_zero_both_matches():
    from costlab.reconcile import reconcile
    [(v, ok)] = reconcile({'a': 0.0}, {'a': 0.0})
    assert ok and v.gap_usd == 0
