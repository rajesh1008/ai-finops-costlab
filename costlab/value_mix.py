"""Chapter 3: synthetic, cohort-aligned incremental economics and rate bridges."""
from dataclasses import dataclass
from decimal import Decimal as D


def dec(value):
    d = D(str(value))
    if not d.is_finite():
        raise ValueError('finite decimal required')
    return d


@dataclass(frozen=True)
class Segment:
    attempts: int
    success_rate: D
    incremental_value: D
    attempt_cost: D
    failure_rework: D

    def __post_init__(self):
        if type(self.attempts) is not int or self.attempts <= 0:
            raise ValueError('positive integer cohort size required')
        for name in ('success_rate', 'incremental_value', 'attempt_cost', 'failure_rework'):
            object.__setattr__(self, name, dec(getattr(self, name)))
        if not 0 <= self.success_rate <= 1 or min(self.incremental_value, self.attempt_cost, self.failure_rework) < 0:
            raise ValueError('invalid probability or monetary input')


def evaluate(segments, fixed_incremental_cost=0):
    """Rework is incremental to the comparator, not its already-counted handling cost."""
    segments = tuple(segments)
    fixed = dec(fixed_incremental_cost)
    if not segments or fixed < 0:
        raise ValueError('nonempty cohort and nonnegative fixed cost required')
    n = sum(s.attempts for s in segments)
    successes = sum(s.attempts * s.success_rate for s in segments)
    gross = sum(s.attempts * s.success_rate * s.incremental_value for s in segments)
    cost = fixed + sum(s.attempts * (s.attempt_cost + (1-s.success_rate)*s.failure_rework) for s in segments)
    opportunity = sum(s.attempts * s.incremental_value for s in segments)
    return dict(attempts=n, expected_successes=successes, success_rate=successes/n,
                gross=gross, cost=cost, net=gross-cost,
                value_weighted_success=gross/opportunity if opportunity else None,
                cost_per_success=cost/successes if successes else None)


def rate_bridge(old, backcast, new):
    """Descriptive bridge; same earlier population for old/backcast, not causal attribution."""
    a,b,c = map(dec, (old,backcast,new))
    if any(not 0 <= x <= 1 for x in (a,b,c)):
        raise ValueError('rates must be in [0,1]')
    return dict(definition_change=b-a, remaining_change=c-b, total_change=c-a,
                fixed_cost_per_attempt_change=b/c-1 if b and c else None)
