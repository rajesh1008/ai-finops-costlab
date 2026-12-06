from decimal import Decimal as D
import json
from costlab.workflow_decisions import CapScenario, wake_comparison


def main():
    base = {'baseline_cost': D('125'), 'baseline_successes': D('8700.8')}
    cap12 = dict(affected_cost=D('44.4'), affected_successes=D('105.6'), affected_count=320, prefix_cost=D('.035'))
    cap20 = dict(affected_cost=D('30'), affected_successes=D('7.2'), affected_count=80, prefix_cost=D('.06'))
    report = {'cap12': CapScenario(**base, **cap12).evaluate(),
              'cap20': CapScenario(**base, **cap20).evaluate(),
              'cap12_handoff': CapScenario(**base, **cap12, recovery_fraction=D('.5'), recovery_cost_per_affected=D('.02')).evaluate(),
              'workflow_base': wake_comparison(288, 3, 0, '.0125', '.0045', '.0001'),
              'workflow_stress': wake_comparison(288, 3, 3, '.0125', '.0045', '.0001', '.10')}
    print(json.dumps(report, default=str, indent=2))

if __name__ == '__main__':
    main()
