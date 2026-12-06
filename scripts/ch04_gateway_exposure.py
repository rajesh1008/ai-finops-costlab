#!/usr/bin/env python3
"""Offline synthetic scenarios and independent summary of archived usage records."""
import json
from decimal import Decimal
from pathlib import Path
from costlab.gateway_exposure import (outage_exposure, conditional_exposure_bound,
                                     cancellation_saving, prefix_cost)


def replay(path):
    groups = {}
    for line in Path(path).read_text().splitlines():
        chain = json.loads(line)
        key = str(chain['gap'])
        rows = chain['rows']
        if len(rows) != 4 or {r['k'] for r in rows} != set(range(4)) or any('error' in r for r in rows):
            raise ValueError('incomplete chain')
        g = groups.setdefault(key, {'chains': 0, 'calls': 0, 'reads': 0, 'writes': 0, 'cost': Decimal(0)})
        g['chains'] += 1
        g['calls'] += len(rows)
        for r in rows:
            g['reads'] += r['cr'] > 0
            g['writes'] += r['cw'] > 0
            # Reprice using the archived experiment's assumed USD rates per million.
            cost = (Decimal(r['in']) + 5*Decimal(r['out']) + Decimal('.1')*r['cr'] + Decimal('1.25')*r['cw']) / 1_000_000
            if abs(cost-Decimal(str(r['cost']))) > Decimal('0.000000000001'):
                raise ValueError('archived estimated cost mismatch')
            g['cost'] += cost
    for g in groups.values():
        g['mean_chain_cost'] = str(g.pop('cost') / g['chains'])
    return groups

if __name__ == '__main__':
    print(json.dumps({'scope': 'synthetic arithmetic and archived estimated usage; not invoice or fresh API evidence',
      'mean_outage_scenario': str(outage_exposure(20_000_000,'.001','.009')),
      'conditional_outage_bound': str(conditional_exposure_bound(6,500,'.08',120,20)),
      'cancellation_saving_40pct': str(cancellation_saving(30_000,'.02','.03','.4')),
      'cancellation_saving_70pct': str(cancellation_saving(30_000,'.02','.03','.7')),
      'prefix_all_writes': str(prefix_cost(2000,2000,'.075','.006')),
      'prefix_one_write': str(prefix_cost(2000,1,'.075','.006')),
      'prefix_101_writes': str(prefix_cost(2000,101,'.075','.006')),
      'archived_stagger': replay(Path(__file__).resolve().parents[1]/'runs/cache-stagger-lab-2026-11-15.jsonl')}, indent=2))
