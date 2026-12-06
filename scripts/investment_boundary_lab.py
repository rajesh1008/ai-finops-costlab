#!/usr/bin/env python3
"""Synthetic Chapter 3 comparison; no live invoices or API calls."""
from costlab.appraisal import npv, irr, payback_month, project_flows
from costlab.investment_boundary import cash_flows, break_even_gross_benefit


def main():
    build, fixed, volume, rate = 240_000, 32_000, 6_598, .10
    ramp = [.4, .7] + [1.] * 34
    print('Synthetic; all inputs assumed; fixed-cost variant versus legacy net ramp')
    print('ticket  legacy NPV  fixed NPV  fixed IRR  payback  discounted payback')
    for price in (6, 8.5, 11):
        gross = volume * price
        legacy = project_flows(build, gross - fixed, 36)
        flows = cash_flows(build, gross, fixed, 0, ramp)
        i = irr(flows)
        print(f'{price:5.2f} {npv(rate, legacy):11,.0f} {npv(rate, flows):10,.0f} '
              f'{i:10.2%} {str(payback_month(flows)):>8} {str(payback_month(flows, rate)):>18}')
    b = break_even_gross_benefit(build, fixed, 0, ramp, rate)
    print(f'Break-even gross monthly benefit: ${b:,.2f}; per ticket ${b/volume:.4f}; '
          f'fraction of full $8.50 opportunity: {b/(volume*8.5):.4%}')
    f = cash_flows(build, volume*8.5, fixed, 0, ramp, realised_fraction=.6)
    print(f'60% realised share from launch: NPV ${npv(rate, f):,.2f}')

if __name__ == '__main__':
    main()
