"""Offline close evidence: reporting snapshots and exact-decimal FX bridges.
Inputs are assumed authenticated. No GL posting or completeness proof.
"""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from .billing_evidence import amount


def aware(t):
    if not isinstance(t, datetime) or t.utcoffset() is None:
        raise ValueError('aware timestamp required')


@dataclass(frozen=True)
class ChargeRevision:
    scope: tuple[str, str]  # source partition, stable charge identity
    revision: int
    event_time: datetime
    recorded_at: datetime
    currency: str
    value: str | None  # full replacement amount; not an incremental adjustment

    def __post_init__(self):
        aware(self.event_time)
        aware(self.recorded_at)
        if len(self.scope) != 2 or not all(self.scope) or type(self.revision) is not int or self.revision < 1:
            raise ValueError('invalid identity/revision')
        if not self.currency or self.recorded_at < self.event_time:
            raise ValueError('invalid currency or chronology')
        if self.value is not None:
            amount(self.value)


def period_as_of(rows, start, end, cutoff, currency):
    """Half-open event period, inclusive knowledge cutoff; select revision before filtering period.
    A known subtotal is not a complete total. Corrections can move across periods.
    """
    for t in (start, end, cutoff):
        aware(t)
    if start >= end or not currency:
        raise ValueError('invalid period/currency')
    seen, selected = {}, {}
    for row in rows:
        key = row.scope, row.revision
        if key in seen and seen[key] != row:
            raise ValueError('conflicting revision')
        seen[key] = row
        if row.recorded_at <= cutoff and (row.scope not in selected or row.revision > selected[row.scope].revision):
            selected[row.scope] = row
    scoped = [r for r in selected.values() if start <= r.event_time < end and r.currency == currency]
    return {'known_subtotal': sum((amount(r.value) for r in scoped if r.value is not None), Decimal(0)),
            'observed_rows': len(scoped), 'unknown_rows': sum(r.value is None for r in scoped),
            'completeness_proven': False}


def fx_bridge(estimate, invoice, common_rate, ledger_rate):
    """Same native currency; rates are reporting units per native unit.
    Caller supplies approved, dated and sourced rates. No rounding until presentation.
    """
    e, i, r, s = map(amount, (estimate, invoice, common_rate, ledger_rate))
    if r <= 0 or s <= 0:
        raise ValueError('nonpositive FX rate')
    native_gap = i - e
    usage_component = native_gap * r
    fx_component = i * (s - r)
    return {'native_gap': native_gap, 'common_rate_gap': usage_component,
            'fx_component': fx_component, 'mixed_rate_gap': i*s-e*r}


def stop_evidence(rows):
    """Descriptive bounds conditional on observed, deduplicated attempt rows.
    Missing stop reason or quantity is not a successful call or a zero.
    """
    n = capped = unknown = known_tokens = capped_tokens = uncertain_tokens = missing_tokens = 0
    for r in rows:
        n += 1
        stop, out = r.get('stop'), r.get('out')
        if stop is not None and (not isinstance(stop, str) or not stop):
            raise ValueError('invalid stop reason')
        if out is not None and (type(out) is not int or out < 0):
            raise ValueError('invalid output quantity')
        capped += stop == 'max_tokens'
        unknown += stop is None
        if out is None:
            missing_tokens += 1
        else:
            known_tokens += out
            capped_tokens += out if stop == 'max_tokens' else 0
            uncertain_tokens += out if stop is None else 0
    return {'observed': n, 'cap': capped, 'unknown_stop': unknown,
            'call_bounds': (capped/n, (capped+unknown)/n) if n else None,
            'known_output_tokens': known_tokens, 'missing_output_rows': missing_tokens,
            'token_bounds': (capped_tokens/known_tokens, (capped_tokens+uncertain_tokens)/known_tokens)
                if known_tokens and not missing_tokens else None}
