"""Tests for the hierarchy, real options, KV reuse, knowledge graph, spending authority, owned GPU, specialist
modules and the insurance case. All inputs ASSUMED; the tests pin the figures the chapters quote."""
import math
import numpy as np
from costlab.pooling import simulate, pool, rmse, flagged
from costlab.realoptions import usage_paths, wait_option, switch_option
from costlab.gpusizing import Accelerator, ModelShape, kv_bytes_per_token
from costlab.kvreuse import zipf_shares, prefix_slots, hit_rate, affinity_imbalance, request_seconds
from costlab.kgraph import graph_index, graph_refresh, query_cost, tier_bill, memory_type_month
from costlab.authority import requests, month_cost, incident
from costlab.ownedgpu import annual_owned, per_busy_hour, book_vs_market, impairment, opex_to_capex, breakage, failures
from costlab.specialist import (scan_bill, shadow_estimate, llm_month, classical_month, breakeven_volume,
                                licence_cost, marketplace, supply_loss, compliance)
from costlab.cases import CASES, CH8, loaded, per_outcome, benefit_per_outcome, monthly_net, payback_months, gate_passes

ACC = Accelerator("80 GB accelerator", 80, 3350, 989)
M8B = ModelShape("8B", 8.03e9, 32, 8, 128)


def test_pooling_recovers_and_helps_small_tenants():
    true, n, obs = simulate(n_tenants=2400, seed=4)
    est, grand, tau, b = pool(obs, n, 0.060)
    assert abs(grand - 0.040) < 0.001 and abs(tau - 0.010) < 0.001
    small = n < 100
    assert rmse(est[small], true[small]) < 0.6 * rmse(obs[small], true[small])
    assert b[n >= 1000].mean() > 0.95 and b[small].mean() < 0.5
    t = flagged(true, 0.055)
    assert len(flagged(est, 0.055) - t) < len(flagged(obs, 0.055) - t)


def test_pool_weight_formula():
    obs = np.array([0.0, 1.0, 2.0, 3.0]); n = np.array([1, 1, 1, 1])
    est, grand, tau, b = pool(obs, n, 1e-6)
    assert np.allclose(b, 1.0, atol=1e-6) and np.allclose(est, obs, atol=1e-5)


def test_wait_option_values_information():
    P0 = usage_paths(250_000, 0.25, 16, jump_month=3, jump_prob=0.0, jump_factor=0.4)
    assert wait_option(P0, 0.20, 12, 3)[3] < 0
    P = usage_paths(250_000, 0.25, 16, jump_month=3, jump_prob=0.3, jump_factor=0.4)
    c, now, wait, val = wait_option(P, 0.20, 12, 3)
    assert round(val) == 136_298 and round(c) == 115_893
    assert wait_option(P, 0.20, 12, 1)[3] < 0


def test_switch_option_rises_with_volatility():
    v = [switch_option(250_000, 1.0, s, 24, 400_000)[0] for s in (0.10, 0.25, 0.34, 0.40)]
    assert v == sorted(v) and round(v[1]) == 177_518 and v[2] > 300_000
    assert switch_option(250_000, 1.0, 0.25, 24, 400_000)[1] == 0.0


def test_kv_slots_and_hits():
    assert round(6000 * kv_bytes_per_token(M8B) / 1e9, 2) == 0.79
    g = prefix_slots(ACC, M8B, 6000, 32, 8800)
    assert g == 24 and prefix_slots(ACC, M8B, 8000, 32, 8800) == 18
    sh = zipf_shares(2400)
    assert abs(sh.sum() - 1) < 1e-12 and abs(sh[0] - 0.12) < 0.005
    assert abs(hit_rate(sh, 24) - 0.45) < 0.01 and abs(hit_rate(sh, 96) - 0.62) < 0.01
    assert abs(affinity_imbalance(sh, 4) - 1.13) < 0.01


def test_kv_request_seconds_ordering():
    none = request_seconds(ACC, M8B, 8500, 300, 32, 0.4, 0.5, [(1, 0, 0)])
    shared = request_seconds(ACC, M8B, 8500, 300, 32, 0.4, 0.5, [(1, 2000, 0)])
    full = request_seconds(ACC, M8B, 8500, 300, 32, 0.4, 0.5, [(1, 8000, 0)])
    tier = request_seconds(ACC, M8B, 8500, 300, 32, 0.4, 0.5, [(1, 8000, 6000)])
    assert none > shared > tier > full
    assert abs((tier - full) - 6000 * kv_bytes_per_token(M8B) / 25e9) < 1e-9


