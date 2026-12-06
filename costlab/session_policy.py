"""Conditional session-policy arithmetic; no supplier billing or outcome validation."""
from fractions import Fraction as F


def context_cost(steps, floor, growth, output, *, input_rate=1, output_rate=5,
                 read_rate='0.1', write_rate='1.25', cache=False):
    """Disjoint token buckets, USD per million; cache assumes cold start then exact reuse."""
    if any(type(x) is not int or x < 0 for x in (steps, floor, growth, output)):
        raise ValueError('nonnegative integer counts required')
    rates = tuple(F(str(x)) for x in (input_rate, output_rate, read_rate, write_rate))
    if any(x < 0 for x in rates):
        raise ValueError('negative rate')
    ir, o, r, w = rates
    total = steps*floor + growth*steps*(steps-1)//2
    written = floor + (steps-1)*growth if cache and steps else 0
    read = total-written if cache else 0
    ordinary = total-read-written
    cost = (ordinary*ir + read*r + written*w + steps*output*o)/1000000
    return dict(total_input=total, ordinary=ordinary, read=read, written=written, cost=cost)


def review_policy(model_cost, review_cost, sample, rejection, *, forced_recheck=True):
    """IID per-draft scenario, review detects all defined bad drafts, no truncation.

    A rejected sampled draft may trigger mandatory review until accepted or return
    to random sampling. The two policies have different expected costs and leakage.
    """
    m,h,q,p = map(lambda x:F(str(x)), (model_cost,review_cost,sample,rejection))
    if min(m,h,q,p)<0 or q>1 or p>=1:
        raise ValueError('invalid costs or probabilities; require rejection < 1')
    if forced_recheck:
        cost=m+q*h+q*p*(m+h)/(1-p)
        leak=(1-q)*p
    else:
        cost=(m+q*h)/(1-q*p)
        leak=(1-q)*p/(1-q*p)
    return dict(cost=cost, leakage=leak)
