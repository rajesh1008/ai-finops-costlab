"""Illustrative hosted-session cost bridge. Counts are observed/synthetic, not settlement."""
from dataclasses import dataclass
from decimal import Decimal

D = Decimal
M = D(1_000_000)
MS_PER_HOUR = D(3_600_000)
STATES = frozenset({'running', 'idle', 'rescheduling', 'terminated'})


def _count(value: int) -> None:
    if type(value) is not int or value < 0:
        raise ValueError('nonnegative integer meter required')


def _money(value: Decimal) -> None:
    if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
        raise ValueError('finite nonnegative Decimal required')


@dataclass(frozen=True)
class Interval:
    start_ms: int
    end_ms: int
    state: str


def running_ms(intervals: list[Interval], *, start_ms: int, end_ms: int) -> int:
    """Require a complete, disjoint status timeline for one session/window.

    The caller clips the provider timeline to the billing window and deduplicates
    events first. Gaps, overlaps, unknown statuses and out-of-window intervals
    fail closed rather than silently imputing zero runtime.
    """
    _count(start_ms)
    _count(end_ms)
    if end_ms <= start_ms:
        raise ValueError('invalid window')
    cursor = start_ms
    total = 0
    for item in sorted(intervals, key=lambda i: i.start_ms):
        _count(item.start_ms)
        _count(item.end_ms)
        if item.state not in STATES or item.start_ms != cursor or not cursor < item.end_ms <= end_ms:
            raise ValueError('incomplete or invalid status timeline')
        if item.state == 'running':
            total += item.end_ms - item.start_ms
        cursor = item.end_ms
    if cursor != end_ms:
        raise ValueError('incomplete status timeline')
    return total


@dataclass(frozen=True)
class Estimate:
    tokens: Decimal
    runtime: Decimal
    search: Decimal

    @property
    def total(self) -> Decimal:
        return self.tokens + self.runtime + self.search


def hosted_estimate(*, uncached: int, cached: int, output: int, runtime_ms: int,
                    billable_searches: int, input_rate: Decimal = D('4'),
                    read_rate: Decimal = D('.20'), output_rate: Decimal = D('20'),
                    runtime_rate: Decimal = D('.08'), search_rate: Decimal = D('.01'),
                    token_multiplier: Decimal = D(1)) -> Estimate:
    """Disjoint counts; no cache writes or other fees in this narrow scenario.

    Rates are per million tokens, per running hour and per billable search.
    Caller must establish contractual eligibility of the token multiplier and
    completeness of usage. It never modifies runtime or search fees here.
    """
    for n in (uncached, cached, output, runtime_ms, billable_searches):
        _count(n)
    for rate in (input_rate, read_rate, output_rate, runtime_rate, search_rate, token_multiplier):
        _money(rate)
    if not token_multiplier:
        raise ValueError('positive token multiplier required')
    return Estimate(
        (uncached * input_rate + cached * read_rate + output * output_rate) / M * token_multiplier,
        D(runtime_ms) / MS_PER_HOUR * runtime_rate,
        D(billable_searches) * search_rate,
    )
