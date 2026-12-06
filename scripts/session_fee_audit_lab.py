"""Replay a dated public tariff example and a synthetic status timeline offline."""
from decimal import Decimal as D
from costlab.session_fee_audit import Interval, running_ms, hosted_estimate


def main():
    for uncached, cached in [(50_000, 0), (10_000, 40_000)]:
        estimate = hosted_estimate(uncached=uncached, cached=cached, output=15_000,
                                   runtime_ms=3_600_000, billable_searches=0)
        print(f'uncached={uncached} cached={cached} estimate={estimate.total}')
    timeline = [Interval(0, 1_800_000, 'running'), Interval(1_800_000, 3_600_000, 'idle'),
                Interval(3_600_000, 5_400_000, 'running')]
    ms = running_ms(timeline, start_ms=0, end_ms=5_400_000)
    result = hosted_estimate(uncached=10_000, cached=40_000, output=15_000,
                             runtime_ms=ms, billable_searches=3, token_multiplier=D('1.1'))
    print(f'synthetic running_ms={ms} tokens={result.tokens} runtime={result.runtime} '
          f'search={result.search} total={result.total}')

if __name__ == '__main__':
    main()
