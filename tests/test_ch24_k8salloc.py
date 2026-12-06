import pytest
from costlab.k8salloc import *

R = Rates(gpu_hour=6.0, cpu_hour=0.0, gb_hour=0.0)


def test_max_of_request_and_usage():
    p = Pod("a", 10, 1, 0.2, 0, 0, 0, 0)
    assert pod_cost(p, R)["gpu"] == pytest.approx(60)
    q = Pod("a", 10, 0.5, 0.8, 0, 0, 0, 0)
    assert pod_cost(q, R)["gpu"] == pytest.approx(48)


def test_allocation_plus_idle_equals_asset():
    pods = [Pod("a", 720, 1, 0.5, 0, 0, 0, 0), Pod("b", 360, 1, 0.9, 0, 0, 0, 0)]
    asset = 2 * 720 * 6.0
    for share in (False, True):
        out = allocate(pods, R, asset, share_idle=share)
        assert sum(out.values()) == pytest.approx(asset)


def test_time_slice_replicas_overcharge_when_ignored():
    pods = [Pod("n", 720, 1, 0.1, 0, 0, 0, 0, replica_of=4) for _ in range(3)]
    asset = 720 * 6.0
    good = allocate(pods, R, asset, share_idle=False)
    bad = allocate(pods, R, asset, share_idle=False, honour_replicas=False)
    assert good["__idle__"] == pytest.approx(asset / 4)
    assert bad["__idle__"] == pytest.approx(-2 * asset)
