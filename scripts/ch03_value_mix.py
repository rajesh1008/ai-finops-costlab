"""Synthetic Fieldstone illustration: equal success rates, different incremental value."""
import json
from costlab.value_mix import Segment, evaluate, rate_bridge

def main():
    a = evaluate([Segment(5000,'.9','2','.8','.5'),Segment(5000,'.3','10','.8','.5')], 1000)
    b = evaluate([Segment(5000,'.6','2','.8','.5'),Segment(5000,'.6','10','.8','.5')], 1000)
    print(json.dumps({'provenance':'synthetic assumptions, not measured cash savings', 'policy_a':a,'policy_b':b,'bridge':rate_bridge('.62','.67','.71')}, default=str, indent=2))
if __name__ == '__main__': main()
