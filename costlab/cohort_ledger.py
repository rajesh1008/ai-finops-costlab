"""Small deterministic as-of outcome-ledger model (not a production event store).

A fixed eligible cohort and a fixed definition version; positive and negative
adjudications may be revised by later recorded evidence. Costs are stipulated
as complete and fixed, not inferred from outcome events.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable


@dataclass(frozen=True)
class Verdict:
    task: str
    recorded_day: int
    revision: int
    status: str
    definition: str = 'v1'


@dataclass(frozen=True)
class CohortView:
    eligible: int
    verified: int
    failed: int
    unknown: int
    lower_cost: Decimal | None
    upper_cost: Decimal | None


def as_of(cohort: Iterable[str], verdicts: Iterable[Verdict], *,
          cutoff: int, total_cost: Decimal, definition: str = 'v1') -> CohortView:
    """Bounds conditional on a fixed cost and current known verdicts.

    Missing or explicitly unresolved verdicts remain unknown. Identical retries
    are idempotent; conflicting revision IDs fail. Revision order, not arrival
    order, determines the current verdict among records known at the cutoff.
    A new contract definition is a distinct view, never a silent revision.
    None denotes an undefined/unbounded endpoint when its denominator is zero.
    """
    ids = list(cohort)
    if not ids or any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('nonempty unique eligible task IDs required')
    if type(cutoff) is not int or cutoff < 0 or not definition:
        raise ValueError('valid cutoff and definition required')
    if not isinstance(total_cost, Decimal) or not total_cost.is_finite() or total_cost < 0:
        raise ValueError('finite nonnegative Decimal cost required')
    allowed = set(ids)
    seen, latest = {}, {}
    for v in verdicts:
        if v.definition != definition:
            continue
        if type(v.recorded_day) is not int or v.recorded_day < 0:
            raise ValueError('invalid recorded day')
        if v.recorded_day > cutoff:
            continue
        if v.task not in allowed or type(v.revision) is not int or v.revision < 1 or v.status not in ('verified', 'failed', 'unknown'):
            raise ValueError('invalid adjudication')
        key = (v.task, v.revision)
        if key in seen and seen[key] != v:
            raise ValueError('conflicting revision')
        seen[key] = v
        if v.task not in latest or latest[v.task].revision < v.revision:
            latest[v.task] = v
    yes = sum(v.status == 'verified' for v in latest.values())
    no = sum(v.status == 'failed' for v in latest.values())
    unknown = len(ids) - yes - no
    return CohortView(len(ids), yes, no, unknown,
                      total_cost / (yes + unknown) if yes + unknown else None,
                      total_cost / yes if yes else None)
