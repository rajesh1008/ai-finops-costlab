"""Specialist cost lines placed in the chapters that own them: the warehouse that holds the cost record and the
feature store beside it (Chapter 6), shadow AI found outside the gateway (Chapter 4), a classical model against a
language model (Chapter 11), open-weight licence terms (Chapter 14), marketplaces and supply risk (Chapter 20),
and the cost of a high-risk compliance regime (Chapter 22). Every figure is ASSUMED and passed in."""
from __future__ import annotations
import math


# Chapter 6: warehouse and feature store
def scan_bill(tiles, refreshes_month, tb_scanned_each, usd_per_tb):
    return tiles * refreshes_month * tb_scanned_each * usd_per_tb


def feature_store_month(requests, reads_per_request, usd_per_m_reads, online_gb, usd_per_gb_online,
                        offline_gb, usd_per_gb_offline):
    return dict(reads=requests * reads_per_request / 1e6 * usd_per_m_reads,
                online=online_gb * usd_per_gb_online, offline=offline_gb * usd_per_gb_offline)


# Chapter 4: shadow AI
def shadow_estimate(gateway_usd, card_lines):
    """card_lines: list of (description, count, usd each a month). Returns (shadow $, coverage share)."""
    shadow = sum(n * u for _, n, u in card_lines)
    return shadow, gateway_usd / (gateway_usd + shadow)


def consolidate(seats, usd_list_each, enterprise_each, uptake):
    """Replace individual subscriptions with an enterprise plan at `uptake` of the seat count."""
    before = seats * usd_list_each
    after = seats * uptake * enterprise_each
    return before, after


# Chapter 11: classical model against a language model
def llm_month(n, tin, tout, pin, pout):
    return n * (tin * pin + tout * pout) / 1e6


def classical_month(labels, usd_per_label, label_life_months, mlops_usd, serve_usd, relabel_share=0.0):
    """Labels amortised over their useful life, plus monthly upkeep and serving; relabel_share of the label set
    refreshed every month for drift."""
    return labels * usd_per_label / label_life_months + labels * relabel_share * usd_per_label + mlops_usd + serve_usd


def cascade_month(n, confident_share, classical, llm_per_call):
    return classical + n * (1 - confident_share) * llm_per_call


def breakeven_volume(classical_fixed, llm_per_call):
    return classical_fixed / llm_per_call


# Chapter 14: open-weight licence terms
def licence_cost(models, review_hours, usd_per_hour, rereview_per_year, claim_prob_year, claim_usd):
    """Legal review of each model's terms, re-review when terms change, and the expected cost of an
    unindemnified claim. Returns a dict of annual lines."""
    review = models * review_hours * usd_per_hour * (1 + rereview_per_year)
    exp_claim = claim_prob_year * claim_usd
    return dict(review=review, expected_claim=exp_claim, total=review + exp_claim)


# Chapter 20: marketplace purchases and supply risk
def marketplace(commit, organic_draw, purchase, eligible_share, price_uplift):
    """Buy `purchase` a year from a model vendor through a cloud marketplace where eligible_share of it retires
    the cloud commitment; the vendor's marketplace price is price_uplift above its direct price."""
    breakage_before = max(0.0, commit - organic_draw)
    retired = purchase * eligible_share
    breakage_after = max(0.0, commit - organic_draw - retired)
    extra = purchase * price_uplift / (1 + price_uplift)
    return dict(breakage_before=breakage_before, breakage_after=breakage_after, uplift_paid=extra,
                net=breakage_before - breakage_after - extra)


def supply_loss(events_year, hours_each, usd_per_hour_down, migrations_year=0, usd_per_migration=0.0,
                rationed_days=0, usd_per_rationed_day=0.0):
    return dict(outage=events_year * hours_each * usd_per_hour_down,
                migration=migrations_year * usd_per_migration,
                rationing=rationed_days * usd_per_rationed_day)


# Chapter 22: cost of a high-risk compliance regime
def compliance(one_off, fixed_month, decisions_month, log_kb, usd_per_gb_month, retention_months,
               oversight_share, usd_per_oversight, model_changes_year, usd_per_reassessment):
    logs_gb = decisions_month * log_kb / 1e6 * retention_months
    month = (fixed_month + logs_gb * usd_per_gb_month + decisions_month * oversight_share * usd_per_oversight
             + model_changes_year * usd_per_reassessment / 12)
    return dict(one_off=one_off, month=month, logs_gb=logs_gb, per_decision=month / decisions_month)
