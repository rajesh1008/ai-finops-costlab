"""Chapter 13: the cost and quality of an agent's long-term memory store as it ages, under four lifecycle
policies. Chapter 5: a workflow that runs for days, woken by polling or by events.
Deterministic expected-value arithmetic on cohorts of memory items; every parameter is ASSUMED and passed in.
Prices are the book's placeholders ($1 input, $5 output per million tokens) unless given."""

IN, OUT = 1.0, 5.0          # USD per million tokens, placeholders


def usd(tokens_in: float, tokens_out: float = 0.0, pin: float = IN, pout: float = OUT) -> float:
    return (tokens_in * pin + tokens_out * pout) / 1e6


def simulate_store(policy: str, months: int = 12, writes: int = 40, durable: float = 0.5, hazard: float = 0.15,
                   ttl_months: int = 3, cap: int = 200, recall: float = 0.7, merge: float = 0.25) -> list:
    """Per user, month by month. Each item is durable (stays true) or volatile (goes stale at `hazard` a month).
    Returns a list of dicts with items held, stale items, durable items dropped by expiry (cumulative), and
    the tokens a consolidation pass read and wrote that month."""
    cohorts = []          # each: [age, durable_live, volatile_fresh, volatile_stale]
    dropped_true, out = 0.0, []
    for m in range(1, months + 1):
        for c in cohorts:
            c[0] += 1
            newly = c[2] * hazard
            c[2] -= newly
            c[3] += newly
        cohorts.append([0, writes * durable, writes * (1 - durable), 0.0])
        read = wrote = 0.0
        if policy == "ttl":
            keep = [c for c in cohorts if c[0] < ttl_months]
            dropped_true += sum(c[1] + c[2] for c in cohorts if c[0] >= ttl_months)
            cohorts = keep
        elif policy == "cap":
            total, keep = 0.0, []
            for c in reversed(cohorts):
                size = c[1] + c[2] + c[3]
                if total + size <= cap:
                    keep.append(c); total += size
                else:
                    room = max(cap - total, 0.0); f = room / size if size else 0.0
                    dropped_true += (c[1] + c[2]) * (1 - f)
                    if f > 0:
                        keep.append([c[0], c[1] * f, c[2] * f, c[3] * f]); total += room
                    for older in cohorts[:cohorts.index(c)]:
                        dropped_true += older[1] + older[2]
                    break
            cohorts = list(reversed(keep))
        elif policy == "consolidate":
            held = sum(c[1] + c[2] + c[3] for c in cohorts)
            read, wrote = held * 60, held * 60 * 0.4
            for c in cohorts:
                c[3] *= (1 - recall)
                if c[0] == 1:          # last month's items are merged into what was already held, once
                    c[1] *= (1 - merge); c[2] *= (1 - merge)
        items = sum(c[1] + c[2] + c[3] for c in cohorts)
        stale = sum(c[3] for c in cohorts)
        out.append(dict(month=m, items=items, stale=stale, stale_share=stale / items if items else 0.0,
                        dropped_true=dropped_true, read=read, wrote=wrote))
    return out


def monthly_cost(state: dict, sessions: int = 8, turns: int = 8, k: int = 8, item_tokens: int = 60,
                 extract_in: int = 3_000, extract_out: int = 300, err_given_stale: float = 0.15,
                 escalation_usd: float = 6.0, storage_per_item_month: float = 0.000002) -> dict:
    """Per user per month: extraction, injection, consolidation, storage, and the escalations stale items cause."""
    extraction = sessions * usd(extract_in, extract_out)
    injection = sessions * turns * usd(k * item_tokens)
    consolidation = usd(state["read"], state["wrote"])
    storage = state["items"] * storage_per_item_month
    errors = sessions * err_given_stale * state["stale_share"]
    return dict(extraction=extraction, injection=injection, consolidation=consolidation, storage=storage,
                escalations=errors * escalation_usd, errors=errors,
                total=extraction + injection + consolidation + storage + errors * escalation_usd)


def wake_cost(hours: float, events: int, context_tokens: int, poll_minutes: float = 15.0, out_tokens: int = 100,
              summary_tokens: int = 4_000, status_check_usd: float = 0.0) -> dict:
    """Chapter 5: one workflow that waits `hours` for `events` outside replies. Polling wakes the model on a clock
    and re-reads the full context each time (the cache has expired between polls); event wake-ups rehydrate
    from a summary once per event; a cheap status check (no model) can do the polling instead."""
    polls = int(hours * 60 / poll_minutes)
    polling = polls * usd(context_tokens, out_tokens)
    events_only = events * usd(summary_tokens, out_tokens)
    checked = polls * status_check_usd + events_only
    return dict(polls=polls, polling=polling, events=events_only, status_check_then_event=checked)
