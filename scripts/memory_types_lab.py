#!/usr/bin/env python3
"""Chapter 13: token cost a user-month of four kinds of agent memory, on the memory lab's administrator
(8 sessions of 8 turns a month). Placeholder prices; item sizes and growth ASSUMED."""
from costlab.kgraph import memory_type_month

def main():
    print(f"{'kind':<12}{'month 1':>9}{'month 12':>10}{'2,000 users, month 12':>24}")
    for kind in ("episodic", "semantic", "graph"):
        a = memory_type_month(kind, items=8)
        b = memory_type_month(kind, items=96)
        print(f"{kind:<12}{a:>9.4f}{b:>10.4f}{b * 2000:>24,.0f}")
    a = memory_type_month("procedural", procedural_tokens=150 * 8)
    b = memory_type_month("procedural", procedural_tokens=150 * 8 * 12)
    print(f"{'procedural':<12}{a:>9.4f}{b:>10.4f}{b * 2000:>24,.0f}")
    b2 = memory_type_month("procedural", procedural_tokens=150 * 8 * 12, cache_read=1.0)
    print(f"procedural, month 12, cache missed on every turn: {b2:.4f} a user, {b2 * 2000:,.0f} for 2,000")

if __name__ == "__main__": main()
