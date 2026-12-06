from decimal import Decimal as D
from dataclasses import asdict
import json
from costlab.scoped_runs import Run,Attempt,summarize
s=('tenant-A','support','session-1')
runs=[Run(s,'root'),Run(s,'child','root')]
a=[Attempt(s,'root','a',D('.10')),Attempt(s,'child','b',D('.20'),True),Attempt(s,'child','c',None)]
roll,sessions=summarize(runs,a+[a[1]])
print(json.dumps({'synthetic':True,'deliveries':4,'root':asdict(roll[s,'root']),'session':asdict(sessions[s])},default=str,indent=2))
