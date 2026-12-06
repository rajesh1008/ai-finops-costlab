import pytest
from costlab.protocols import *


def test_definitions_and_overhead():
    p = P()
    d = definition_tokens([(18, 300), (25, 300), (12, 300), (9, 300)])
    assert d == 19_200
    assert run_overhead(p, 8, d) == pytest.approx(0.1536)
    assert run_overhead(p, 8, d, cached=True) == pytest.approx((19_200 + 7 * 1_920) / 1e6)
    assert deferred_overhead(p, 8, 1_200, 900, 1) < run_overhead(p, 8, d, cached=True)


def test_one_step_run_gains_nothing_from_cache():
    p = P()
    assert run_overhead(p, 1, 5000, cached=True) == run_overhead(p, 1, 5000)


def test_delegation_visibility():
    p = P()
    a = delegation(p, 800, 0.04)
    assert a["total"] == pytest.approx(0.044) and not a["visible_as_tokens"]
    b = delegation(p, 800, None, 9000, 700)
    assert b["remote"] == pytest.approx(0.0125) and b["visible_as_tokens"]
