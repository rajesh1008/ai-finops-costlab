"""Conditional Chapter 5 policy economics. Not a causal estimator or scheduler."""
from decimal import Decimal as D
from dataclasses import dataclass


def nonnegative(value):
    value = D(str(value))
    if not value.is_finite() or value < 0:
        raise ValueError('expected finite nonnegative value')
    return value


@dataclass(frozen=True)
class CapScenario:
    baseline_cost: D
    baseline_successes: D
    affected_cost: D
    affected_successes: D
    affected_count: int
    prefix_cost: D
    recovery_fraction: D = D('0')
    recovery_cost_per_affected: D = D('0')
    value_per_success: D = D('1')

    def evaluate(self):
        total, successes, removed, lost, prefix, recover, handoff, value = map(nonnegative, (
            self.baseline_cost, self.baseline_successes, self.affected_cost, self.affected_successes,
            self.prefix_cost, self.recovery_fraction, self.recovery_cost_per_affected, self.value_per_success))
        n = self.affected_count
        if type(n) is not int or n < 0 or removed > total or lost > min(successes, n) or recover > 1:
            raise ValueError('inconsistent affected cohort or recovery fraction')
        if n == 0 and removed != 0:
            raise ValueError('empty affected cohort cannot carry cost')
        new_cost = total - removed + n * (prefix + handoff)
        net_lost = lost * (1 - recover)
        new_successes = successes - net_lost
        savings = total - new_cost
        return {'cost': new_cost, 'successes': new_successes, 'savings': savings,
                'lost_successes': net_lost, 'net_value_change': savings - value * net_lost,
                'cost_per_success': new_cost / new_successes if new_successes else None}


def wake_comparison(polls, events, extra_attempts, poll_model_cost, event_model_cost,
                    status_cost, event_overhead=0, polling_overhead=0):
    """Model attempts include billed repeats, not just distinct business events.

    Overheads are total workflow costs, on the same currency and time basis.
    The status-check design uses the same event overhead plus its check charges.
    """
    if any(type(x) is not int or x < 0 for x in (polls, events, extra_attempts)):
        raise ValueError('counts must be nonnegative integers')
    p, e, s, eo, po = map(nonnegative, (poll_model_cost, event_model_cost, status_cost, event_overhead, polling_overhead))
    polling = polls * p + po
    event_attempts = events + extra_attempts
    event_driven = event_attempts * e + eo
    checked = polls * s + event_driven
    return {'polling': polling, 'event_driven': event_driven, 'status_then_event': checked,
            'event_attempts': event_attempts, 'event_saving': polling - event_driven,
            'max_event_overhead_for_parity': polling - event_attempts * e}
