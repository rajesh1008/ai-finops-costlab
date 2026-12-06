import json
from pathlib import Path
import pytest
from costlab.judge_replay import replay


def row(good=True, verdict='CORRECT', **kw):
    return dict(item=0, rep=0, good=good, verdict=verdict,
                right=verdict != 'OTHER' and (verdict=='CORRECT') == good,
                **{'in':100,'out':20}) | kw


def test_abstention_is_not_negative():
    result = replay([row(False,'OTHER')])
    assert result['tn'] == 0 and result['abstain_negative'] == 1
    assert result['accuracy_decided'] is None and result['coverage']==0


def test_conditional_accuracy():
    result = replay([row(),row(True,'OTHER',rep=1)])
    assert result['accuracy_decided']==1 and result['accuracy_all']==.5
    assert result['unique_items']==1 and result['in']==200


@pytest.mark.parametrize('rows', [[],[row(),row()], [row(),row(False,'INCORRECT',rep=1)],
                                [row(right=False)], [row(**{'out':-1})], [row(item=-1)],
                                [row(verdict='MAYBE')], [row(good=1)]])
def test_invalid_records(rows):
    with pytest.raises(ValueError):
        replay(rows)


@pytest.mark.parametrize('suffix,expected', [('',[(30,30,0),(55,0,5)]),('-reason_first',[(60,0,0),(60,0,0)])])
def test_archive(suffix,expected):
    p=Path(__file__).resolve().parents[1]/'runs'/f'judge-cost-lab-2026-11-11{suffix}.jsonl'
    rows=[json.loads(l) for l in p.read_text().splitlines()]
    for model,(correct,fn,abstain) in zip(sorted({r['model'] for r in rows}),expected,strict=True):
        x=replay([r for r in rows if r['model']==model])
        assert (x['tp']+x['tn'],x['fn'],x['abstain_positive'])==(correct,fn,abstain)
        assert x['n']==60 and x['unique_items']==30
