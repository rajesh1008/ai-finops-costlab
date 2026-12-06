"""Offline token-estimate diagnostics, with task-family held-out calibration.

This is retrospective validation, not a cost guarantee or a production forecast.
"""
from collections import defaultdict
from math import isfinite


def _positive(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x) and x > 0


def audit_estimates(rows):
    """Fit a ratio-of-sums calibration on other families, evaluate on held-out rows.

    Input is one model's parsed, deduplicated prediction/task pairs. Repeats of a
    task family never cross the train/test boundary. No raw prediction text or
    input usage is inferred from the supplied record.
    """
    groups = defaultdict(list)
    seen = set()
    model = None
    for r in rows:
        if not isinstance(r['model'], str) or not r['model'] or not isinstance(r['kind'], str) or not r['kind']:
            raise ValueError('missing scope')
        if model is not None and model != r['model']:
            raise ValueError('mixed model')
        model = r['model']
        key = (r['kind'], r['p'], r['rep'])
        if key in seen:
            raise ValueError('duplicate prediction pair')
        seen.add(key)
        if not all(_positive(r[k]) for k in ('pred', 'actual')):
            raise ValueError('prediction and actual must be finite and positive')
        if not isinstance(r['pred_call_out'], (int, float)) or isinstance(r['pred_call_out'], bool) or not isfinite(r['pred_call_out']) or r['pred_call_out'] < 0:
            raise ValueError('invalid prediction usage')
        groups[r['kind']].append(r)
    if len(groups) < 2:
        raise ValueError('need at least two task families')
    rows = [r for g in groups.values() for r in g]
    total_actual = sum(r['actual'] for r in rows)
    total_pred = sum(r['pred'] for r in rows)
    calibrated = []
    folds = {}
    for kind, held in sorted(groups.items()):
        train = [r for k, g in groups.items() if k != kind for r in g]
        scale = sum(r['actual'] for r in train) / sum(r['pred'] for r in train)
        folds[kind] = {'n': len(held), 'training_scale': scale}
        calibrated.extend((r['pred'] * scale, r['actual']) for r in held)
    def metrics(pairs):
        return {'under': sum(p < a for p, a in pairs),
                'within_factor_two': sum(.5 <= p/a <= 2 for p, a in pairs),
                'wape': sum(abs(p-a) for p, a in pairs) / total_actual,
                'predicted_to_actual': sum(p for p, _ in pairs) / total_actual}
    return {'model': model, 'n': len(rows), 'families': len(groups),
            'in_sample_scale': total_actual / total_pred,
            'prediction_to_task_output_ratio': sum(r['pred_call_out'] for r in rows) / total_actual,
            'raw': metrics([(r['pred'], r['actual']) for r in rows]),
            'held_out': metrics(calibrated), 'folds': folds}
