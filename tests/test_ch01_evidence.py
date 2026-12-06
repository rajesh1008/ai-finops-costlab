from pathlib import Path
from copy import deepcopy
import json
from decimal import Decimal as D
import pytest
from costlab.ch01_evidence import audit_sessions
from costlab.invoice import summarise
from costlab.records import InvoiceLine

ROOT=Path(__file__).resolve().parents[1]
def records():
    return [json.loads(x) for x in (ROOT/'runs/meter-2026-11-10.jsonl').read_text().splitlines()]

def test_archived_sessions_reconcile():
    a=audit_sessions(records())
    assert a['events']==19 and len(a['sessions'])==10
    assert a['stop_reasons']=={'end_turn':10,'tool_use':9}
    assert a['estimated_usd']==D('0.019708') and a['billed_usd'] is None
    assert a['accepted_outcomes'] is None
    assert a['sessions']['loop-1']['calls']==4 and a['sessions']['loop-2']['calls']==3
    assert all(s['accepted_outcome'] is None for s in a['sessions'].values())

def test_exact_fixture_reconciliation():
    data=json.loads((ROOT/'fixtures/fieldstone_invoices.json').read_text())
    a=summarise(InvoiceLine(**r) for r in data['lines'])
    assert a['total_usd']==180000 and a['unattributed_usd']==108000 and a['attribution_coverage']==.4
    assert a['by_class']['mixed_unsplit']==43400 and a['by_class']['output_tokens']==30750
    assert '60 percent' in data['baseline_note']

def test_missing_billed_not_zero():
    r=records()[:1]; r[0]['billed_cost_usd']=0
    assert audit_sessions(r)['billed_usd']==0
    r[0]['billed_cost_usd']=None
    assert audit_sessions(r)['billed_usd'] is None

def test_partial_estimate_not_complete():
    r=records(); r[0]['estimated_cost_usd']=None
    assert audit_sessions(r)['estimated_usd'] is None

def test_duplicate_record_rejected():
    r=records(); r.append(deepcopy(r[0]))
    with pytest.raises(ValueError): audit_sessions(r)

def test_missing_step_rejected():
    r=records(); i=next(i for i,x in enumerate(r) if json.loads(x['notes'])['step']==2 and json.loads(x['notes'])['session_id']=='loop-1'); r.pop(i)
    with pytest.raises(ValueError): audit_sessions(r)

@pytest.mark.parametrize('field,value',[('input_tokens',-1),('estimated_cost_usd','NaN'),('billed_cost_usd',-1),('occurred_at','2026-11-09T18:00:00')])
def test_invalid_evidence(field,value):
    r=records(); r[0][field]=value
    with pytest.raises(ValueError): audit_sessions(r)

def test_empty_is_not_evidence_of_zero():
    a=audit_sessions([])
    assert a['estimated_usd'] is None and a['billed_usd'] is None and a['accepted_outcomes'] is None
