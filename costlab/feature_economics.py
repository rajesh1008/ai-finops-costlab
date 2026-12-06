"""Feature-platform economics. Illustrative USD rates, not provider quotations.

Keep infrastructure charges separate from incremental downstream fallback spend.
A historical lookup uses event and availability time, not the current online row.
"""
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Iterable

D = Decimal
MILLION = D("1000000")


@dataclass(frozen=True)
class FeaturePlan:
    requests: int
    reads_per_request: int
    changed_rows: int
    transform_hours: Decimal
    online_gb_per_region: Decimal
    offline_gb: Decimal
    regions: int
    replicated_gb: Decimal
    stale_share: Decimal
    fallback_usd: Decimal
    read_usd_per_m: Decimal = D("0.25")
    write_usd_per_m: Decimal = D("0.50")
    compute_usd_per_hour: Decimal = D("1.80")
    online_usd_per_gb: Decimal = D("0.30")
    offline_usd_per_gb: Decimal = D("0.023")
    service_usd_per_region: Decimal = D("90")
    transfer_usd_per_gb: Decimal = D("0.08")

    def __post_init__(self):
        for name, value in vars(self).items():
            if not D(value).is_finite() or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
        if self.regions < 1 or int(self.regions) != self.regions:
            raise ValueError("at least one whole serving region required")
        if self.stale_share > 1:
            raise ValueError("stale share must be in [0, 1]")
        if self.regions == 1 and self.replicated_gb:
            raise ValueError("cross-region bytes require multiple regions")

    def infrastructure(self):
        return {
            "reads": D(self.requests * self.reads_per_request) / MILLION * self.read_usd_per_m,
            "writes": D(self.changed_rows * self.regions) / MILLION * self.write_usd_per_m,
            "transform": self.transform_hours * self.compute_usd_per_hour,
            "online": self.online_gb_per_region * self.regions * self.online_usd_per_gb,
            "offline": self.offline_gb * self.offline_usd_per_gb,
            "service": self.service_usd_per_region * self.regions,
            "transfer": self.replicated_gb * self.transfer_usd_per_gb,
        }

    def direct(self):
        return sum(self.infrastructure().values(), D(0))

    def fallback(self):
        return D(self.requests) * self.stale_share * self.fallback_usd

    def economic_total(self):
        return self.direct() + self.fallback()


def fallback_breakeven(slower: FeaturePlan, faster: FeaturePlan):
    """Incremental infrastructure USD / expected avoided fallbacks.

    Returns None when the faster plan avoids no additional fallbacks.
    Compare equal traffic and rates, and validate quality separately.
    """
    if slower.requests != faster.requests:
        raise ValueError("compare plans at the same request volume")
    avoided = D(slower.requests) * (slower.stale_share - faster.stale_share)
    return max(D(0), faster.direct() - slower.direct()) / avoided if avoided > 0 else None


def backfill_cost(scan_tb, usd_per_tb, compute_hours, usd_per_hour,
                  rows, usd_per_m_writes, staging_usd):
    values = tuple(D(str(x)) for x in (scan_tb, usd_per_tb, compute_hours,
                    usd_per_hour, rows, usd_per_m_writes, staging_usd))
    if any(not v.is_finite() or v < 0 for v in values):
        raise ValueError("backfill parameters must be finite and nonnegative")
    tb, scan_rate, hours, compute_rate, n, write_rate, staging = values
    return tb * scan_rate + hours * compute_rate + n / MILLION * write_rate + staging


@dataclass(frozen=True)
class FeatureVersion:
    entity: str
    event_minute: int
    available_minute: int
    value: str

    def __post_init__(self):
        if self.available_minute < self.event_minute:
            raise ValueError("availability precedes event")


def historical_value(rows: Iterable[FeatureVersion], entity: str, decision_minute: int,
                     max_age_minutes: int):
    """Minimal educational point-in-time join; None signals missing/stale data."""
    if max_age_minutes < 0:
        raise ValueError("negative maximum age")
    eligible = [r for r in rows if r.entity == entity
                and decision_minute - max_age_minutes <= r.event_minute <= decision_minute
                and r.available_minute <= decision_minute]
    if not eligible:
        return None
    best = max((r.event_minute, r.available_minute) for r in eligible)
    values = {r.value for r in eligible if (r.event_minute, r.available_minute) == best}
    if len(values) != 1:
        raise ValueError("conflicting feature versions at the same timestamps")
    return values.pop()


def fieldstone_plans():
    """All volumes, rates and stale shares are assumptions, not measurements."""
    hourly = FeaturePlan(12_000_000, 3, 144_000_000, D("86.4"),
                         D("40"), D("2000"), 1, D(0), D("0.025"), D("0.002"))
    daily = replace(hourly, changed_rows=36_000_000, transform_hours=D(15),
                    stale_share=D("0.12"))
    stream = replace(hourly, changed_rows=200_000_000, transform_hours=D(720),
                     stale_share=D("0.005"))
    regional = replace(hourly, regions=2, replicated_gb=D("120"))
    return {"daily": daily, "hourly": hourly, "stream": stream, "two regions": regional}
