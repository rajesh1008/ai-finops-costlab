#!/usr/bin/env python3
"""Chapter 17: expected cost c/(1-b), the tail, caps and a stopping rule. Exact arithmetic plus a seeded
simulation (20,000 runs). Step cost $0.0011 is ASSUMED (about the mean cost of an early step in the Chapter 17
dependent-lookup lab); all other inputs are ASSUMED and labelled in the text."""
from costlab.branching import *

C = 0.0011
print("== expected nodes and cost, same mean for both shapes")
for b in (0.5, 0.8, 0.9, 0.95):
    print(f"b={b:.2f}: E[T]={expected_nodes(b):6.1f}  E[cost]=${expected_cost(C, b):.4f}  "
          f"sd sequential={(b / (1 - b) ** 2) ** 0.5:6.1f}  "
          f"sd fan-out={variance_nodes(b, b) ** 0.5:6.1f}")

print("\n== b = 0.8: tails (exact)")
for name, pmf in (("sequential", geometric_pmf), ("fan-out", borel_pmf)):
    med, p90, p99 = (quantile(pmf, 0.8, q) for q in (0.5, 0.9, 0.99))
    print(f"{name:10s}: median {med:3d}, p90 {p90:3d}, p99 {p99:3d}; P(T>16)={tail(pmf, 0.8, 16):.4f}; "
          f"spend in runs over 16 nodes {spend_share_above(pmf, 0.8, 16):.1%}")

print("\n== b = 0.8: what a cap at 16 nodes does (exact)")
for name, pmf in (("sequential", geometric_pmf), ("fan-out", borel_pmf)):
    e = capped_expected_nodes(pmf, 0.8, 16)
    print(f"{name:10s}: E[min(T,16)]={e:.2f} of {expected_nodes(0.8):.2f}; runs that would have passed 16 {tail(pmf, 0.8, 16):.1%}; saving {1-e/expected_nodes(0.8):.1%}")

print("\n== simulation check, 20,000 runs each, seed 17")
for shape in ("sequential", "fanout"):
    r = simulate(0.8, C, 20000, shape)
    n = sorted(x for x, _ in r)
    mean = sum(n) / len(n)
    print(f"{shape:10s}: mean nodes {mean:.2f}, median {n[len(n)//2]}, p99 {n[int(0.99*len(n))]}, max {n[-1]}")

print("\n== a small change in b near 1 (fan-out, exact)")
for b in (0.85, 0.90, 0.95):
    print(f"b={b:.2f}: mean {expected_nodes(b):5.1f}, p99 {quantile(borel_pmf, b, 0.99):5d}")

print("\n== stopping rule (ASSUMED value of a finished task $0.05; hazards fall as a run wanders)")
haz = [0.30, 0.25, 0.20, 0.15, 0.10, 0.08, 0.06, 0.05, 0.04, 0.03, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02]
k = stopping_step(haz, 0.05, C)
for steps in (4, k, 16):
    v = run_value(haz, 0.05, C, steps)
    print(f"stop after {steps:2d}: cost ${v['cost']:.5f}, success {v['success']:.3f}, net ${v['net']:.5f}")
print(f"myopic rule allows {k} steps")
