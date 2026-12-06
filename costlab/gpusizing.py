"""Chapter 14: sizing an accelerator from memory, bandwidth and compute, and the break-even with people in it.

Every result here is an upper bound or an arithmetic consequence of stated inputs. Nothing is a measurement.
Hardware figures passed in by the scripts are published datasheet numbers; model shapes are published
configuration values; prices, volumes and staffing are ASSUMED Fieldstone inputs and are labelled in the text.
"""
from __future__ import annotations
from dataclasses import dataclass
import math

GB = 1e9


@dataclass(frozen=True)
class Accelerator:
    name: str
    memory_gb: float          # usable device memory
    bandwidth_gbs: float      # memory bandwidth, GB/s
    peak_tflops: float        # dense tensor throughput at the serving precision, TFLOP/s


@dataclass(frozen=True)
class ModelShape:
    name: str
    params: float             # parameter count
    layers: int
    kv_heads: int
    head_dim: int


def weight_bytes(m: ModelShape, bytes_per_param: float) -> float:
    """Bytes of weights resident on the device (2 for BF16/FP16, 1 for 8-bit, about 0.5 for 4-bit)."""
    return m.params * bytes_per_param


def kv_bytes_per_token(m: ModelShape, bytes_per_elem: float = 2.0) -> float:
    """One key and one value vector per layer per KV head: 2 * layers * kv_heads * head_dim * bytes."""
    return 2 * m.layers * m.kv_heads * m.head_dim * bytes_per_elem


def max_sequences(acc: Accelerator, m: ModelShape, bytes_per_param: float, context_tokens: int,
                  kv_bytes_elem: float = 2.0, reserve_frac: float = 0.10) -> int:
    """Sequences of `context_tokens` whose KV cache fits beside the weights, keeping `reserve_frac` of
    memory for activations and the runtime. Zero means the model does not fit at all."""
    free = acc.memory_gb * GB * (1 - reserve_frac) - weight_bytes(m, bytes_per_param)
    if free <= 0:
        return 0
    return int(free // (context_tokens * kv_bytes_per_token(m, kv_bytes_elem)))


def decode_tokens_per_sec(acc: Accelerator, m: ModelShape, batch: int, mean_context: int,
                          bytes_per_param: float = 2.0, kv_bytes_elem: float = 2.0) -> dict:
    """Roofline bound for the decode phase at a given batch.

    Each decode step reads every weight once and the KV cache of every sequence in the batch, and does about
    2 * params FLOPs per generated token. The step can go no faster than the slower of the two limits.
    """
    bytes_per_step = weight_bytes(m, bytes_per_param) + batch * mean_context * kv_bytes_per_token(m, kv_bytes_elem)
    t_mem = bytes_per_step / (acc.bandwidth_gbs * GB)
    t_compute = batch * 2 * m.params / (acc.peak_tflops * 1e12)
    t = max(t_mem, t_compute)
    return {"step_s": t, "tokens_per_s": batch / t, "bound": "memory" if t_mem >= t_compute else "compute",
            "t_mem": t_mem, "t_compute": t_compute}


def prefill_seconds(acc: Accelerator, m: ModelShape, input_tokens: int, mfu: float) -> float:
    """Prefill is compute-bound: about 2 * params FLOPs per input token at a model-FLOPs utilisation `mfu`."""
    return 2 * m.params * input_tokens / (acc.peak_tflops * 1e12 * mfu)


def request_gpu_seconds(acc: Accelerator, m: ModelShape, input_tokens: int, output_tokens: int,
                        batch: int, mfu: float, achieved: float, bytes_per_param: float = 2.0,
                        cached_prefix_tokens: int = 0) -> dict:
    """Device-seconds one request occupies on a busy, batched accelerator.

    Prefill time for the uncached part of the prompt, plus the request's share of the batch's decode steps.
    `achieved` is the share of the decode roofline a real engine reaches (an assumption the reader replaces
    with a measurement). Cached prefix tokens skip prefill, which is what prefix caching buys on a GPU.
    """
    ctx = input_tokens + output_tokens // 2
    d = decode_tokens_per_sec(acc, m, batch, ctx, bytes_per_param)
    pre = prefill_seconds(acc, m, max(0, input_tokens - cached_prefix_tokens), mfu)
    dec = output_tokens / (d["tokens_per_s"] * achieved)
    return {"prefill_s": pre, "decode_s": dec, "total_s": pre + dec, "decode_bound": d["bound"]}


def cost_per_request(hourly_usd: float, gpu_seconds: float, utilisation: float) -> float:
    """Hourly price spread over the busy seconds; at utilisation U each busy second carries 1/U of an hour's share."""
    return hourly_usd / 3600 * gpu_seconds / utilisation


def api_cost_per_request(input_tokens: int, output_tokens: int, usd_in_per_m: float, usd_out_per_m: float) -> float:
    return input_tokens * usd_in_per_m / 1e6 + output_tokens * usd_out_per_m / 1e6


def breakeven_volume(fixed_monthly_usd: float, api_unit_usd: float, variable_unit_usd: float = 0.0) -> float:
    """N* = fixed / (api unit cost - self-host variable unit cost). Infinite when self-hosting has no unit saving."""
    gap = api_unit_usd - variable_unit_usd
    return math.inf if gap <= 0 else fixed_monthly_usd / gap


def monthly_capacity(gpu_seconds_per_request: float, hours: float = 720, units: int = 1) -> float:
    return units * hours * 3600 / gpu_seconds_per_request


def training_flops(params: float, tokens: float, factor: float = 6.0) -> float:
    """About 6 * N * D for a full forward and backward pass over D tokens (2N forward, 4N backward)."""
    return factor * params * tokens


def training_device_hours(flops: float, acc: Accelerator, mfu: float) -> float:
    return flops / (acc.peak_tflops * 1e12 * mfu) / 3600


def speculative_tokens_per_pass(acceptance: float, draft_len: int) -> float:
    """Expected tokens produced per target-model pass with a draft of length k and per-token acceptance a:
    (1 - a**(k+1)) / (1 - a). At a = 0 it is 1 (no gain); it approaches k + 1 as a approaches 1."""
    if acceptance >= 1:
        return draft_len + 1
    return (1 - acceptance ** (draft_len + 1)) / (1 - acceptance)
