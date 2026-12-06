"""Read-only replay of archived Chapter 2 usage. No network, no invoice inference."""
from collections import defaultdict
from decimal import Decimal
import json
from statistics import median, mean
from pathlib import Path
import re


def reasoning_replay(root: Path) -> dict:
    """Pair recorded per-trial token counts with archived grader flags.

    Flags came from a substring test, not an independent assessment of the raw answer.
    The JSONL does not retain full response text. Never infer invoice settlement.
    """
    rows = defaultdict(list)
    seen = set()
    grades = {}
    for line in (root / 'reasoning-trials-2026-11-10.txt').read_text().splitlines():
        m = re.fullmatch(r'(no-thinking|thinking-2048) (\d+): correct=(True|False) billed_output=(\d+)', line)
        if m:
            arm, trial, passed, count = m.groups()
            key = f'{arm}-{trial}'
            if key in grades:
                raise ValueError('duplicate archived grade')
            grades[key] = (passed == 'True', int(count))
    for line in (root / 'reasoning-trials-2026-11-10.jsonl').read_text().splitlines():
        row = json.loads(line)
        sid = json.loads(row['notes'])['session_id']
        if sid in seen or sid not in grades or grades[sid][1] != row['output_tokens']:
            raise ValueError('inconsistent trial or grade')
        seen.add(sid)
        rows[sid.rsplit('-', 1)[0]].append((row, grades[sid][0]))
    if seen != set(grades):
        raise ValueError('unmatched archived grade')
    out = {}
    for arm, pairs in rows.items():
        tok = [r['output_tokens'] for r, _ in pairs]
        cost = sum((Decimal(str(r['estimated_cost_usd'])) for r, _ in pairs), Decimal(0))
        n = sum(p for _, p in pairs)
        out[arm] = dict(trials=len(tok), recorded_passes=n, median_output=median(tok),
                        mean_output=mean(tok), estimated_total=str(cost),
                        estimated_per_recorded_pass=str(cost / n) if n else None,
                        billed_total=None)
    return out


def xai_replay(root: Path) -> dict:
    data = json.loads((root / 'xai/thinking-three-ways-2026-11-16.json').read_text(), parse_float=Decimal)
    rows = defaultdict(list)
    seen = set()
    for r in data['calls']:
        key = (r['arm'], r['task'])
        if key in seen:
            raise ValueError('duplicate arm/task')
        seen.add(key)
        rows[r['arm']].append(r)
    result = {}
    for arm, rs in rows.items():
        reported = [r['xai_reported_usd'] for r in rs]
        total = sum(reported, Decimal(0)) if all(v is not None for v in reported) else None
        priced = sum((r['cost_xai']['total'] for r in rs), Decimal(0))
        n = sum(r['correct'] for r in rs)
        completion = sum(r['completion_tokens'] for r in rs)
        reasoning = sum(r['reasoning_tokens'] for r in rs)
        result[arm] = dict(calls=len(rs), recorded_passes=n, completion_tokens=completion,
                           reasoning_tokens=reasoning, median_completion=median(r['completion_tokens'] for r in rs),
                           median_ms=str(median(r['wall_ms'] for r in rs)),
                           reported_usage_cost=str(total) if total is not None else None,
                           estimate=str(priced), estimated_per_recorded_pass=str(priced / n) if n else None,
                           invoice_total=None)
    return result


def tool_count_replay(root: Path) -> list:
    rows = json.loads((root / 'tool-floor-2026-11-11.json').read_text())
    return [dict(model=r['model'], count_estimate_without_tool=r['no_tools'],
                 auto_extra=r['one_tool_auto']-r['no_tools'],
                 forced_extra_over_auto=r['one_tool_forced']-r['one_tool_auto']) for r in rows]


def billed_output_replay(root: Path) -> dict:
    groups = defaultdict(list)
    for line in (root / 'billed-output-lab-2026-11-11.jsonl').read_text().splitlines():
        row = json.loads(line)
        groups[row['model']].append(row)
    return {model: dict(calls=len(rs), mean_usage_output=mean(r['out'] for r in rs),
                        mean_visible_chars=mean(r['text_chars'] for r in rs),
                        thinking_blocks=sum('thinking' in r['types'] for r in rs),
                        end_turn=sum(r['stop']=='end_turn' for r in rs)) for model, rs in groups.items()}


def ocr_expected_cost(base: Decimal, error_probability: Decimal, consequence: Decimal) -> Decimal:
    """Per-page expected direct and incremental error cost; illustrative, risk-neutral.

    Hard quality constraints must be applied separately, and error cost must not already
    be included in base. Not a claim that rare severe errors can be monetised away.
    """
    if not all(x.is_finite() for x in (base, error_probability, consequence)):
        raise ValueError('non-finite input')
    if base < 0 or consequence < 0 or not 0 <= error_probability <= 1:
        raise ValueError('invalid cost or probability')
    return base + error_probability * consequence
