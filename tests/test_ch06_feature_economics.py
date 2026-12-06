from dataclasses import replace
from decimal import Decimal as D
import pytest
from costlab.feature_economics import (
    FeatureVersion, historical_value, fieldstone_plans,
    fallback_breakeven, backfill_cost,
)

def test_direct_line_items():
    hourly = fieldstone_plans()["hourly"]
    assert hourly.infrastructure() == {
        "reads": D("9"), "writes": D("72"), "transform": D("155.52"),
        "online": D("12"), "offline": D("46"), "service": D("90"),
        "transfer": D("0"),
    }

@pytest.mark.parametrize("name,direct,fallback,total", [
    ("daily", "202", "2880", "3082"),
    ("hourly", "384.52", "600", "984.52"),
    ("stream", "1553", "120", "1673"),
    ("two regions", "568.12", "600", "1168.12"),
])
def test_scenarios(name, direct, fallback, total):
    p = fieldstone_plans()[name]
    assert (p.direct(), p.fallback(), p.economic_total()) == tuple(map(D, (direct, fallback, total)))

def test_break_even():
    p = fieldstone_plans()
    assert fallback_breakeven(p["daily"], p["hourly"]) == D("182.52") / D("1140000")
    assert fallback_breakeven(p["hourly"], p["stream"]) == D("1168.48") / D("240000")
    assert fallback_breakeven(p["hourly"], p["daily"]) is None

def test_unlike_demand_is_rejected():
    p = fieldstone_plans()["hourly"]
    with pytest.raises(ValueError):
        fallback_breakeven(p, replace(p, requests=p.requests + 1))

@pytest.mark.parametrize("kwargs", [{"stale_share": D("1.1")}, {"regions": 0},
                                     {"replicated_gb": D("1")}, {"transform_hours": D("-1")},
                                     {"fallback_usd": D("NaN")}])
def test_invalid_plan(kwargs):
    with pytest.raises(ValueError):
        replace(fieldstone_plans()["hourly"], **kwargs)

def test_no_lookahead_or_delayed_event_leakage():
    rows = [FeatureVersion("a", 10, 11, "old"),
            FeatureVersion("a", 18, 23, "late"),
            FeatureVersion("a", 21, 21, "future"),
            FeatureVersion("b", 19, 19, "wrong entity")]
    assert historical_value(rows, "a", 20, 10) == "old"
    assert historical_value(rows, "a", 20, 9) is None
    assert historical_value(rows, "b", 20, 9) == "wrong entity"

def test_conflicting_versions_are_rejected():
    rows = [FeatureVersion("a", 10, 11, "old"),
            FeatureVersion("a", 10, 11, "conflict")]
    with pytest.raises(ValueError):
        historical_value(rows, "a", 20, 10)

def test_backfill_cost_and_negative_input():
    assert backfill_cost("2.8", "6.25", 28, "1.8", 20_000_000, "0.5", 5) == D("82.90")
    with pytest.raises(ValueError):
        backfill_cost(-1, "6.25", 28, "1.8", 20_000_000, "0.5", 5)
