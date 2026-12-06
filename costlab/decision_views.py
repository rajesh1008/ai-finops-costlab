"""Illustrative Chapter 1 management allocation; not an accounting engine."""
from decimal import Decimal
from dataclasses import dataclass

D = Decimal

@dataclass(frozen=True)
class DecisionViews:
    billed: Decimal
    effective_technology: Decimal
    delivery: Decimal
    future_period_allocation: Decimal
    per_attempt: Decimal | None
    per_accepted: Decimal | None


def first_period_views(*, commitment: Decimal, periods: int, usage: Decimal,
                       credit: Decimal, labour: Decimal, attempts: int,
                       accepted: int) -> DecisionViews:
    """A first-period invoice with upfront purchase and current-period credit.

    Equal service periods assumed; no tax, FX, pre-existing obligations or cash
    timing model. Not applicable to already-amortised provider cost rows.
    """
    if periods < 1 or not 0 <= accepted <= attempts:
        raise ValueError('invalid periods or outcome counts')
    if any(not x.is_finite() or x < 0 for x in (commitment, usage, credit, labour)):
        raise ValueError('expected finite nonnegative amounts')
    if credit > usage:
        raise ValueError('credit must apply to this usage only')
    billed = commitment + usage - credit
    effective = commitment / D(periods) + usage - credit
    delivery = effective + labour
    return DecisionViews(billed, effective, delivery, billed-effective,
                         delivery / D(attempts) if attempts else None,
                         delivery / D(accepted) if accepted else None)
