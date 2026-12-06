import json
from costlab.dated_pool import allocate_period

if __name__ == '__main__':
    old = allocate_period(300000, [(31, {'support':61,'knowledge':27,'query':12})])
    dated = allocate_period(300000, [(19, {'support':1}), (12, {'support':40,'knowledge':35,'query':25})])
    print(json.dumps({'evidence':'synthetic uniform daily pool, assumed weights', 'month_wide_cents':old,'dated_cents':dated,'difference_cents':{k:dated[k]-old[k] for k in old},'as_was_change_pct':(56/110-1)*100,'restated_change_pct':(56/55-1)*100},indent=2))
