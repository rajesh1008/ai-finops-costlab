"""Synthetic C3 late-outcome demonstration. No API, no invoice claim."""
from dataclasses import asdict
from decimal import Decimal
import json
from costlab.cohort_ledger import Verdict, as_of

ids = [str(i) for i in range(100)]
rows = ([Verdict(str(i), 7, 1, 'verified') for i in range(60)]
        + [Verdict(str(i), 7, 1, 'failed') for i in range(60, 80)]
        + [Verdict(str(i), 14, 1, 'verified') for i in range(80, 95)]
        + [Verdict(str(i), 14, 1, 'failed') for i in range(95, 100)]
        + [Verdict(str(i), 18, 2, 'failed') for i in range(5)])
print(json.dumps({'kind': 'synthetic', 'fixed_cost_usd': '3000',
                  'views': {str(d): asdict(as_of(ids, rows, cutoff=d, total_cost=Decimal('3000')))
                            for d in (7, 14, 18)}}, default=str, indent=2))
