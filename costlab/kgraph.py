"""Chapters 13 and 16: what a knowledge graph costs to build, keep current and query, against vector retrieval;
storage tiers for an index and its logs over time; and the token cost of four kinds of agent memory.
Placeholder prices ($1 in, $5 out per million tokens) and every volume are ASSUMED and passed in."""
from __future__ import annotations
import math

IN, OUT = 1.0, 5.0


def usd(tin, tout, pin=IN, pout=OUT):
    return (tin * pin + tout * pout) / 1e6


def graph_index(corpus_tokens, chunk=600, prompt=1500, out=400, gleanings=1, communities_per_m=60,
                summary_in=6000, summary_out=500):
    """LLM extraction of entities and relations from every chunk (plus `gleanings` extra passes that ask for
    what was missed), then one summary per community. Returns (extraction $, summary $, total $)."""
    chunks = corpus_tokens / chunk
    ext = chunks * (1 + gleanings) * usd(chunk + prompt, out)
    comm = corpus_tokens / 1e6 * communities_per_m
    summ = comm * usd(summary_in, summary_out)
    return ext, summ, ext + summ


def vector_index(corpus_tokens, usd_per_m_embed=0.02):
    return corpus_tokens / 1e6 * usd_per_m_embed


def graph_refresh(corpus_tokens, churn, affected_community_share, **kw):
    """Monthly upkeep: re-extract changed chunks; re-summarise the communities they touch (a small change to a
    well-connected entity touches many)."""
    ext, summ, _ = graph_index(corpus_tokens, **kw)
    return churn * ext + affected_community_share * summ


def query_cost(kind, context=8000, out=500, communities=200, community_tokens=800, map_out=300):
    """'vector' or 'local': one call over retrieved context. 'global': a map call per community summary,
    then a reduce call over the partial answers."""
    if kind in ("vector", "local"):
        return usd(context + 500, out)
    mapped = communities * usd(community_tokens + 500, map_out)
    return mapped + usd(communities * map_out + 500, out)


def tier_bill(months, gb_month0, growth_gb, policy, prices):
    """Monthly storage bill at `months` for data that starts at gb_month0 and grows growth_gb a month.
    policy: list of (tier, age limit in months or None). Data older than a tier's limit moves to the next.
    prices: {tier: $ per GB-month}. Returns ({tier: GB}, $)."""
    gb = {t: 0.0 for t, _ in policy}
    ages = [gb_month0] + [growth_gb] * months           # cohort sizes by month written
    for age_idx, size in enumerate(ages):
        age = months - age_idx
        lo = 0
        for t, lim in policy:
            if lim is None or age < lim:
                gb[t] += size
                break
    return gb, sum(gb[t] * prices[t] for t in gb)


def memory_type_month(kind, turns=64, sessions=8, items=0, item_tokens=60, k=8, summary_tokens=250,
                      procedural_tokens=0, cache_read=0.1):
    """Token cost a user-month of one memory kind. episodic: a session summary written each session, k of the
    stored summaries injected each turn. semantic: facts, k injected each turn. graph: facts as triples, about a
    quarter of the tokens each. procedural: learned instructions appended to the system prompt, read on every
    turn at the cache-read rate."""
    if kind == "episodic":
        write = sessions * usd(3000, summary_tokens)
        inject = turns * usd(min(k, items) * summary_tokens, 0)
    elif kind == "semantic":
        write = sessions * usd(3000, 5 * item_tokens)
        inject = turns * usd(k * item_tokens, 0)
    elif kind == "graph":
        write = sessions * usd(3000, 5 * item_tokens // 4 + 80)
        inject = turns * usd(k * item_tokens // 4, 0)
    elif kind == "procedural":
        write = sessions * usd(3000, 100)
        inject = turns * usd(procedural_tokens * cache_read, 0)
    else:
        raise ValueError(kind)
    return write + inject
