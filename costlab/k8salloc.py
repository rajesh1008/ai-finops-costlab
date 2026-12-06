"""Chapter 24: allocating a shared GPU node pool to teams, in the manner of the OpenCost specification.

Workload cost for a resource billed by allocation is max(request, usage) x rate; idle is the asset cost
not assigned to any workload, kept as its own line or shared in proportion to workload cost. A GPU is
requested whole unless it is partitioned (MIG) or time-sliced; a time-sliced GPU advertised as k replicas
must be priced at 1/k of the device per replica or the pool is charged k times over. Inputs are the caller's."""
from dataclasses import dataclass


@dataclass
class Pod:
    team: str
    hours: float
    gpu_request: float          # devices, or device fractions for MIG
    gpu_used: float             # average devices busy (from DCGM-style metrics)
    cpu_request: float
    cpu_used: float
    mem_gb_request: float
    mem_gb_used: float
    replica_of: int = 1         # 1 = whole device or MIG slice; k = one of k time-slice replicas


@dataclass
class Rates:
    gpu_hour: float
    cpu_hour: float
    gb_hour: float


def pod_cost(p: Pod, r: Rates, honour_replicas: bool = True) -> dict:
    gpu_units = max(p.gpu_request, p.gpu_used)
    if honour_replicas and p.replica_of > 1:
        gpu_units = gpu_units / p.replica_of
    gpu = gpu_units * r.gpu_hour * p.hours
    cpu = max(p.cpu_request, p.cpu_used) * r.cpu_hour * p.hours
    mem = max(p.mem_gb_request, p.mem_gb_used) * r.gb_hour * p.hours
    return {"gpu": gpu, "cpu": cpu, "mem": mem, "total": gpu + cpu + mem}


def allocate(pods, r: Rates, asset_cost: float, share_idle: bool, honour_replicas: bool = True) -> dict:
    by_team = {}
    for p in pods:
        by_team[p.team] = by_team.get(p.team, 0.0) + pod_cost(p, r, honour_replicas)["total"]
    workload = sum(by_team.values())
    idle = asset_cost - workload
    if share_idle and workload > 0 and idle > 0:
        by_team = {k: v + idle * v / workload for k, v in by_team.items()}
        idle_line = 0.0
    else:
        idle_line = idle
    out = {k: round(v, 2) for k, v in sorted(by_team.items())}
    out["__idle__"] = round(idle_line, 2)
    return out


def usage_only(pods, r: Rates) -> dict:
    t = {}
    for p in pods:
        g = p.gpu_used / (p.replica_of if p.replica_of > 1 else 1)
        c = (g * r.gpu_hour + p.cpu_used * r.cpu_hour + p.mem_gb_used * r.gb_hour) * p.hours
        t[p.team] = round(t.get(p.team, 0.0) + c, 2)
    return dict(sorted(t.items()))
