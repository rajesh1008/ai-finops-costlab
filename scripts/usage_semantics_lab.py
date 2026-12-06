"""Chapter 2 synthetic text counters and hypothetical rates. No network."""
from decimal import Decimal as D
from costlab.usage_semantics import normalise, estimate, credit_months


def examples():
    return {
        'anthropic': {'input_tokens': 3500, 'cache_read_input_tokens': 1500,
                      'cache_creation_input_tokens': 0, 'output_tokens': 900},
        'openai': {'input_tokens': 5000, 'input_tokens_details': {'cached_tokens': 1500},
                   'output_tokens': 900, 'output_tokens_details': {'reasoning_tokens': 200},
                   'total_tokens': 5900},
        'gemini': {'promptTokenCount': 5000, 'cachedContentTokenCount': 1500,
                   'candidatesTokenCount': 700, 'thoughtsTokenCount': 200,
                   'toolUsePromptTokenCount': 0, 'totalTokenCount': 5900},
    }


def main():
    rates = {'uncached': D('3'), 'read': D('0.3'), 'output': D('15')}
    print('mode: synthetic; equal illustrative rates, not provider list prices')
    for provider, raw in examples().items():
        u = normalise(provider, raw)
        print(provider, u, 'total', u.total, 'estimated_usd', estimate(u, rates))
    wrong = (D(5000)*3 + D(1500)*D('.3') + D(1100)*15)/D(1_000_000)
    print('inclusive counters priced twice:', wrong)
    for i, (gross, applied, payable, remaining) in enumerate(credit_months(
            map(D, ['38000', '41000', '44000']), D('120000')), 1):
        print(i, gross, applied, payable, remaining)


if __name__ == '__main__':
    main()
