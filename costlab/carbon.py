"""Chapter 25: energy and carbon per request for self-hosted inference, and the SCI rate.

SCI = ((E x I) + M) / R, from the Green Software Foundation's Software Carbon Intensity specification
(ISO/IEC 21031:2024): E energy in kWh, I grid carbon intensity in kgCO2e/kWh, M embodied emissions
allocated to the period, R the functional unit. Every number passed in is the caller's assumption."""


def energy_per_request_wh(device_s: float, utilisation: float, p_busy_w: float, p_idle_w: float,
                          host_factor: float, pue: float) -> float:
    """Energy for one request when the device is busy `utilisation` of the time. Idle power over the
    idle time is spread across the requests served; host_factor adds CPU and memory; pue adds the
    building."""
    idle_s = device_s * (1 - utilisation) / utilisation
    joules = p_busy_w * device_s + p_idle_w * idle_s
    return joules / 3600 * host_factor * pue


def grams_co2e(wh: float, intensity_g_per_kwh: float) -> float:
    return wh / 1000 * intensity_g_per_kwh


def embodied_g_per_request(embodied_kg: float, life_years: float, requests_per_year: float) -> float:
    return embodied_kg * 1000 / life_years / requests_per_year


def sci_g(wh: float, intensity_g_per_kwh: float, embodied_g: float) -> float:
    """SCI per request in grams: operational plus embodied."""
    return grams_co2e(wh, intensity_g_per_kwh) + embodied_g


def fleet_kwh_year(busy_device_s_per_hour: float, utilisation: float, p_busy_w: float, p_idle_w: float,
                   host_factor: float, pue: float) -> tuple:
    """A fleet sized so that its devices are busy `utilisation` of the time for a fixed demand. Returns
    (devices, kWh a year)."""
    devices = busy_device_s_per_hour / 3600 / utilisation
    w = devices * (p_busy_w * utilisation + p_idle_w * (1 - utilisation)) * host_factor * pue
    return devices, w * 8760 / 1000


def lever(name: str, tonnes_before: float, tonnes_after: float, cash_change_year: float) -> dict:
    """cash_change_year > 0 means the lever costs money each year (one-off costs spread by the caller)."""
    avoided = tonnes_before - tonnes_after
    return dict(name=name, avoided_t=avoided, cash=cash_change_year,
                usd_per_t=(cash_change_year / avoided) if avoided > 0 else None)
