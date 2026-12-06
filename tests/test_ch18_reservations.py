import threading, time
import pytest
from costlab.reservations import *


def test_interleaving_overspends_and_sequential_does_not():
    w = interleave_naive(1.20, 40, 0.12, 0.09)
    s = sequential_naive(1.20, 40, 0.12, 0.09)
    assert w["admitted"] == 40 and w["overspend"] == pytest.approx(2.40)
    assert s["admitted"] == 13 and s["overspend"] == 0


def test_all_or_nothing_across_scopes():
    led = LockedLedger({"team": 1.0, "org": 0.10})
    with pytest.raises(Refused):
        led.reserve(["team", "org"], 0.12)
    assert led.held == {"team": 0.0, "org": 0.0}     # nothing left behind at the scope that had room


def test_release_and_overrun_accounting():
    led = LockedLedger({"t": 1.0})
    h = led.reserve(["t"], 0.2); led.release(h)
    assert led.left("t") == pytest.approx(1.0)
    h = led.reserve(["t"], 0.2); led.commit(h, 0.25)
    assert led.spent["t"] == pytest.approx(0.25) and led.overruns == pytest.approx(0.05)


def test_lease_expiry_frees_budget_and_late_commit_still_counts():
    t = [0.0]
    led = LockedLedger({"t": 0.24}, clock=lambda: t[0], lease_s=10)
    h1 = led.reserve(["t"], 0.12); led.reserve(["t"], 0.12)
    with pytest.raises(Refused):
        led.reserve(["t"], 0.12)
    t[0] = 11
    led.reserve(["t"], 0.12)
    assert led.expired == 2
    led.commit(h1, 0.09)
    assert led.spent["t"] == pytest.approx(0.09) and led.overruns == pytest.approx(0.09)


def test_locked_ledger_never_exceeds_limit_under_threads():
    led = LockedLedger({"t": 5.0, "org": 100.0})
    def worker():
        for _ in range(30):
            try:
                h = led.reserve(["t", "org"], 0.12); time.sleep(0.0002); led.commit(h, 0.09)
            except Refused:
                pass
    ts = [threading.Thread(target=worker) for _ in range(16)]
    [x.start() for x in ts]; [x.join() for x in ts]
    assert led.spent["t"] <= 5.0 + 1e-9
    assert led.spent["t"] == pytest.approx(led.spent["org"])


def test_cas_never_goes_negative_under_contention():
    store = CasStore({"team": 3.0, "org": 50.0}); granted = []; lk = threading.Lock()
    def worker():
        for _ in range(10):
            try:
                a = reserve_cas(store, ["team", "org"], 0.12, think_s=0.0002)
                with lk: granted.append(a)
            except Refused:
                pass
    ts = [threading.Thread(target=worker) for _ in range(8)]
    [x.start() for x in ts]; [x.join() for x in ts]
    assert len(granted) == 25
    assert store.get("team")[0] == pytest.approx(0.0, abs=1e-9)
    assert store.get("org")[0] == pytest.approx(50.0 - 25 * 0.12)
