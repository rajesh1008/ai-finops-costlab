from decimal import Decimal as D
from pathlib import Path
import json
import shutil
import pytest
from costlab.ch02_evidence import (reasoning_replay, xai_replay, tool_count_replay,
                                   billed_output_replay, ocr_expected_cost)
ROOT = Path(__file__).resolve().parents[1] / 'runs'


def test_archived_reasoning_medians_and_costs():
    r = reasoning_replay(ROOT)
    assert r['no-thinking']['median_output'] == 76
    assert r['thinking-2048']['median_output'] == 397
    assert D(r['no-thinking']['estimated_total']) == D('0.004920')
    assert D(r['thinking-2048']['estimated_total']) == D('0.020960')


def test_reasoning_recorded_pass_not_invoice():
    r = reasoning_replay(ROOT)
    assert r['no-thinking']['recorded_passes'] == 1
    assert r['thinking-2048']['recorded_passes'] == 10
    assert D(r['thinking-2048']['estimated_per_recorded_pass']) == D('0.002096')
    assert all(a['billed_total'] is None for a in r.values())


def test_mismatched_grade_detected(tmp_path):
    for name in ('reasoning-trials-2026-11-10.txt','reasoning-trials-2026-11-10.jsonl'):
        shutil.copy(ROOT / name, tmp_path / name)
    f = tmp_path / 'reasoning-trials-2026-11-10.txt'
    f.write_text(f.read_text().replace('billed_output=84', 'billed_output=85', 1))
    with pytest.raises(ValueError): reasoning_replay(tmp_path)


def test_xai_counts_and_medians():
    r = xai_replay(ROOT)
    assert [r[k]['recorded_passes'] for k in ('plain-direct','plain-written-working','reasoning-direct')] == [5,11,12]
    assert [r[k]['median_completion'] for k in ('plain-direct','plain-written-working','reasoning-direct')] == [5.5,70,103.5]
    assert r['reasoning-direct']['completion_tokens'] == 1275
    assert r['reasoning-direct']['reasoning_tokens'] == 9877
    assert all(a['invoice_total'] is None for a in r.values())


def test_xai_estimate_reconciles_to_archived_usage_cost():
    for a in xai_replay(ROOT).values():
        assert abs(D(a['estimate']) - D(a['reported_usage_cost'])) < D('0.000000001')


def test_tool_floor():
    r = tool_count_replay(ROOT)
    assert [(a['auto_extra'],a['forced_extra_over_auto']) for a in r] == [(558,99),(371,130)]


def test_billed_output_counts():
    r = billed_output_replay(ROOT)
    assert sorted(a['calls'] for a in r.values()) == [36,36]
    assert sorted(round(a['mean_usage_output']) for a in r.values()) == [53,137]
    assert all(a['end_turn'] == 36 for a in r.values())


def test_ocr_economic_reversal():
    assert ocr_expected_cost(D('.003196'),D('.02'),D('2')) == D('.043196')
    assert ocr_expected_cost(D('.00385'),D('.01'),D('2')) == D('.02385')


@pytest.mark.parametrize('p',[D('-0.01'),D('1.01'),D('NaN')])
def test_invalid_probability(p):
    with pytest.raises(ValueError): ocr_expected_cost(D('1'),p,D('2'))
