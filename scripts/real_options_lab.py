#!/usr/bin/env python3
"""Chapter 20: the value of waiting before a commitment, and of a portability layer. ASSUMED parameters,
Fieldstone's $3.0 million a year of AI spend from Chapter 20 ($250,000 a month at list)."""
from costlab.realoptions import usage_paths, wait_option, switch_option

def main():
    print("12-month commitment at 20% off list; usage volatility 25% a year; a migration decided in month 3")
    print("that cuts usage to 40% if it goes ahead. PV of saving against list, discounted at 10% a year.")
    print(f"{'p(migrate)':>10}{'wait':>5}{'C now':>10}{'PV now':>10}{'PV wait':>10}{'value':>10}")
    for q in (0.0, 0.3, 0.5):
        for w in (1, 3):
            P = usage_paths(250_000, 0.25, 16, jump_month=3, jump_prob=q, jump_factor=0.4)
            c, now, wait, val = wait_option(P, 0.20, 12, w)
            print(f"{q:>10.1f}{w:>5}{c:>10,.0f}{now:>10,.0f}{wait:>10,.0f}{val:>10,.0f}")
    print("\nportability: right to move $250,000 a month to a rival at any month over 24 months, switch cost")
    print("$400,000, rival price relative to ours starting at parity (1.0)")
    print(f"{'volatility':>10}{'option value':>14}{'switch now':>12}")
    for vol in (0.10, 0.25, 0.34, 0.40):
        opt, static = switch_option(250_000, 1.0, vol, 24, 400_000)
        print(f"{vol:>10.2f}{opt:>14,.0f}{static:>12,.0f}")

if __name__ == "__main__": main()
