"""Synthetic fixed-pool tagging examples; run from CostLab root."""
import json
from costlab.coverage_drift import project, equilibrium, minimum_cleanup

if __name__ == '__main__':
    out = {'evidence': 'synthetic fixed-pool scenario, not measured coverage',
           'no_cleanup': [str(x) for x in project('.08','.04',0,12)],
           'half_cleanup': [str(x) for x in project('.08','.04','.5',12)],
           'quarter_cleanup_equilibrium': str(equilibrium('.04','.25')),
           'minimum_cleanup_for_95pct': str(minimum_cleanup('.04','.95')),
           'half_cleanup_from_90pct': str(project('.1','.04','.5',1)[-1])}
    print(json.dumps(out, indent=2))
