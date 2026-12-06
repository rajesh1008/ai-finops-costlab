"""Chapter 14: where inference runs. A global API, an in-region API, a self-hosted endpoint in a sovereign
cloud, the same endpoint with confidential computing on, and a model on the employee's own device.
Every price, premium and overhead is ASSUMED and passed in; the overhead default is the order reported in
the Hopper TEE benchmark (Zhu et al., arXiv:2409.03992)."""
import math


def api_month(requests, tin, tout, price_in=1.0, price_out=5.0, premium=0.0):
    return requests * (tin * price_in + tout * price_out) / 1e6 * (1 + premium)


def selfhost_month(requests, device_s, gpu_hour, premium=0.0, min_devices=2, target_busy=0.5,
                   tee_overhead=0.0, fixed=0.0):
    """Devices sized to keep busy time at target_busy, never below min_devices (redundancy), run all month.
    tee_overhead stretches device time per request; fixed covers attestation and operations a month."""
    busy_s = requests * device_s * (1 + tee_overhead)
    devices = max(min_devices, math.ceil(busy_s / (730 * 3600 * target_busy)))
    return devices * gpu_hour * (1 + premium) * 730 + fixed, devices


def edge_month(users, device_uplift, life_months, requests, fallback, tin, tout, mgmt=0.0, **api):
    """On-device model: the hardware uplift amortised, plus the share that falls back to a cloud API."""
    return users * device_uplift / life_months + api_month(requests * fallback, tin, tout, **api) + mgmt


def breakeven(f_a, f_b, lo=1_000, hi=1_000_000_000):
    """Smallest monthly request volume at which option b is no dearer than option a (both increasing)."""
    if f_b(hi) > f_a(hi):
        return None
    while hi - lo > max(1, lo // 100):
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if f_b(mid) > f_a(mid) else (lo, mid)
    return hi
