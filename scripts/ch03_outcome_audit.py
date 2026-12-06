"""Synthetic Chapter 3 sampling and contract decision lab; no APIs."""
from costlab.outcome_audit import Stratum, stratified_rate, wilson, adjusted_rate, credit_amount

lo, hi = wilson(164, 200)
print('synthetic deflection: conditional precision', 164/200, 'Wilson', lo, hi)
print('confirmed among claimed (estimated)', 3280, 'interval', 4000*lo, 4000*hi)
print('cost/confirmed', 9800/3280, 'interval', 9800/(4000*hi), 9800/(4000*lo))
strata = [Stratum(4000, 200, 164), Stratum(6000, 100, 5)]
p, se = stratified_rate(strata)
print('two-stratum overall estimate', p, 'design SE', se, 'estimated count', 10000*p)
print('naive pooled review rate', 169/300)
print('judge fixed-rate adjustment', adjusted_rate(.689, .95, .92))
print('judge sensitivity scenarios', adjusted_rate(.689,.97,.88), adjusted_rate(.689,.93,.96))
lo, hi = wilson(14,200)
print('dispute Wilson', lo, hi, 'full-credit interval', 5940*lo, 5940*hi)
for deductible in (0,.03):
    credit = credit_amount(6000,.99,.07,deductible)
    print('deductible',deductible,'credit',credit,'net cost/verified',(5940-credit)/5580)
print('completion cost per finished request (all finish)',2114/1000)
print('partial equivalent weight', 1-4/11, 'full-work equivalents',640+210*(1-4/11))
