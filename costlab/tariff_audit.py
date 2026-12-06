"""Exact illustrative tariff and rounding scenarios; not provider invoice evidence."""
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_DOWN
from enum import Enum

D = Decimal
MILLION = D(1_000_000)

class TierPolicy(str, Enum):
    WHOLE_REQUEST = 'whole_request'
    MARGINAL_INPUT = 'marginal_input'
    HYBRID = 'hybrid'


def tier_cost(prompt: int, output: int, threshold: int, *, policy: TierPolicy,
              low_in: Decimal = D(3), low_out: Decimal = D(15),
              high_in: Decimal = D(6), high_out: Decimal = D('22.5'),
              inclusive: bool = False) -> Decimal:
    """Marginal input retains base output rate; hybrid reprices output too.

    Inclusive trigger is only meaningful for a request-level tier, not marginal
    input alone; callers must supply counts in the contract's threshold unit.
    """
    if any(type(n) is not int or n < 0 for n in (prompt, output, threshold)):
        raise ValueError('nonnegative integer counts required')
    if threshold == 0 or not isinstance(policy, TierPolicy):
        raise ValueError('positive threshold and explicit policy required')
    rates = (low_in, low_out, high_in, high_out)
    if any(not isinstance(r, Decimal) or not r.is_finite() or r < 0 for r in rates):
        raise ValueError('finite nonnegative Decimal rates required')
    if inclusive and policy is not TierPolicy.WHOLE_REQUEST:
        raise ValueError('inclusive trigger requires whole-request policy in this example')
    if prompt < threshold or (prompt == threshold and not inclusive):
        return (prompt * low_in + output * low_out) / MILLION
    if policy is TierPolicy.WHOLE_REQUEST:
        return (prompt * high_in + output * high_out) / MILLION
    return (threshold * low_in + (prompt - threshold) * high_in
            + output * (high_out if policy is TierPolicy.HYBRID else low_out)) / MILLION


def rounding_bridge(amount: Decimal, count: int, quantum: Decimal = D('0.0001'),
                    *, mode: str = ROUND_HALF_EVEN) -> tuple[Decimal, Decimal, Decimal]:
    """Identical nonnegative calls: per-event total, aggregate-rounded total, signed residual.

    Only power-of-ten decimal quanta are accepted; signed adjustments are a separate ledger.
    """
    if not isinstance(amount, Decimal) or not amount.is_finite() or amount < 0:
        raise ValueError('finite nonnegative amount required')
    if type(count) is not int or count < 0:
        raise ValueError('nonnegative integer count required')
    if not isinstance(quantum, Decimal) or not quantum.is_finite() or quantum <= 0 or quantum.normalize().as_tuple().digits != (1,):
        raise ValueError('power-of-ten quantum required')
    if mode not in (ROUND_HALF_EVEN, ROUND_DOWN):
        raise ValueError('unsupported rounding mode')
    quantum = quantum.normalize()
    event_total = amount.quantize(quantum, rounding=mode) * count
    aggregate = (amount * count).quantize(quantum, rounding=mode)
    return event_total, aggregate, aggregate - event_total
