#!/usr/bin/env python3
"""Chapter 18: many workers, one budget. Deterministic interleaving plus a thread stress run.
ASSUMED: team budget $50.00 for the day with $48.80 already spent; 40 workers each about to make a call with a
worst-case estimate of $0.12 and an actual of $0.09 (the Fieldstone support agent at placeholder prices)."""
import threading, time
from costlab.reservations import *

LIMIT, SPENT, N, EST, ACT = 50.00, 48.80, 40, 0.12, 0.09
room = LIMIT - SPENT
print(f"== room left ${room:.2f}; {N} workers; estimate ${EST}, actual ${ACT}")
s = sequential_naive(room, N, EST, ACT)
print(f"one at a time, check-then-record: admitted {s['admitted']}, spent ${s['spent']:.2f}, over by ${s['overspend']:.2f}")
w = interleave_naive(room, N, EST, ACT)
print(f"all check before any record:      admitted {w['admitted']}, spent ${w['spent']:.2f}, over by ${w['overspend']:.2f}")

led = LockedLedger({"team:support": room, "org": 10_000.0})
ok = 0
for _ in range(N):
    try:
        h = led.reserve(["team:support", "org"], EST); led.commit(h, ACT); ok += 1
    except Refused:
        pass
print(f"atomic reservation:               admitted {ok}, spent ${led.spent['team:support']:.2f}, over by ${max(0, led.spent['team:support']-room):.2f}")

print("\n== leases: a worker that dies holding $0.12 (lease 120 s)")
t = [0.0]
led2 = LockedLedger({"team:support": 0.24}, clock=lambda: t[0], lease_s=120)
h1 = led2.reserve(["team:support"], EST); led2.reserve(["team:support"], EST)
try:
    led2.reserve(["team:support"], EST)
except Refused:
    print("t=0 s: third call refused, $0.24 held by two workers")
t[0] = 121.0
h3 = led2.reserve(["team:support"], EST)
print(f"t=121 s: both holds expired ({led2.expired}), new call admitted; left ${led2.left('team:support'):.2f}")
led2.commit(h1, ACT)
print(f"the first worker returns late and commits ${ACT}: recorded as spend outside a hold, overruns ${led2.overruns:.2f}")

print("\n== thread stress: 32 threads x 25 calls against $20.00, sleep between check and record")
def stress(kind):
    room = 20.0
    if kind == "naive":
        b = NaiveBudget(room); lock = threading.Lock()
        def worker():
            for _ in range(25):
                if b.check(EST):
                    time.sleep(0.0005)
                    with lock: b.record(ACT)
        spent = lambda: b.spent
    elif kind == "locked":
        led = LockedLedger({"t": room})
        def worker():
            for _ in range(25):
                try:
                    h = led.reserve(["t"], EST); time.sleep(0.0005); led.commit(h, ACT)
                except Refused:
                    pass
        spent = lambda: led.spent["t"]
    ts = [threading.Thread(target=worker) for _ in range(32)]
    [x.start() for x in ts]; [x.join() for x in ts]
    return spent()
for kind in ("naive", "locked"):
    sp = stress(kind)
    print(f"{kind:7s}: spent ${sp:.2f} of $20.00")

print("\n== compare-and-set: 16 threads x 20 reservations of $0.12 on two keys, 0.5 ms between read and write")
store = CasStore({"team": 30.0, "org": 1000.0}); tries = []; refused = [0]; lk = threading.Lock()
def cas_worker():
    for _ in range(20):
        try:
            a = reserve_cas(store, ["team", "org"], EST, think_s=0.0005)
            with lk: tries.append(a)
        except Refused:
            with lk: refused[0] += 1
ts = [threading.Thread(target=cas_worker) for _ in range(16)]
[x.start() for x in ts]; [x.join() for x in ts]
print(f"granted {len(tries)}, refused {refused[0]}, team left ${abs(round(store.get('team')[0], 6)):.2f}, never negative: {store.get('team')[0] >= -1e-9}")
print(f"attempts per grant: mean {sum(tries)/len(tries):.2f}, max {max(tries)} (varies run to run with thread timing)")
