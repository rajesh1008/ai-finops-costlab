"""Batch of checks for Chapters 6, 7, 9, 11, 14, 19 and 25: value of information, red-team sizing, FOCUS
conformance, carbon levers, routing LP, bandit, capacity under uncertainty, and where inference runs."""
import json, pathlib
import numpy as np
from costlab.voi import switch_value, evsi, campaign, attempt_cost, e_max0
from costlab.focusingest import (from_vendor_export, from_cloud_cur, from_foreign_invoice, latest_delivery,
                                 billing_only, to_usd, conformance, conform)
from costlab.carbon import fleet_kwh_year, lever
from costlab.quant import route_lp, bandit, capacity, cvar
from costlab.sovereign import api_month, selfhost_month, edge_month, breakeven

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_e_max0_limits():
    assert abs(e_max0(5, 0) - 5) < 1e-12 and e_max0(-5, 0) == 0
    assert e_max0(0, 1) > 0.39


def test_evsi_rises_and_stays_below_evpi():
    now, perfect, evpi = switch_value(36_000, 6_000, 4.0, 2.5)
    assert now == 12_000 and evpi > 0
    vals = [evsi(n, 36_000, 6_000, 4.0, 2.5, 30.0) for n in (50, 200, 800, 3200)]
    assert all(a < b for a, b in zip(vals, vals[1:])) and vals[-1] < evpi


def test_tight_prior_makes_evaluation_worthless():
    assert evsi(1600, 36_000, 6_000, 4.0, 1.0, 30.0) * 12 < 1600 * 2.0 + 400


def test_red_team_rare_vulnerability_needs_thousands_of_attempts():
    v = [(0.004, 14_000), (0.0015, 28_000), (0.0005, 60_000)]
    a = attempt_cost(0.003, 0.0434, 0.002, 0.05, 4.0)
    assert abs(a - 0.2484) < 1e-9
    c = campaign(1_000, v, 0.9, a, 3_400)
    assert c["found"][0] > 0.95 and c["found"][2] < 0.5
    assert campaign(10_000, v, 0.9, a, 3_400)["net"] > campaign(20_000, v, 0.9, a, 3_400)["net"]


def _table():
    fx = json.loads((ROOT / "fixtures/fieldstone_exports_2026-10.json").read_text())
    rows = []
    for issuer, rs in fx["vendor_exports"].items():
        rows += from_vendor_export(rs, issuer)
    rows += from_cloud_cur(fx["cloud_cur_delivery_1"], 1) + from_cloud_cur(fx["cloud_cur_delivery_2"], 2)
    rows += from_foreign_invoice(fx["azure_invoice_cad"], "Microsoft", "CAD")
    return to_usd(latest_delivery(billing_only(rows)), {"CAD": fx["rates"]["CAD"]}), fx


def test_conformance_finds_the_october_gaps_and_conform_clears_them():
    t, fx = _table()
    v = conformance(t, fx["invoices_usd"])
    assert sum(c == "ChargePeriodEnd" for _, c, _ in v) == len(t)
    assert any("Purchase" in r for _, _, r in v)
    assert conformance(conform(t), fx["invoices_usd"]) == []


def test_conformance_flags_injected_faults():
    t, fx = _table()
    bad = conform(t)
    bad[0] = dict(bad[0], ChargeCategory="Discount")
    bad[1] = dict(bad[1], BilledCost=None)
    rules = {(c, r.split(" ")[0]) for _, c, r in conformance(bad)}
    assert ("ChargeCategory", "'Discount'") in rules and ("BilledCost", "mandatory") in rules


def test_batching_halves_the_fleet_and_saves_less_carbon_than_it_saves_money():
    demand = 64 * 3600 * 0.35
    d0, k0 = fleet_kwh_year(demand, 0.35, 700, 100, 1.3, 1.2)
    d1, k1 = fleet_kwh_year(demand, 0.70, 700, 100, 1.3, 1.2)
    assert abs(d0 - 64) < 1e-9 and abs(d1 - 32) < 1e-9 and k1 < k0
    assert (k0 - k1) / k0 < 0.2


def test_lever_cost_per_tonne_sign():
    assert lever("x", 10, 5, 500)["usd_per_t"] == 100 and lever("x", 10, 10, 5)["usd_per_t"] is None


VOL = [60_000, 25_000, 10_000, 5_000]
COST = [0.002, 0.010, 0.045]
ACC = [[0.97, 0.98, 0.99], [0.85, 0.93, 0.96], [0.62, 0.84, 0.93], [0.40, 0.72, 0.90]]


def test_lp_beats_single_model_and_dual_rises():
    s94, x, d94 = route_lp(VOL, COST, ACC, 0.94)
    s95, _, d95 = route_lp(VOL, COST, ACC, 0.95)
    assert s94 < sum(VOL) * COST[1] and d95 > d94 > 0
    assert np.allclose(x.sum(axis=1), 1)


def test_lp_cap_raises_cost_or_is_infeasible():
    s, _, _ = route_lp(VOL, COST, ACC, 0.94)
    sc, _, _ = route_lp(VOL, COST, ACC, 0.94, cap={2: 2_000})
    assert sc > s
    assert route_lp(VOL, COST, ACC, 0.95, cap={2: 5_000})[0] is None


def test_thompson_beats_long_ab_on_average():
    P, C, V = [0.70, 0.86, 0.90], [0.002, 0.010, 0.045], 2.0
    th = np.mean([bandit(P, C, V, 2_000, "thompson", s) for s in range(10)])
    ab = np.mean([bandit(P, C, V, 2_000, "ab", s, explore=1_500) for s in range(10)])
    assert th > ab


def test_capacity_mean_and_tail_choose_different_reserves():
    rng = np.random.default_rng(9)
    peak = 24 * rng.lognormal(np.log(1.25), 0.20, 5_000) * rng.normal(1.0, 0.08, 5_000)
    grid = [(k, capacity(k, peak, 1.60, 3.50)) for k in range(5, 60)]
    km = min(grid, key=lambda r: r[1].mean())[0]
    kc = min(grid, key=lambda r: cvar(r[1]))[0]
    assert km < kc


def test_sovereign_breakeven_and_tee_overhead():
    api = lambda r: api_month(r, 2_400, 300, premium=0.10)
    sh = lambda r: selfhost_month(r, 0.2840, 3.10, premium=0.25, fixed=4_000)[0]
    tee = lambda r: selfhost_month(r, 0.2840, 3.10, premium=0.25, tee_overhead=0.07, fixed=5_500)[0]
    b1, b2 = breakeven(api, sh), breakeven(api, tee)
    assert 2_000_000 < b1 < b2 < 3_000_000
    assert selfhost_month(120_000, 0.2840, 3.10)[1] == 2


def test_edge_depends_on_the_hardware_uplift():
    req = 400 * 22 * 30
    assert edge_month(400, 300, 36, req, 0.25, 1_500, 400, mgmt=400) > api_month(req, 1_500, 400)
    assert edge_month(400, 0, 36, req, 0.25, 1_500, 400, mgmt=400) < api_month(req, 1_500, 400)