def test_graph_costs():
    ext, summ, tot = graph_index(18_000_000)
    assert round(tot) == 255 and round(graph_refresh(18_000_000, 0.05, 0.5)) == 17
    assert round(query_cost("global") / query_cost("vector")) == 57


def test_tier_bill():
    gb, usd = tier_bill(36, 0, 108, [("searchable", None)], {"searchable": 0.5})
    assert gb["searchable"] == 108 * 36 and usd == 1944
    gb, usd = tier_bill(36, 0, 108, [("s", 1), ("o", 12), ("a", None)], {"s": 0.5, "o": 0.023, "a": 0.002})
    assert gb == {"s": 108, "o": 1188, "a": 2592} and round(usd) == 87


def test_memory_types():
    assert memory_type_month("graph", items=96) < memory_type_month("semantic", items=96) < memory_type_month("episodic", items=96)
    a = memory_type_month("procedural", procedural_tokens=1200)
    b = memory_type_month("procedural", procedural_tokens=14400)
    assert b / a > 3 and abs(memory_type_month("procedural", procedural_tokens=14400, cache_read=1.0) / b - 7.9) < 0.1


def test_authority_threshold_and_caps():
    amt, bad = requests()
    tot = {t: month_cost(amt, bad, t)["total"] for t in (0, 100, 150, 200, 400, math.inf)}
    assert min(tot, key=tot.get) == 150 and tot[0] > tot[math.inf]
    assert incident(600, 150, 4) == 360_000 and incident(600, 150, 4, hourly_cap=1500) == 6_000
    assert incident(600, 150, 4, hourly_cap=1500, tenant_cap=300, tenants_hit=5) == 1_500


def test_owned_gpu():
    a = annual_owned(64, 37_500, 5, 1.275, 1.3, 0.12, 180, 240_000)
    assert round(a["total"]) == 963_163
    assert round(per_busy_hour(a["total"], 64, 0.22), 2) == 7.81
    rows = book_vs_market(64, 37_500, 5, 3.50, 0.30, 64 * 8760 * 0.6, a["total"] - a["depreciation"])
    assert rows[0][3] < 0 < rows[1][3] and round(sum(r[1] - r[2] for r in rows)) == 1_550_921
    run = a["total"] - a["depreciation"]
    assert run < rows[2][2] and run > rows[3][2]
    assert impairment(2_400_000, 5, 2, 600_000) == (1_440_000.0, 840_000.0)
    o = opex_to_capex(1_200_000, 2_400_000, 5, 500_000)
    assert o["reported_saving"] == 220_000 and o["cash_saving"] == -1_700_000
    assert round(breakage(1_000_000, 0.78)) == 220_000
    n, usd = failures(512, 30, 419 / 54 / 16_384, 1.5, 2.8633)
    assert abs(n - 7.3) < 0.1


def test_specialist_lines():
    assert round(scan_bill(40, 2880, 0.173, 6.25)) == 124_560
    s, cov = shadow_estimate(250_000, [("a", 340, 25.0), ("b", 12, 300.0), ("c", 3, 4200.0), ("d", 9, 900.0)])
    assert s == 32_800 and round(cov, 3) == 0.884
    c = classical_month(8_000, 0.60, 12, 1_800, 250, relabel_share=0.05)
    assert round(c) == 2_690 and round(llm_month(1_200_000, 600, 10, 3, 15)) == 2_340
    assert round(breakeven_volume(c, llm_month(1, 600, 10, 3, 15))) == 1_379_487
    assert licence_cost(6, 12, 400, 1, 0.01, 2_000_000)["total"] == 77_600
    m = marketplace(1_000_000, 780_000, 300_000, 1.0, 0.03)
    assert m["breakage_before"] == 220_000 and m["breakage_after"] == 0 and round(m["net"]) == 211_262
    assert sum(supply_loss(6, 3.0, 4_000, 2, 60_000, 10, 2_500).values()) == 217_000
    k = compliance(420_000, 15_000, 200_000, 8, 0.023, 6, 0.02, 3.0, 3, 40_000)
    assert round(k["month"]) == 37_000 and round(k["per_decision"], 3) == 0.185


def test_insurance_case():
    c = CASES["insurance"]
    assert "insurance" in CH8 and gate_passes(c)
    assert round(per_outcome(c["lines"], c["outcomes"], c["platform"]), 2) == 26.02
    assert round(benefit_per_outcome(c), 2) == 43.72
    assert round(monthly_net(c)) == 338_117 and round(monthly_net(c, cash=True)) == 162_809
    assert round(payback_months(c, cash=True), 1) == 4.0
