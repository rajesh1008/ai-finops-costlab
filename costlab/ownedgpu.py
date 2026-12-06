"""Chapter 28: the arithmetic behind the infrastructure, procurement and accounting anti-patterns of owned
accelerators. Every price, rate and life is ASSUMED and passed in."""
from __future__ import annotations


def annual_owned(gpus, price_per_gpu, life_years, kw_per_gpu, pue, usd_per_kwh, colo_usd_per_kw_month,
                 ops_usd_year, utilisation_power=0.6):
    """Straight-line depreciation plus energy (at the average power draw share), colocation priced per kW of
    provisioned capacity, and operations. Returns a dict of annual lines."""
    dep = gpus * price_per_gpu / life_years
    kw = gpus * kw_per_gpu
    energy = kw * utilisation_power * pue * 8760 * usd_per_kwh
    colo = kw * colo_usd_per_kw_month * 12
    return dict(depreciation=dep, energy=energy, colo=colo, ops=ops_usd_year,
                total=dep + energy + colo + ops_usd_year)


def per_busy_hour(annual_total, gpus, utilisation):
    return annual_total / (gpus * 8760 * utilisation)


def rental_path(rate0, decline, years):
    """Market rental price per GPU-hour for the same capability, falling `decline` a year."""
    return [rate0 * (1 - decline) ** y for y in range(years)]


def book_vs_market(gpus, price_per_gpu, life_years, rate0, decline, busy_hours_year, other_year):
    """Each year: the owned cost (depreciation plus other running costs) against renting only the busy hours
    at the market rate of that year. Returns a list of (year, owned, rent, owned minus rent)."""
    out = []
    for y, r in enumerate(rental_path(rate0, decline, life_years), start=1):
        owned = gpus * price_per_gpu / life_years + other_year
        rent = busy_hours_year * r
        out.append((y, owned, rent, owned - rent))
    return out


def impairment(cost, life_years, age_years, market_value):
    """Carrying value on the straight line, and the write-down if the market value is below it."""
    carrying = cost * (1 - age_years / life_years)
    return carrying, max(0.0, carrying - market_value)


def opex_to_capex(api_year, capex, life_years, running_year):
    """Year one, seen three ways: operating expense before and after, and cash out after."""
    opex_after = capex / life_years + running_year
    return dict(opex_before=api_year, opex_after=opex_after, reported_saving=api_year - opex_after,
                cash_after=capex + running_year, cash_saving=api_year - (capex + running_year))


def breakage(commit, drawn_share):
    return commit * (1 - drawn_share)


def failures(gpus, days, interruptions_per_gpu_day, hours_lost_each, gpu_hour_cost):
    n = gpus * days * interruptions_per_gpu_day
    return n, n * hours_lost_each * gpus * gpu_hour_cost
