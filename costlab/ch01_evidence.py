"""Offline provenance audit of stored Chapter 1 records; not an API or invoice verification."""
from collections import defaultdict, Counter
from decimal import Decimal
from datetime import datetime


def audit_sessions(rows):
    """Validate unique events, contiguous steps, recorded termination and cost evidence.

    An end_turn is a transport stop, not a verified accepted outcome. Billed cost
    remains absent unless provided on every constituent record.
    """
    import json
    rows = list(rows)
    ids, grouped = set(), defaultdict(list)
    for row in rows:
        rid = row['record_id']
        if not rid or rid in ids:
            raise ValueError('duplicate or missing record ID')
        ids.add(rid)
        notes = json.loads(row['notes'])
        if not notes['session_id'] or not isinstance(notes['step'], int) or notes['step'] < 1:
            raise ValueError('missing session or invalid step')
        for field in ('input_tokens', 'output_tokens', 'cache_read_tokens', 'cache_write_tokens'):
            if not isinstance(row[field], int) or row[field] < 0:
                raise ValueError('invalid token count')
        for field in ('estimated_cost_usd', 'billed_cost_usd'):
            if row[field] is not None:
                amount = Decimal(str(row[field]))
                if not amount.is_finite() or amount < 0:
                    raise ValueError('invalid cost')
        if datetime.fromisoformat(row['occurred_at'].replace('Z', '+00:00')).tzinfo is None:
            raise ValueError('timestamp has no time zone')
        grouped[notes['session_id']].append((notes, row))
    sessions = {}
    stops = Counter()
    for sid, entries in grouped.items():
        entries.sort(key=lambda item: item[0]['step'])
        if [n['step'] for n, _ in entries] != list(range(1, len(entries)+1)):
            raise ValueError('missing or duplicate session step')
        stops.update(n['stop_reason'] for n, _ in entries)
        sessions[sid] = {'calls':len(entries), 'last_stop':entries[-1][0]['stop_reason'],
                         'input_tokens':sum(r['input_tokens'] for _,r in entries),
                         'output_tokens':sum(r['output_tokens'] for _,r in entries),
                         'estimated_usd':sum((Decimal(str(r['estimated_cost_usd'])) for _,r in entries),Decimal(0)) if all(r['estimated_cost_usd'] is not None for _,r in entries) else None,
                         'accepted_outcome':None}
    def total(field):
        return sum((Decimal(str(r[field])) for r in rows),Decimal(0)) if rows and all(r[field] is not None for r in rows) else None
    return {'events':len(rows), 'sessions':sessions, 'stop_reasons':dict(stops),
            'estimated_usd':total('estimated_cost_usd'), 'billed_usd':total('billed_cost_usd'),
            'accepted_outcomes':None}
