import math
import pytest
from costlab.gpusizing import *

ACC = Accelerator("80 GB accelerator", 80, 3350, 989)
M = ModelShape("8B", 8.03e9, 32, 8, 128)


def test_kv_bytes_per_token_matches_shape():
    assert kv_bytes_per_token(M) == 2 * 32 * 8 * 128 * 2 == 131072


def test_weights_and_quantisation():
    assert weight_bytes(M, 2) == pytest.approx(16.06e9)
    assert weight_bytes(M, 1) == pytest.approx(weight_bytes(M, 2) / 2)


def test_max_sequences_falls_with_context_and_rises_with_quantisation():
    a, b = max_sequences(ACC, M, 2, 4000), max_sequences(ACC, M, 2, 8000)
    assert a == 106 and b == 53
    assert max_sequences(ACC, M, 1, 4000) > a
    big = ModelShape("70B", 70.6e9, 80, 8, 128)
    assert max_sequences(ACC, big, 2, 4000) == 0      # 141 GB of weights does not fit in 80 GB


def test_decode_is_memory_bound_and_batching_helps_sublinearly():
    one = decode_tokens_per_sec(ACC, M, 1, 2750)
    many = decode_tokens_per_sec(ACC, M, 64, 2750)
    assert one["bound"] == many["bound"] == "memory"
    assert one["tokens_per_s"] == pytest.approx(3350e9 / (16.06e9 + 2750 * 131072), rel=1e-9)
    assert 1 < many["tokens_per_s"] / one["tokens_per_s"] < 64


def test_compute_bound_appears_with_tiny_weights_and_huge_batch():
    tiny = Accelerator("slow compute", 80, 3350, 1)
    assert decode_tokens_per_sec(tiny, M, 256, 100)["bound"] == "compute"


def test_prefix_cache_cuts_prefill_only():
    full = request_gpu_seconds(ACC, M, 2500, 500, 64, 0.4, 0.5)
    cached = request_gpu_seconds(ACC, M, 2500, 500, 64, 0.4, 0.5, cached_prefix_tokens=2000)
    assert cached["prefill_s"] == pytest.approx(full["prefill_s"] * 500 / 2500)
    assert cached["decode_s"] == pytest.approx(full["decode_s"])


def test_cost_per_request_scales_with_inverse_utilisation():
    c1, c4 = cost_per_request(22.22, 0.284, 1.0), cost_per_request(22.22, 0.284, 0.25)
    assert c4 == pytest.approx(4 * c1)


def test_breakeven_volume():
    assert breakeven_volume(20250, 0.005) == pytest.approx(4_050_000)
    assert breakeven_volume(100, 0.001, 0.002) == math.inf


def test_training_flops_rule():
    assert training_flops(8e9, 1e6) == 4.8e16
    h = training_device_hours(training_flops(8.03e9, 3.6e7), ACC, 0.35)
    assert h == pytest.approx(1.39, abs=0.01)


def test_speculative_decoding_limits():
    assert speculative_tokens_per_pass(0.0, 4) == 1
    assert speculative_tokens_per_pass(1.0, 4) == 5
    assert speculative_tokens_per_pass(0.7, 4) == pytest.approx((1 - 0.7 ** 5) / 0.3)
