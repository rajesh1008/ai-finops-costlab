#!/usr/bin/env python3
"""Chapter 14: the October GPU endpoint sized from the bottom up. No API calls; arithmetic only.

Hardware: published datasheet figures for one 80 GB data-centre accelerator (80 GB, 3.35 TB/s, 989 dense BF16
TFLOP/s). Model: the published shape of an 8-billion-parameter open-weight model (32 layers, 8 KV heads, head
dimension 128). Price $22.22 an hour is the synthetic Fieldstone invoice rate ($16,000 for 720 hours).
Workload mix, achieved fraction, MFU, staffing and API placeholder prices are ASSUMED and labelled in the text.
"""
from costlab.gpusizing import *

ACC = Accelerator("80 GB accelerator", 80, 3350, 989)
M8B = ModelShape("8B open-weight", 8.03e9, 32, 8, 128)
HOURLY = 16000 / 720

print("== memory (BF16 weights, BF16 KV cache)")
print(f"weights {weight_bytes(M8B, 2)/GB:.2f} GB; KV per token {kv_bytes_per_token(M8B):,.0f} bytes")
for ctx in (2000, 4000, 8000, 32000):
    print(f"context {ctx:>6,}: up to {max_sequences(ACC, M8B, 2, ctx):>4} sequences fit (8-bit weights: {max_sequences(ACC, M8B, 1, ctx):>4})")

print("\n== decode roofline at mean context 2,750 tokens")
for b in (1, 8, 32, 64, 128):
    d = decode_tokens_per_sec(ACC, M8B, b, 2750)
    print(f"batch {b:>3}: step {d['step_s']*1000:6.2f} ms, {d['tokens_per_s']:>7,.0f} tokens/s, {d['bound']}-bound")

print("\n== one support-agent request: 2,500 input, 500 output tokens; batch 64; MFU 0.40; achieved 0.50 (ASSUMED)")
r = request_gpu_seconds(ACC, M8B, 2500, 500, 64, 0.40, 0.50)
print(f"prefill {r['prefill_s']:.4f} s, decode share {r['decode_s']:.4f} s, total {r['total_s']:.4f} s")
rc = request_gpu_seconds(ACC, M8B, 2500, 500, 64, 0.40, 0.50, cached_prefix_tokens=2000)
print(f"with 2,000 prefix tokens cached: prefill {rc['prefill_s']:.4f} s, total {rc['total_s']:.4f} s")
cap = monthly_capacity(r["total_s"])
print(f"capacity at full use, 720 h: {cap:,.0f} requests a month")

api = api_cost_per_request(2500, 500, 1.0, 5.0)
print(f"\n== cost per request; API placeholder $1/$5 per million: ${api:.5f}")
for u in (1.0, 0.5, 0.25, 0.125):
    print(f"utilisation {u:5.1%}: self-host ${cost_per_request(HOURLY, r['total_s'], u):.5f}")
print(f"break-even utilisation on the device alone: {cost_per_request(HOURLY, r['total_s'], 1.0)/api:.3f}")

print("\n== break-even volume with people in it (ASSUMED: quarter of an engineer $3,750, evals and monitoring $500 a month)")
fixed = 16000 + 3750 + 500
n = breakeven_volume(fixed, api)
print(f"fixed ${fixed:,.0f} a month; N* = {n:,.0f} requests a month = {n/cap:.1%} of capacity")
n_dev = breakeven_volume(16000, api)
print(f"device only: N* = {n_dev:,.0f} requests a month = {n_dev/cap:.1%} of capacity")
print(f"Ch2 case, endpoint busy 90 of 720 hours: at most {cap*90/720:,.0f} requests; API cost of that volume ${cap*90/720*api:,.0f}")

print("\n== training compute for the Chapter 14 fine-tune (ASSUMED 20,000 examples x 600 tokens x 3 epochs, MFU 0.35)")
D = 20000 * 600 * 3
for label, f in (("full fine-tune, 6ND", 6.0), ("adapter, about 4ND", 4.0)):
    fl = training_flops(M8B.params, D, f)
    h = training_device_hours(fl, ACC, 0.35)
    print(f"{label}: {fl:.2e} FLOPs, {h:.2f} device-hours, ${h*HOURLY:,.0f} at the endpoint rate")

print("\n== speculative decoding, expected tokens per target pass (draft length 4)")
for a in (0.0, 0.5, 0.7, 0.9):
    print(f"acceptance {a:.1f}: {speculative_tokens_per_pass(a, 4):.2f}")
