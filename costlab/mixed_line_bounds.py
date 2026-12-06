"""Partial identification of two-class positive billed charges, Chapter 1.

No probabilistic claim, no inferred usage or accepted outcome. Signed credits,
other charge categories and currency conversion require separate reconciliation.
"""
from dataclasses import dataclass
from decimal import Decimal as D

@dataclass(frozen=True)
class Bounds:
    output_low: D
    output_high: D
    input_low: D
    input_high: D
    output_decision: str
    mixed_share_threshold: D | None


def mixed_line_bounds(*, total: D, known_input: D, known_output: D, mixed: D,
                      low: D = D(0), high: D = D(1), threshold: D = D('.30')) -> Bounds:
    """Shares of total (not percentages); rule is strictly output > threshold."""
    vals = (total, known_input, known_output, mixed, low, high, threshold)
    if any(not v.is_finite() for v in vals):
        raise ValueError('finite Decimal inputs required')
    if total <= 0 or min(known_input, known_output, mixed) < 0:
        raise ValueError('positive total, nonnegative charges required')
    if known_input + known_output + mixed > total:
        raise ValueError('classified and mixed charges exceed total')
    if not D(0) <= low <= high <= D(1) or not D(0) <= threshold <= D(1):
        raise ValueError('invalid share or threshold')
    ol, oh = known_output + mixed*low, known_output + mixed*high
    il, ih = known_input + mixed*(1-high), known_input + mixed*(1-low)
    # Compare in currency rather than rounded ratios, including exact equality.
    cut = total * threshold
    decision = ('above' if ol > cut else 'not_above' if oh <= cut else 'unresolved')
    return Bounds(ol/total, oh/total, il/total, ih/total, decision,
                  (cut-known_output)/mixed if mixed else None)
