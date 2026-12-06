"""Chapter 18: budget reservations that many workers share.

`budgets.Authority` (Chapter 18) is single-process and says so. This module shows what goes wrong when several
workers check a shared budget at once, and three ways to stop it:

1. NaiveBudget: check, call, then record. Correct alone; overspends when checks interleave.
2. LockedLedger: all-or-nothing reservation across scopes under one lock, scopes taken in a fixed order,
   with leases so that a crashed worker's hold expires instead of freezing the budget.
3. CasStore + reserve_cas: optimistic concurrency against a versioned key-value store (the shape of a
   compare-and-set in a shared database), with the retries that contention costs.

The interleaving demonstration is deterministic (a schedule, not thread timing). The thread test is a stress
test that asserts an invariant; it does not measure a production store.
"""
from __future__ import annotations
import threading
from dataclasses import dataclass, field


class Refused(Exception):
    pass


# ---------------------------------------------------------------- 1. the race, made deterministic
@dataclass
class NaiveBudget:
    limit: float
    spent: float = 0.0

    def check(self, estimate: float) -> bool:
        return self.spent + estimate <= self.limit + 1e-12

    def record(self, actual: float) -> None:
        self.spent += actual


def interleave_naive(limit: float, workers: int, estimate: float, actual: float) -> dict:
    """Every worker checks before any worker records: the worst interleaving for check-then-record."""
    b = NaiveBudget(limit)
    passed = [w for w in range(workers) if b.check(estimate)]
    for _ in passed:
        b.record(actual)
    return {"admitted": len(passed), "spent": b.spent, "overspend": max(0.0, b.spent - limit)}


def sequential_naive(limit: float, workers: int, estimate: float, actual: float) -> dict:
    b = NaiveBudget(limit)
    admitted = 0
    for _ in range(workers):
        if b.check(estimate):
            b.record(actual)
            admitted += 1
    return {"admitted": admitted, "spent": b.spent, "overspend": max(0.0, b.spent - limit)}


# ---------------------------------------------------------------- 2. atomic reservation with leases
@dataclass
class Hold:
    hold_id: int
    scopes: tuple
    amount: float
    expires: float


@dataclass
class LockedLedger:
    limits: dict
    clock: callable = None
    lease_s: float = 120.0
    spent: dict = field(default_factory=dict)
    held: dict = field(default_factory=dict)
    holds: dict = field(default_factory=dict)
    overruns: float = 0.0
    expired: int = 0

    def __post_init__(self):
        self._lock = threading.Lock()
        self._next = 0
        self.clock = self.clock or (lambda: 0.0)
        for s in self.limits:
            self.spent.setdefault(s, 0.0)
            self.held.setdefault(s, 0.0)

    def _expire(self, now):
        for hid in [h for h, v in self.holds.items() if v.expires <= now]:
            v = self.holds.pop(hid)
            for s in v.scopes:
                self.held[s] -= v.amount
            self.expired += 1

    def left(self, scope):
        return self.limits[scope] - self.spent[scope] - self.held[scope]

    def reserve(self, scopes, amount) -> Hold:
        scopes = tuple(sorted(scopes))          # fixed order: the habit that prevents deadlock once locks are per scope
        with self._lock:
            now = self.clock()
            self._expire(now)
            for s in scopes:
                if self.left(s) < amount - 1e-12:
                    raise Refused(s)
            for s in scopes:
                self.held[s] += amount
            self._next += 1
            h = Hold(self._next, scopes, amount, now + self.lease_s)
            self.holds[h.hold_id] = h
            return h

    def commit(self, hold: Hold, actual: float) -> None:
        with self._lock:
            if self.holds.pop(hold.hold_id, None) is None:
                # the lease expired before the call came back: the spend is real and must still be recorded
                for s in hold.scopes:
                    self.spent[s] += actual
                self.overruns += actual
                return
            for s in hold.scopes:
                self.held[s] -= hold.amount
                self.spent[s] += actual
            self.overruns += max(0.0, actual - hold.amount)

    def release(self, hold: Hold) -> None:
        with self._lock:
            if self.holds.pop(hold.hold_id, None) is not None:
                for s in hold.scopes:
                    self.held[s] -= hold.amount


# ---------------------------------------------------------------- 3. compare-and-set against a versioned store
class CasStore:
    """A tiny versioned key-value store: get returns (value, version); cas writes only if the version matches."""

    def __init__(self, values: dict):
        self._v = {k: (float(v), 0) for k, v in values.items()}
        self._lock = threading.Lock()

    def get(self, k):
        with self._lock:
            return self._v[k]

    def cas(self, updates: dict, expected: dict) -> bool:
        with self._lock:
            if any(self._v[k][1] != expected[k] for k in updates):
                return False
            for k, val in updates.items():
                self._v[k] = (val, self._v[k][1] + 1)
            return True


def reserve_cas(store: CasStore, remaining_keys, amount, max_tries=1000, think_s: float = 0.0) -> int:
    """Subtract `amount` from every remaining-budget key in one conditional write. Returns attempts used;
    raises Refused when any key cannot cover the amount."""
    for attempt in range(1, max_tries + 1):
        snap = {k: store.get(k) for k in remaining_keys}
        if any(v < amount - 1e-12 for v, _ in snap.values()):
            raise Refused(min(snap, key=lambda k: snap[k][0]))
        if think_s:
            import time
            time.sleep(think_s)             # the round trip between reading the store and writing to it
        if store.cas({k: v - amount for k, (v, _) in snap.items()}, {k: ver for k, (_, ver) in snap.items()}):
            return attempt
    raise RuntimeError("contention: gave up")
