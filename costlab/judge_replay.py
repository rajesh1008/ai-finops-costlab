"""Replay recorded binary verdicts; abstentions are not negative labels."""
from collections import Counter


def replay(rows):
    counts = Counter()
    seen = set()
    truth = {}
    for r in rows:
        item, rep = r['item'], r['rep']
        if type(item) is not int or type(rep) is not int or item < 0 or rep < 0:
            raise ValueError('invalid item or repeat')
        key = item, rep
        if key in seen:
            raise ValueError('duplicate item/repeat')
        seen.add(key)
        good, verdict = r['good'], r['verdict']
        if type(good) is not bool or verdict not in ('CORRECT','INCORRECT','OTHER'):
            raise ValueError('invalid truth or verdict')
        if item in truth and truth[item] != good:
            raise ValueError('inconsistent item label')
        truth[item] = good
        expected = verdict != 'OTHER' and (verdict == 'CORRECT') == good
        if r['right'] is not expected:
            raise ValueError('stored correctness inconsistent with verdict')
        for field in ('in','out'):
            if type(r[field]) is not int or r[field] < 0:
                raise ValueError('invalid usage')
            counts[field] += r[field]
        counts['n'] += 1
        counts[{(True,'CORRECT'):'tp',(False,'CORRECT'):'fp',
                (True,'INCORRECT'):'fn',(False,'INCORRECT'):'tn',
                (True,'OTHER'):'abstain_positive',(False,'OTHER'):'abstain_negative'}[good,verdict]] += 1
    n = counts['n']
    if not n:
        raise ValueError('no records')
    decided = n-counts['abstain_positive']-counts['abstain_negative']
    correct = counts['tp']+counts['tn']
    return {**{k:counts[k] for k in ('n','tp','fp','tn','fn','abstain_positive','abstain_negative','in','out')},
            'unique_items':len(truth),'coverage':decided/n,
            'accuracy_all':correct/n,'accuracy_decided':correct/decided if decided else None}
