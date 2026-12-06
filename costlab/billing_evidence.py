"""Ch6 offline reference: immutable observations and complete billing snapshots.
No provider authentication, rate discovery, FX conversion or settlement is implied.
"""
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from collections import defaultdict


def amount(value):
    if not isinstance(value, (str, Decimal, int)) or isinstance(value, bool):
        raise ValueError('use exact decimal input, not binary float')
    try:
        d = Decimal(value)
    except ArithmeticError as e:
        raise ValueError('invalid amount') from e
    if not d.is_finite():
        raise ValueError('nonfinite amount')
    return d


@dataclass(frozen=True)
class Observation:
    scope: tuple[str, str, str]  # provider account, credential, attempt ID
    revision: int
    recorded_at: datetime
    quantities: tuple[int | None, ...]  # exclusive input/output/read/write
    tariff_version: str

    def __post_init__(self):
        if len(self.scope) != 3 or not all(self.scope) or self.revision < 1:
            raise ValueError('invalid identity or revision')
        if self.recorded_at.utcoffset() is None or not self.tariff_version:
            raise ValueError('timestamp and tariff provenance required')
        if len(self.quantities) != 4 or any(q is not None and (type(q) is not int or q < 0) for q in self.quantities):
            raise ValueError('invalid token quantity')

    def estimate(self, rates):
        if any(q is None for q in self.quantities):
            return None
        r = tuple(amount(x) for x in rates[self.tariff_version])
        if len(r) != 4 or any(x < 0 for x in r):
            raise ValueError('invalid token rates')
        return sum((q * x for q, x in zip(self.quantities, r)), Decimal(0)) / 1_000_000


def observations_as_of(records, cutoff):
    if cutoff.utcoffset() is None:
        raise ValueError('aware cutoff required')
    seen, chosen = {}, {}
    for r in records:
        key = r.scope, r.revision
        if key in seen and seen[key] != r:
            raise ValueError('conflicting revision')
        seen[key] = r
        if r.recorded_at <= cutoff and (r.scope not in chosen or r.revision > chosen[r.scope].revision):
            chosen[r.scope] = r
    return chosen


@dataclass(frozen=True)
class Snapshot:
    partition: tuple[str, str, str, str]  # issuer, billing account, billing period, export feed
    revision: int
    complete: bool  # upstream manifest verified by caller, not inferred here
    rows: tuple[tuple[str, str, str, str], ...]  # row ID, invoice ID, currency, exact amount


def select_snapshots(snapshots):
    seen, latest = {}, {}
    for s in snapshots:
        if len(s.partition) != 4 or not all(s.partition) or s.revision < 1:
            raise ValueError('invalid partition')
        key = s.partition, s.revision
        if key in seen and seen[key] != s:
            raise ValueError('conflicting snapshot')
        seen[key] = s
        if s.partition not in latest or s.revision > latest[s.partition].revision:
            latest[s.partition] = s
    if any(not s.complete for s in latest.values()):
        raise ValueError('latest snapshot incomplete: do not publish')
    return latest


def reconcile_native(snapshots, invoices, tolerance='0.01'):
    """Compare native-currency totals per issuer/account/period/invoice/currency.
    A missing invoice or export never passes, even when its counterpart sums to zero.
    Feeds must be disjoint; overlapping row IDs are rejected in the invoice scope.
    """
    totals = defaultdict(Decimal)
    seen = set()
    tol = amount(tolerance)
    if tol < 0:
        raise ValueError('negative tolerance')
    for s in select_snapshots(snapshots).values():
        for row_id, invoice_id, currency, raw in s.rows:
            if not row_id or not invoice_id or not currency:
                raise ValueError('missing row/invoice/currency identity')
            key = (*s.partition[:3], invoice_id, currency)
            ident = key, row_id
            if ident in seen:
                raise ValueError('overlapping billing row')
            seen.add(ident)
            totals[key] += amount(raw)
    result = {}
    for k in sorted(set(totals) | set(invoices)):
        a = totals.get(k)
        b = amount(invoices[k]) if k in invoices else None
        delta = a - b if a is not None and b is not None else None
        result[k] = (a, b, delta, delta is not None and abs(delta) <= tol)
    return result
