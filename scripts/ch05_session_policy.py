"""Offline scenario and replay of archived parsed usage/grade records."""
import json
from pathlib import Path
from collections import Counter
from costlab.session_policy import context_cost,review_policy
ROOT=Path(__file__).resolve().parents[1]
result={}
result['context']=[dict(steps=n,**context_cost(n,613,300,80,cache=True)) for n in (1,2,4,8,20,50,163)]
a=review_policy('.01058','1.50',1,'.04'); b=review_policy('.01472','1.50','.2','.04')
result['review']={'A':a,'B_forced':b,'B_resample':review_policy('.01472','1.50','.2','.04',forced_recheck=False),'break_even_leakage':(a['cost']-b['cost'])/b['leakage']}
for name in ('session-replay-lab','fold-summary-lab','fold-rules-lab'):
    rows=[json.loads(x) for x in (ROOT/'runs'/f'{name}-2026-11-13.jsonl').read_text().splitlines() if x.strip()]
    out={}
    for mode in ('plain','folded'):
        arm=[r for r in rows if r['mode']==mode]; calls=[c for r in arm for c in r.get('rows',r.get('turns',[]))]; n=len(arm)
        assert len({r['session'] for r in arm})==n
        i=sum(c['in'] for c in calls); o=sum(c['out'] for c in calls)
        out[mode]=dict(sessions=n,calls=len(calls),input=i,output=o,mean_cost=(i+5*o)/1e6/n,stops=dict(Counter(c['stop'] for c in calls)),recorded_scores=sum(r.get('correct',r.get('recalled',0)) for r in arm) if name!='session-replay-lab' else None)
    result[name]=out
print(json.dumps(result,default=str,indent=2))
