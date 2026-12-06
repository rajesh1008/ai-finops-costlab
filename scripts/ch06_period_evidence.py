"""Synthetic close/FX scenario plus replay of archived usage rows; no API calls."""
import json
from datetime import datetime, timezone
from pathlib import Path
from costlab.period_evidence import ChargeRevision, period_as_of, fx_bridge, stop_evidence

def t(m,d): return datetime(2026,m,d,tzinfo=timezone.utc)

def run():
    rows=[ChargeRevision(('demo','a'),1,t(10,30),t(11,1),'USD','100'),
          ChargeRevision(('demo','b'),1,t(10,30),t(11,4),'USD','20'),
          ChargeRevision(('demo','a'),2,t(10,30),t(11,6),'USD','90')]
    fixture=Path(__file__).resolve().parents[1]/'runs/maxtokens-lab-2026-11-11.jsonl'
    archived=[json.loads(x) for x in fixture.read_text().splitlines()]
    return {'synthetic_close':{str(d):period_as_of(rows,t(10,1),t(11,1),t(11,d),'USD') for d in [3,4,6]},
            'synthetic_fx':fx_bridge('200000','203000','.92','.89'),
            'archived_stop':{m:stop_evidence([r for r in archived if r['model']==m]) for m in sorted({r['model'] for r in archived})}}
if __name__=='__main__': print(json.dumps(run(),default=str,indent=2))
