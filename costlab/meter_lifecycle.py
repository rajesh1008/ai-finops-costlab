"""Offline reference reducer for attempt snapshots; not a durable transport.

Costs are cumulative per physical attempt, never per transport event or logical
request. Missing usage remains unknown. Inputs are already authenticated and
normalised; revisions are producer-issued, not client-supplied.
"""
from dataclasses import dataclass
from decimal import Decimal
from collections.abc import Iterable


@dataclass(frozen=True)
class Snapshot:
    source: str
    event_id: str
    attempt_id: str
    logical_id: str
    revision: int
    status: str
    cost: Decimal | None
    basis: str
    retry_of: str | None = None

    def __post_init__(self):
        if not all(isinstance(v, str) and v.strip() for v in
                   (self.source, self.event_id, self.attempt_id, self.logical_id)):
            raise ValueError('nonempty producer, event, attempt and logical IDs required')
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError('nonnegative integer revision required')
        if self.status not in {'open', 'ok', 'client_abort', 'timeout', 'vendor_error', 'rejected'}:
            raise ValueError('unknown status')
        if self.basis not in {'unknown', 'estimate', 'provider_usage', 'not_dispatched'}:
            raise ValueError('unknown cost basis')
        if self.cost is not None and (not isinstance(self.cost, Decimal) or
                                      not self.cost.is_finite() or self.cost < 0):
            raise ValueError('cost must be nonnegative finite Decimal or None')
        if (self.cost is None) != (self.basis == 'unknown'):
            raise ValueError('unknown cost and basis must agree')
        if self.basis == 'not_dispatched' and (self.cost != 0 or self.status != 'rejected'):
            raise ValueError('not dispatched requires rejected status and zero upstream cost')
        if self.retry_of is not None and (not isinstance(self.retry_of, str) or
                                         not self.retry_of.strip() or self.retry_of == self.attempt_id):
            raise ValueError('invalid retry parent')

    def payload(self):
        return (self.logical_id, self.status, self.cost, self.basis, self.retry_of)


@dataclass(frozen=True)
class MeterView:
    attempts: tuple[Snapshot, ...]
    duplicate_deliveries: int
    missing_attempt_ids: tuple[str, ...]
    unexpected_attempt_ids: tuple[str, ...]
    unknown_cost_ids: tuple[str, ...]
    known_cost: Decimal
    provisional_cost: Decimal


def reduce_snapshots(events: Iterable[Snapshot], *, expected_attempt_ids: Iterable[str]) -> MeterView:
    """Replay order-independent snapshots against an independent, aligned manifest.

    The manifest must contain globally unique physical attempt IDs from the same
    admitted-attempt scope, including policy rejects if present in events.
    It is not inferred from the meter. A missing row is not a zero-cost row.
    """
    seen = {}
    revisions = {}
    identities = {}
    latest = {}
    duplicates = 0
    for e in events:
        event_key = (e.source, e.event_id)
        if event_key in seen:
            if seen[event_key] != e:
                raise ValueError('conflicting event identity; quarantine batch')
            duplicates += 1
            continue
        seen[event_key] = e
        identity = (e.logical_id, e.retry_of)
        if identities.setdefault(e.attempt_id, identity) != identity:
            raise ValueError('attempt identity changed')
        revision_key = (e.attempt_id, e.revision)
        if revisions.setdefault(revision_key, e.payload()) != e.payload():
            raise ValueError('conflicting attempt revision; quarantine batch')
        if e.attempt_id not in latest or (e.revision, e.source, e.event_id) > (latest[e.attempt_id].revision, latest[e.attempt_id].source, latest[e.attempt_id].event_id):
            latest[e.attempt_id] = e
    # Follow known retry chains; absent parents remain gaps, not fabricated events.
    for attempt, e in latest.items():
        visited = {attempt}
        parent = e.retry_of
        while parent in latest:
            if parent in visited or latest[parent].logical_id != e.logical_id:
                raise ValueError('cyclic or cross-request retry chain')
            visited.add(parent)
            parent = latest[parent].retry_of
    expected = set(expected_attempt_ids)
    rows = tuple(latest[k] for k in sorted(latest))
    known = sum((e.cost for e in rows if e.cost is not None), Decimal(0))
    provisional = sum((e.cost for e in rows if e.basis == 'estimate'), Decimal(0))
    return MeterView(rows, duplicates, tuple(sorted(expected - latest.keys())),
                     tuple(sorted(latest.keys() - expected)),
                     tuple(e.attempt_id for e in rows if e.cost is None), known, provisional)
