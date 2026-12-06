"""Chapter 24: charging a shared GPU pool from scheduler accounting (Slurm sacct AllocTRES x Elapsed, or Ray
job resources) and DCGM exporter gauges (DCGM_FI_DEV_GPU_UTIL_RATIO, DCGM_FI_PROF_GR_ENGINE_UTIL_RATIO,
DCGM_FI_DEV_GPU_ENERGY_JOULES_TOTAL), and what the telemetry itself costs to keep. Jobs are invented."""


def allocate(jobs, pool_cost, pool_gpu_hours, basis):
    """basis: 'alloc' (GPU-hours held), 'util' (held x GPU_UTIL ratio), 'engine' (held x GR_ENGINE ratio).
    Returns ({team: dollars}, unallocated dollars). On 'alloc' the idle pool is its own line; on the
    activity bases the whole pool is spread in proportion, so idleness is hidden inside every team's charge."""
    rate = pool_cost / pool_gpu_hours
    held = {}
    for j in jobs:
        held.setdefault(j["team"], 0.0)
        held[j["team"]] += j["gpus"] * j["hours"]
    if basis == "alloc":
        charge = {t: h * rate for t, h in held.items()}
        return charge, pool_cost - sum(charge.values())
    key = {"util": "util", "engine": "engine"}[basis]
    w = {}
    for j in jobs:
        w[j["team"]] = w.get(j["team"], 0.0) + j["gpus"] * j["hours"] * j[key]
    tot = sum(w.values())
    return {t: pool_cost * v / tot for t, v in w.items()}, 0.0


def energy_kwh(jobs):
    """From the energy counter: joules per job = mean watts x GPU-seconds."""
    out = {}
    for j in jobs:
        out[j["team"]] = out.get(j["team"], 0.0) + j["watts"] * j["gpus"] * j["hours"] / 1000
    return out


def telemetry_month(gpus, metrics, labels_factor, scrape_s, bytes_per_sample=2.0, retention_days=30,
                    usd_per_gb_month=0.10, usd_per_million_samples=0.15):
    """Series = GPUs x metrics x label cardinality; samples a month at the scrape interval. Self-run storage
    at 1-2 bytes a sample (Prometheus storage documentation) held for the retention window, or a managed
    service priced per sample ingested. Returns (series, samples a month, GB retained, storage USD, ingest USD)."""
    series = gpus * metrics * labels_factor
    samples = series * 30 * 86400 / scrape_s
    gb = samples * retention_days / 30 * bytes_per_sample / 1e9
    return series, samples, gb, gb * usd_per_gb_month, samples / 1e6 * usd_per_million_samples
