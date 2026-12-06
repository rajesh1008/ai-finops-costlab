"""Chapter 7: economic denial of service ("denial of wallet") and prompt-injection cost amplification.

The defender pays per token; the attacker pays for a request. Amplification is the defender's cost per attack
request divided by the attacker's. The loss of an attack is bounded by whichever control binds first, and the
module computes those bounds. All prices and volumes passed in by the scripts are ASSUMED placeholders.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Prices:
    usd_in_per_m: float = 1.0
    usd_out_per_m: float = 5.0

    def call(self, tin: float, tout: float) -> float:
        return tin * self.usd_in_per_m / 1e6 + tout * self.usd_out_per_m / 1e6


def request_cost(p: Prices, prompt_tokens: int, output_tokens: int, steps: int = 1,
                 growth_per_step: int = 0, system_tokens: int = 0) -> float:
    """Cost of one request that runs `steps` model calls. Each call resends the system prompt, the user prompt
    and everything added so far; the history grows by `growth_per_step` tokens a step (tool results, replies).
    Input over n steps = n*(S+P) + g*n(n-1)/2, which is why an attacker who can add steps gets a square."""
    n = steps
    tin = n * (system_tokens + prompt_tokens) + growth_per_step * n * (n - 1) / 2
    return p.call(tin, n * output_tokens)


def amplification(defender_cost: float, attacker_cost: float) -> float:
    return float("inf") if attacker_cost == 0 else defender_cost / attacker_cost


@dataclass(frozen=True)
class Controls:
    max_input_tokens: int | None = None     # gateway input limit per call
    max_output_tokens: int | None = None    # max_tokens enforced at the gateway
    max_steps: int | None = None            # per-run step cap enforced at the gateway
    per_principal_daily_usd: float | None = None
    principals: int = 1                     # accounts or keys the attacker controls
    detect_minutes: float | None = None     # time to detect and freeze, for the global bound
    global_rate_rps: float | None = None    # requests per second the service will accept in total


def attack_loss(p: Prices, ctl: Controls, attacker_prompt: int, attacker_output: int, attacker_steps: int,
                growth_per_step: int, rps: float, hours: float, system_tokens: int = 0) -> dict:
    """Loss of an attack sending `rps` requests a second for `hours`, under the controls given.
    The per-request cost is clipped by the token and step limits; the total is the least of the
    volume bound, the per-principal budget bound and the detection bound."""
    tin = min(attacker_prompt, ctl.max_input_tokens) if ctl.max_input_tokens else attacker_prompt
    tout = min(attacker_output, ctl.max_output_tokens) if ctl.max_output_tokens else attacker_output
    steps = min(attacker_steps, ctl.max_steps) if ctl.max_steps else attacker_steps
    per_req = request_cost(p, tin, tout, steps, growth_per_step, system_tokens)
    rate = min(rps, ctl.global_rate_rps) if ctl.global_rate_rps else rps
    bounds = {"volume": per_req * rate * hours * 3600}
    if ctl.per_principal_daily_usd is not None:
        days = max(1.0, hours / 24)
        bounds["principal budgets"] = ctl.per_principal_daily_usd * ctl.principals * days
    if ctl.detect_minutes is not None:
        bounds["detection"] = per_req * rate * ctl.detect_minutes * 60
    binding = min(bounds, key=bounds.get)
    return {"per_request": per_req, "loss": bounds[binding], "binding": binding, "bounds": bounds}


def injection_extra_cost(p: Prices, base_steps: int, injected_steps: int, prompt_tokens: int,
                         output_tokens: int, growth_per_step: int, system_tokens: int = 0) -> dict:
    """A retrieved page tells the agent to do more work (fetch, summarise, repeat). Compare the run as designed
    with the run that obeys the injected instruction for `injected_steps` more steps."""
    base = request_cost(p, prompt_tokens, output_tokens, base_steps, growth_per_step, system_tokens)
    hit = request_cost(p, prompt_tokens, output_tokens, base_steps + injected_steps, growth_per_step, system_tokens)
    return {"base": base, "injected": hit, "multiple": hit / base}
