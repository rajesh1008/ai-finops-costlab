"""Calendar-weighted synthetic projections; no implicit missing-stratum estimate."""
from decimal import Decimal

def project(days, observations, assumed=None):
    assumed = {} if assumed is None else assumed
    if not days or set(observations) - set(days) or set(assumed) - set(days):
        raise ValueError('invalid calendar strata')
    total = Decimal(0)
    def money(x):
        v = Decimal(str(x))
        if not v.is_finite() or v < 0:
            raise ValueError('nonnegative finite cost required')
        return v
    for label, n in days.items():
        if type(n) is not int or n < 0:
            raise ValueError('nonnegative integer days required')
        if not n:
            continue
        vals = [money(x) for x in observations.get(label, [])]
        if vals and label in assumed:
            raise ValueError('observed and assumed rates overlap')
        if vals:
            rate = sum(vals) / len(vals)
        elif label in assumed:
            rate = money(assumed[label])
        else:
            raise ValueError(f'missing rate: {label}')
        total += n * rate
    return total
