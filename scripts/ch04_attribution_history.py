"""Synthetic reproducible illustration; no invoice or actual owner approvals."""
import json
from datetime import date
from costlab.attribution_history import *
d = date.fromisoformat
before = RegistrySnapshot('query', d('2026-10-01'), 'v1', (OwnerInterval(d('2026-10-01'), d('2026-10-16'), 'A', True), OwnerInterval(d('2026-10-16'), None, 'B', True)))
after = RegistrySnapshot('query', d('2026-11-05'), 'v2', (OwnerInterval(d('2026-10-01'), d('2026-10-12'), 'A', True), OwnerInterval(d('2026-10-12'), None, 'B', False)))
from datetime import timedelta
rollups = {}
for cutoff in ['2026-10-31','2026-11-05']:
    totals = {}
    for i in range(31):
        row = resolve([before,after], 'query', d('2026-10-01')+timedelta(days=i), d(cutoff))
        key = f'{row.owner}:{"accepted" if row.accepted else "unaccepted"}'
        totals[key] = totals.get(key,0)+70000
    rollups[cutoff] = totals
fixed = split_cents(600000, {'search':14,'support':30,'sales':6})
variable = split_cents(1200000, {'search':62,'support':23,'sales':5})
print(json.dumps({'evidence':'synthetic; amounts in integer cents','rollups':rollups,'hybrid':{k:fixed[k]+variable[k] for k in fixed},'capacity':capacity_allocation(600000,100,{'search':35,'support':25,'sales':10})},indent=2))
