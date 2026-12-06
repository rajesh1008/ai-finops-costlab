#!/usr/bin/env python3
"""Chapter 12: KV-cache reuse on the October GPU endpoint (8B model, 80 GB device, $22.22 an hour, from
Chapter 14). Tenant mix, prompt layout, volumes and the offload bandwidth are ASSUMED."""
from costlab.gpusizing import Accelerator, ModelShape, kv_bytes_per_token
from costlab.kvreuse import zipf_shares, prefix_slots, hit_rate, affinity_imbalance, request_seconds, usd_per_request

ACC = Accelerator("80 GB accelerator", 80, 3350, 989)
M8B = ModelShape("8B open-weight", 8.03e9, 32, 8, 128)
HOURLY, UTIL, VOL, R = 16000 / 720, 0.60, 12_000_000, 4
SH, TEN, Q, OUT = 2000, 6000, 500, 300          # shared prompt, tenant handbook, question, answer
P = SH + TEN + Q

def main():
    shares = zipf_shares(2400, 1.0)
    g = prefix_slots(ACC, M8B, TEN, 32, P + OUT)
    gi = prefix_slots(ACC, M8B, SH + TEN, 32, P + OUT)
    cpu = int(500e9 // (TEN * kv_bytes_per_token(M8B)))
    print(f"handbook KV {TEN * kv_bytes_per_token(M8B) / 1e9:.2f} GB; per device: {g} handbooks on the GPU "
          f"({gi} if isolated), {cpu} in 500 GB of host memory")
    h1, h4 = hit_rate(shares, g), hit_rate(shares, R * g)
    hi1, hi4 = hit_rate(shares, gi), hit_rate(shares, R * gi)
    cpui = int(500e9 // ((SH + TEN) * kv_bytes_per_token(M8B)))
    t4 = hit_rate(shares, R * (g + cpu)) - h4
    ti4 = hit_rate(shares, R * (gi + cpui)) - hi4
    imb = affinity_imbalance(shares, R)
    rows = [
        ("no prefix cache", [(1, 0, 0)]),
        ("shared prompt only", [(1, SH, 0)]),
        ("+ handbooks, round-robin", [(h1, SH + TEN, 0), (1 - h1, SH, 0)]),
        ("+ tenant affinity", [(h4, SH + TEN, 0), (1 - h4, SH, 0)]),
        ("+ host-memory tier", [(h4, SH + TEN, 0), (t4, SH + TEN, TEN), (1 - h4 - t4, SH, 0)]),
        ("isolated, affinity, tier", [(hi4, SH + TEN, 0), (ti4, SH + TEN, SH + TEN), (1 - hi4 - ti4, 0, 0)]),
        ("isolated, round-robin", [(hi1, SH + TEN, 0), (1 - hi1, 0, 0)]),
    ]
    print(f"{'layout':<26}{'GPU hit':>8}{'dev-s':>7}{'$/req':>8}{'$/month':>9}{'busiest':>9}")
    for name, tiers in rows:
        s = request_seconds(ACC, M8B, P, OUT, 32, 0.40, 0.50, tiers)
        u = usd_per_request(s, HOURLY, UTIL)
        hit = sum(p for p, c, cp in tiers if c >= SH + TEN and cp == 0)
        f = imb if ("affinity" in name or "tier" in name) else 1.0
        print(f"{name:<26}{hit:>8.2f}{s:>7.3f}{u:>8.4f}{u * VOL:>9,.0f}{u * VOL * f:>9,.0f}")
    print(f"busiest replica under affinity: {imb:.2f} x the mean; host tier serves {t4:.2f} ({ti4:.2f} isolated)")

if __name__ == "__main__": main()
