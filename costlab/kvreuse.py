"""Chapter 12: KV-cache reuse on a self-hosted endpoint. How many tenant prefixes fit beside the running batch,
what share of requests then skips prefill, what routing across replicas and an offload tier add, and what
per-tenant isolation costs. Arithmetic on the gpusizing roofline; every workload figure is ASSUMED."""
from __future__ import annotations
import math
import numpy as np
from costlab.gpusizing import Accelerator, ModelShape, kv_bytes_per_token, weight_bytes, request_gpu_seconds, GB


def zipf_shares(n: int, s: float = 1.0) -> np.ndarray:
    w = 1 / np.arange(1, n + 1) ** s
    return w / w.sum()


def prefix_slots(acc: Accelerator, m: ModelShape, prefix_tokens: int, batch: int, batch_ctx: int,
                 bytes_per_param: float = 2.0, reserve_frac: float = 0.10) -> int:
    """Whole tenant prefixes that fit in device memory left after weights, runtime reserve and the KV of the
    running batch."""
    free = acc.memory_gb * GB * (1 - reserve_frac) - weight_bytes(m, bytes_per_param) \
        - batch * batch_ctx * kv_bytes_per_token(m)
    return max(0, int(free // (prefix_tokens * kv_bytes_per_token(m))))


def hit_rate(shares: np.ndarray, slots: int) -> float:
    """Upper bound: the cache holds the `slots` most-requested prefixes (a frequency-aware policy). LRU does
    somewhat worse; the gap is measured, not assumed, on a real engine."""
    return float(np.sort(shares)[::-1][:slots].sum())


def affinity_imbalance(shares: np.ndarray, replicas: int, seed: int = 12) -> float:
    """Hash each tenant to one replica; return busiest replica's load over the mean load."""
    rng = np.random.default_rng(seed)
    where = rng.integers(0, replicas, len(shares))
    load = np.bincount(where, weights=shares, minlength=replicas)
    return float(load.max() / load.mean())


def request_seconds(acc, m, prompt, out, batch, mfu, achieved, tiers, load_gbs=25.0):
    """Expected device-seconds a request. tiers: list of (probability, cached tokens, tokens copied from an
    offload tier). Probabilities should sum to one. Copy time at load_gbs is added to the request (the device
    waits for the blocks before it can decode)."""
    t = 0.0
    for p, cached, copied in tiers:
        r = request_gpu_seconds(acc, m, prompt, out, batch, mfu, achieved, cached_prefix_tokens=cached)["total_s"]
        t += p * (r + copied * kv_bytes_per_token(m) / (load_gbs * GB))
    return t


def usd_per_request(seconds, hourly_usd, utilisation):
    return hourly_usd / 3600 * seconds / utilisation
