"""Chapter 2 synthetic tariff contract and precision audit (no API calls)."""
from decimal import Decimal as D
from costlab.tariff_audit import tier_cost, TierPolicy, rounding_bridge

for prompt in (200_000, 200_001, 200_500):
    print(prompt, *(str(tier_cost(prompt, 600, 200_000, policy=p)) for p in TierPolicy))
print('inclusive whole request at boundary:', tier_cost(200_000, 600, 200_000, policy=TierPolicy.WHOLE_REQUEST, inclusive=True))
print('event, aggregate, aggregate minus event:', *rounding_bridge(D('0.003407'), 6_000_000))
