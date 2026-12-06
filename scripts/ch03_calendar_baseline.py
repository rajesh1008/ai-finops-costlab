import json
from costlab.calendar_baseline import project
D={'weekday':22,'weekend':8}; O={'weekday':[6800]}
print(json.dumps({'provenance':'synthetic conditional scenarios, not confidence intervals','weighted':str(project(D,{**O,'weekend':[2100]})),'low':str(project(D,O,{'weekend':1500})),'high':str(project(D,O,{'weekend':3000}))},indent=2))
