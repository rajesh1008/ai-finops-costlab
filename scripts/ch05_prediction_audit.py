#!/usr/bin/env python3
"""Replay archived parsed estimates and raw final rule answers; no API calls."""
import json
from pathlib import Path
from collections import defaultdict
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from costlab.prediction_audit import audit_estimates
from fold_rules_lab import grade, questions
from session_percentiles_demo import sessions, pct


def replay():
    groups = defaultdict(list)
    for line in (ROOT/'runs/self-predict-lab-2026-11-12.jsonl').read_text().splitlines():
        row = json.loads(line)
        groups[row['model']].append(row)
    grades = defaultdict(list)
    for line in (ROOT/'runs/fold-rules-lab-2026-11-13.jsonl').read_text().splitlines():
        r = json.loads(line)
        gold = [g for _, g in questions(r['session'])]
        actual = grade(r['final'], gold)
        if actual != r['per_question'] or sum(actual) != r['correct']:
            raise ValueError('archived grade differs from replay')
        grades[r['mode']].append(actual)
    v = sessions()
    caps = {}
    for q in (.9, .99):
        c = pct(v, q)
        caps[str(q)] = {'threshold': c, 'above': sum(x>c for x in v), 'mechanical_truncation': sum(max(x-c,0) for x in v)}
    return {'evidence': 'archived parsed output-token estimates; archived raw final answers under original grader; synthetic distribution',
            'prediction': [audit_estimates(g) for _, g in sorted(groups.items())],
            'rule_grades': {k: {'sessions': len(g), 'correct': sum(sum(a) for a in g), 'questions': sum(len(a) for a in g)} for k,g in sorted(grades.items())},
            'caps': caps}

if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
