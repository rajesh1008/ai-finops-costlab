#!/usr/bin/env python3
"""Synthetic, offline; no API or invoice calls."""
from datetime import datetime, timezone, timedelta
from dataclasses import replace
from pathlib import Path
import json, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from costlab.billing_evidence import Observation, Snapshot, observations_as_of, reconcile_native

t = datetime(2026,10,1,tzinfo=timezone.utc)
a = Observation(('acct','cred','attempt'),1,t,(1000,100,0,0),'v1')
b = replace(a,revision=2,recorded_at=t+timedelta(days=1),tariff_version='v2')
rates = {'v1': ('1','5','.1','1.25'), 'v2': ('2','5','.1','1.25')}
s = Snapshot(('issuer','account','October','feed'),1,True,(('r1','i1','USD','100'),('r2','i2','USD','200')))
results = reconcile_native([s],{(*s.partition[:3],'i1','USD'):'110',(*s.partition[:3],'i2','USD'):'190'})
out = {'classification':'synthetic offline', 'initial_estimate':str(observations_as_of([a,b],t)[a.scope].estimate(rates)), 'revised_estimate':str(observations_as_of([a,b],b.recorded_at)[a.scope].estimate(rates)), 'unknown_estimate':replace(a,quantities=(1000,None,0,0)).estimate(rates), 'invoice_residuals': [{'key':k,'export':str(v[0]),'invoice':str(v[1]),'delta':str(v[2]),'passes':v[3]} for k,v in results.items()]}
print(json.dumps(out,indent=2))
