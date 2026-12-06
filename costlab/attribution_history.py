"""Offline examples: bitemporal owner snapshots and cent-conserving allocations.
Not an approval service, settlement ledger or production temporal database.
"""
from dataclasses import dataclass
from datetime import date
from fractions import Fraction


@dataclass(frozen=True)
class OwnerInterval:
    start: date
    end: date | None
    owner: str
    accepted: bool = False


@dataclass(frozen=True)
class RegistrySnapshot:
    object_id: str
    recorded_on: date
    revision: str
    intervals: tuple[OwnerInterval, ...]

    def __post_init__(self):
        if not self.object_id or not self.revision:
            raise ValueError('missing identity')
        previous = None
        for row in sorted(self.intervals, key=lambda x: x.start):
            if not row.owner or (row.end is not None and row.end <= row.start):
                raise ValueError('invalid interval')
            if previous is not None and (previous.end is None or previous.end > row.start):
                raise ValueError('overlapping intervals')
            previous = row


def resolve(snapshots, object_id, usage_day, report_day):
    """Latest complete object snapshot known by the report cutoff; never future knowledge."""
    known = {}
    for s in snapshots:
        if s.object_id != object_id or s.recorded_on > report_day:
            continue
        if s.recorded_on in known and known[s.recorded_on] != s:
            raise ValueError('ambiguous snapshot at same record date')
        known[s.recorded_on] = s
    if not known:
        return None
    chosen = known[max(known)]
    return next((r for r in chosen.intervals if r.start <= usage_day and
                 (r.end is None or usage_day < r.end)), None)


def split_cents(cents: int, weights: dict[str, int]) -> dict[str, int]:
    """Nonnegative integer cents, nonnegative integer weights; deterministic largest remainder."""
    if type(cents) is not int or cents < 0 or not weights or any(
        not k or type(v) is not int or v < 0 for k, v in weights.items()
    ) or not sum(weights.values()):
        raise ValueError('invalid pool or weights')
    exact = {k: Fraction(cents*v, sum(weights.values())) for k,v in weights.items()}
    result = {k: int(v) for k,v in exact.items()}
    order = sorted(exact, key=lambda k: (-(exact[k]-result[k]), k))
    for k in order[:cents-sum(result.values())]:
        result[k] += 1
    return result


def capacity_allocation(cents: int, capacity: int, units: dict[str, int]) -> dict[str, int]:
    """Homogeneous prepaid capacity; unused capacity stays on a distinct central line."""
    if (type(capacity) is not int or capacity <= 0 or not units or '__idle__' in units
        or any(type(v) is not int or v < 0 for v in units.values())
        or sum(units.values()) > capacity):
        raise ValueError('invalid capacity or use')
    return split_cents(cents, {**units, '__idle__': capacity-sum(units.values())})
