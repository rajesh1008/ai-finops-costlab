"""Chapter 3 synthetic sensitivity, never a fitted Fieldstone loss forecast."""
import json
from dataclasses import asdict
from costlab.incident_reserve import incident_reserve, rate_interval


def main():
    rate = 1 / 3
    return {"evidence_kind": "synthetic conditional scenario", "observed_in_story": {"count": 1, "months": 3},
            "rate_interval_95": rate_interval(1, 3),
            "uncapped": asdict(incident_reserve(rate, 31000)),
            "capped": asdict(incident_reserve(rate, 4000)),
            "stress_rate_two_per_month": asdict(incident_reserve(2, 4000)),
            "expected_monthly_loss_reduction_before_control_cost": rate * (31000 - 4000)}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
