"""Offline gateway exposure arithmetic; not a distributed reservation system."""
from decimal import Decimal


def amount(value):
    x = Decimal(str(value))
    if not x.is_finite() or x < 0:
        raise ValueError('expected a finite nonnegative amount')
    return x


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError('expected a nonnegative integer count')
    return value


def outage_exposure(monthly_calls, downtime_fraction, average_cost):
    fraction = amount(downtime_fraction)
    if fraction > 1:
        raise ValueError('fraction exceeds one')
    return count(monthly_calls) * fraction * amount(average_cost)


def conditional_exposure_bound(replicas, attempts_per_replica, max_attempt_cost,
                               inflight_attempts, fixed_fee_bound=0):
    """Requires independently enforced total attempt allowances, bounded charges,
    and a disjoint set of previously admitted in-flight attempts."""
    n = count(replicas) * count(attempts_per_replica) + count(inflight_attempts)
    return n * amount(max_attempt_cost) + amount(fixed_fee_bound)


def cancellation_saving(abandoned, input_cost, output_cost, billed_fraction):
    """Conditional estimate; input cost unchanged; no extra fees or retry effects."""
    count(abandoned)
    amount(input_cost)
    f = amount(billed_fraction)
    if f > 1:
        raise ValueError('fraction exceeds one')
    return abandoned * amount(output_cost) * (1 - f)


def prefix_cost(calls, writes, write_cost, read_cost):
    n, w = count(calls), count(writes)
    if w > n:
        raise ValueError('writes exceed calls')
    return w * amount(write_cost) + (n-w) * amount(read_cost)
