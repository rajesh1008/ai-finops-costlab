import pytest
from costlab.incident_reserve import incident_reserve, rate_interval


def test_story():
    uncapped = incident_reserve(1/3, 31000)
    capped = incident_reserve(1/3, 4000)
    assert uncapped.expected_loss == pytest.approx(10333.333333)
    assert capped.expected_loss == pytest.approx(1333.333333)
    assert uncapped.quantile_count == capped.quantile_count == 1
    assert uncapped.quantile_loss == 31000
    assert capped.quantile_loss == 4000
    assert uncapped.probability_above_expected == pytest.approx(.283468689426)
    assert uncapped.expected_loss - capped.expected_loss == pytest.approx(9000)


def test_exact_rate_interval():
    assert rate_interval(1, 3) == pytest.approx((.008439269328, 1.857214463646))


def test_zero_count():
    lo, hi = rate_interval(0, 3)
    assert lo == 0 and hi > 0


def test_zero_rate():
    assert incident_reserve(0, 4000).quantile_loss == 0


def test_zero_severity():
    assert incident_reserve(2, 0).probability_above_expected == 0


def test_rate_stress():
    assert incident_reserve(2, 4000).quantile_loss == 20000


@pytest.mark.parametrize('rate,severity,confidence', [(-1, 4, .95), (1, -4, .95), (float('inf'), 4, .95), (1, 4, 1), (1, 4, 0)])
def test_invalid_reserve(rate, severity, confidence):
    with pytest.raises(ValueError):
        incident_reserve(rate, severity, confidence)


@pytest.mark.parametrize('count,exposure', [(-1, 3), (1.5, 3), (True, 3), (1, 0), (1, float('nan'))])
def test_invalid_rate_interval(count, exposure):
    with pytest.raises(ValueError):
        rate_interval(count, exposure)
