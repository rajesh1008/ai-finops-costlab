from decimal import Decimal as D
import copy
import pytest
from costlab.usage_semantics import normalise, estimate, credit_months, UsageError, Usage
from scripts.usage_semantics_lab import examples

RATES = {'uncached': D('3'), 'read': D('.3'), 'output': D('15')}

@pytest.mark.parametrize('provider', ['anthropic', 'openai', 'gemini'])
def test_equivalent_text_counts(provider):
    u = normalise(provider, examples()[provider])
    assert (u.uncached, u.read, u.output, u.total) == (3500, 1500, 900, 5900)
    assert estimate(u, RATES) == D('.02445')
    assert u.reasoning == (None if provider == 'anthropic' else 200)

@pytest.mark.parametrize('field,value', [('input_tokens', None), ('input_tokens', True),
                                         ('cache_read_input_tokens', -1), ('output_tokens', 1.5)])
def test_bad_count(field, value):
    raw = examples()['anthropic']; raw[field] = value
    with pytest.raises(UsageError): normalise('anthropic', raw)


def test_missing_cache_breakdown():
    raw = examples()['openai']; del raw['input_tokens_details']['cached_tokens']
    with pytest.raises(UsageError): normalise('openai', raw)


def test_invalid_subset():
    raw = examples()['openai']; raw['output_tokens_details']['reasoning_tokens'] = 901
    with pytest.raises(UsageError): normalise('openai', raw)


def test_bad_total():
    raw = examples()['gemini']; raw['totalTokenCount'] += 1
    with pytest.raises(UsageError): normalise('gemini', raw)


def test_tool_prompt_requires_rate():
    raw = examples()['gemini']; raw['toolUsePromptTokenCount'] = 100; raw['totalTokenCount'] += 100
    u = normalise('gemini', raw)
    with pytest.raises(UsageError): estimate(u, RATES)
    assert estimate(u, {**RATES, 'tool_prompt': D('4')}) == D('.02485')


def test_unknown_write_ttl():
    u = Usage(0, 0, 10, 0)
    with pytest.raises(UsageError): estimate(u, {'write': D('3.75')})
    assert estimate(u, {'write': D('3.75')}, write_ttl_verified=True) == D('.0000375')


def test_missing_rate_and_nan():
    u = normalise('openai', examples()['openai'])
    with pytest.raises(UsageError): estimate(u, {})
    with pytest.raises(UsageError): estimate(u, {**RATES, 'read': D('NaN')})


def test_credit_exhaustion():
    rows = credit_months(map(D, ['38000','41000','44000']), D('120000'))
    assert rows == [(D(38000),D(38000),D(0),D(82000)),
                    (D(41000),D(41000),D(0),D(41000)),
                    (D(44000),D(41000),D(3000),D(0))]
    assert sum(x[1] for x in rows) == D(120000)


def test_invalid_credit():
    with pytest.raises(ValueError): credit_months([D('-1')], D(0))
