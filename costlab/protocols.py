"""Chapter 17: what MCP tool definitions, A2A delegation and computer use add to a run. Arithmetic only.

MCP: a client lists a server's tools (tools/list) and the host usually places every definition in the
model's context, so the definitions are input tokens on every step of every run (MCP revision 2025-11-25).
A2A: a task handed to a remote agent is billed by whoever runs that agent; the caller sees a price or an
invoice line, not tokens, unless the contract says otherwise (A2A 1.0). All inputs are the caller's."""
from dataclasses import dataclass


@dataclass
class P:
    usd_in_per_m: float = 1.0
    usd_out_per_m: float = 5.0
    cache_read_mult: float = 0.1


def definition_tokens(servers: list[tuple[int, int]]) -> int:
    """servers: (number of tools, mean tokens per definition)."""
    return sum(n * t for n, t in servers)


def run_overhead(p: P, steps: int, def_tokens: int, cached: bool = False) -> float:
    """Dollars a run pays to carry the definitions on every step. With caching, the first step writes at
    the input price (write premium ignored here) and later steps read at cache_read_mult."""
    if not cached:
        return steps * def_tokens * p.usd_in_per_m / 1e6
    return (def_tokens + (steps - 1) * def_tokens * p.cache_read_mult) * p.usd_in_per_m / 1e6


def deferred_overhead(p: P, steps: int, index_tokens: int, loaded_tokens: int, search_calls: int,
                      search_out: int = 60) -> float:
    """Tools found by a search step: a short index on every step, the few loaded definitions after the
    search, and the output of each search call."""
    tin = steps * index_tokens + max(steps - 1, 0) * loaded_tokens
    return tin * p.usd_in_per_m / 1e6 + search_calls * search_out * p.usd_out_per_m / 1e6


def delegation(p: P, handoff_tokens: int, remote_price: float | None, remote_tokens_in: int = 0,
               remote_tokens_out: int = 0) -> dict:
    """Caller's cost of one A2A task: the tokens it spends writing the hand-off, plus the remote side's
    price if it charges per task, or the remote tokens if the caller runs (and pays for) the remote agent."""
    own = handoff_tokens * p.usd_out_per_m / 1e6
    remote = remote_price if remote_price is not None else (
        remote_tokens_in * p.usd_in_per_m + remote_tokens_out * p.usd_out_per_m) / 1e6
    return {"own": own, "remote": remote, "total": own + remote,
            "visible_as_tokens": remote_price is None}
