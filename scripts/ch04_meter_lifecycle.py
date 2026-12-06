"""Synthetic stream/retry replay: no API requests or financial settlement."""
import json
from decimal import Decimal as D
from costlab.meter_lifecycle import Snapshot, reduce_snapshots


def fixture():
    def s(event, attempt, logical, rev, status, cost, basis, retry=None):
        return Snapshot('gateway-a', event, attempt, logical, rev, status,
                        D(cost) if cost is not None else None, basis, retry)
    start = s('e1', 'a1', 'r1', 0, 'open', None, 'unknown')
    partial = s('e2', 'a1', 'r1', 1, 'client_abort', '0.08', 'estimate')
    final = s('e3', 'a1', 'r1', 2, 'client_abort', '0.12', 'provider_usage')
    retry = s('e4', 'a2', 'r1', 0, 'ok', '0.20', 'provider_usage', 'a1')
    unknown = s('e5', 'a3', 'r2', 0, 'timeout', None, 'unknown')
    rejected = s('e6', 'a4', 'r3', 0, 'rejected', '0', 'not_dispatched')
    return [start, partial, retry, unknown, rejected, partial], final, ['a1','a2','a3','a4','a5']


def run():
    events, final, expected = fixture()
    out = {}
    for name, batch in [('initial', events), ('late_usage', [final, *events])]:
        v = reduce_snapshots(batch, expected_attempt_ids=expected)
        out[name] = dict(deliveries=len(batch), attempts=len(v.attempts),
                         duplicate_deliveries=v.duplicate_deliveries,
                         missing_attempt_ids=v.missing_attempt_ids,
                         unknown_cost_ids=v.unknown_cost_ids,
                         known_cost=str(v.known_cost), provisional_cost=str(v.provisional_cost))
    return out


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
