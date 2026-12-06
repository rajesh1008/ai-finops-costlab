"""Chapter 2: explicit provider counter semantics, not a live billing adapter.

Only complete, text-only usage fixtures are supported. Unknown counts are not
zero; reject incomplete records rather than quietly manufacturing an estimate.
See the provider's versioned endpoint and contract before production use.
"""
from dataclasses import dataclass
from decimal import Decimal
from collections.abc import Mapping


class UsageError(ValueError):
    """The response cannot be normalised without guessing."""


def count(record, field):
    value = record.get(field)
    if type(value) is not int or value < 0:
        raise UsageError(f"missing or invalid counter: {field}")
    return value


def nested(record, field):
    value = record.get(field)
    if not isinstance(value, Mapping):
        raise UsageError(f"missing or invalid breakdown: {field}")
    return value


@dataclass(frozen=True)
class Usage:
    uncached: int
    read: int
    write: int
    output: int
    reasoning: int | None = None  # subset of output, NEVER another charge
    tool_prompt: int = 0  # separately reported input, not necessarily same price

    @property
    def total(self):
        return self.uncached + self.read + self.write + self.output + self.tool_prompt


def normalise(provider, raw):
    """Complete fixture contract: callers explicitly supply confirmed zeros.

    `anthropic` is Messages; `openai` is inclusive input/output without a
    separate write charge; `gemini` is generateContent. It is not safe to
    apply these contracts to arbitrary product endpoints or billing exports.
    """
    if provider == 'anthropic':
        result = Usage(count(raw, 'input_tokens'), count(raw, 'cache_read_input_tokens'),
                       count(raw, 'cache_creation_input_tokens'), count(raw, 'output_tokens'))
    elif provider == 'openai':
        inp, out = count(raw, 'input_tokens'), count(raw, 'output_tokens')
        cache = count(nested(raw, 'input_tokens_details'), 'cached_tokens')
        thought = count(nested(raw, 'output_tokens_details'), 'reasoning_tokens')
        if cache > inp or thought > out:
            raise UsageError('subset exceeds parent counter')
        result = Usage(inp-cache, cache, 0, out, thought)
        if result.total != count(raw, 'total_tokens'):
            raise UsageError('reported total does not reconcile')
    elif provider == 'gemini':
        inp = count(raw, 'promptTokenCount')
        cache = count(raw, 'cachedContentTokenCount')
        thought = count(raw, 'thoughtsTokenCount')
        tool = count(raw, 'toolUsePromptTokenCount')
        if cache > inp:
            raise UsageError('cached subset exceeds prompt')
        result = Usage(inp-cache, cache, 0, count(raw, 'candidatesTokenCount')+thought,
                       thought, tool)
        if result.total != count(raw, 'totalTokenCount'):
            raise UsageError('reported total does not reconcile')
    else:
        raise UsageError('unsupported endpoint semantics')
    return result


def estimate(usage, rates, *, write_ttl_verified=False):
    """USD per million; token-only estimate. No invoice or live rate claim.

    A nonzero write count requires a single verified applicable write tier.
    Split multi-TTL writes before pricing elsewhere. Tool-input pricing must
    be explicit, never silently assumed to match ordinary input.
    """
    if usage.write and not write_ttl_verified:
        raise UsageError('cache write rate/TTL is unresolved')
    amounts = []
    for key in ('uncached', 'read', 'write', 'output', 'tool_prompt'):
        qty = getattr(usage, key)
        if type(qty) is not int or qty < 0:
            raise UsageError(f'invalid quantity {key}')
        if not qty:
            continue
        rate = rates.get(key)
        if not isinstance(rate, Decimal) or not rate.is_finite() or rate < 0:
            raise UsageError(f'missing/invalid decimal rate {key}')
        amounts.append(Decimal(qty)*rate/Decimal(1_000_000))
    return sum(amounts, Decimal(0))


def credit_months(gross_amounts, opening_credit):
    """Synthetic eligible-usage-only scenario; ignores taxes/expiry.

    Credits cannot drive an eligible payable below zero. Decimal amounts
    allow separate reporting of applied credits and remaining entitlement.
    """
    if not isinstance(opening_credit, Decimal) or not opening_credit.is_finite() or opening_credit < 0:
        raise ValueError('invalid opening credit')
    balance = opening_credit
    rows = []
    for gross in gross_amounts:
        if not isinstance(gross, Decimal) or not gross.is_finite() or gross < 0:
            raise ValueError('invalid gross amount')
        applied = min(balance, gross)
        balance -= applied
        rows.append((gross, applied, gross-applied, balance))
    return rows
