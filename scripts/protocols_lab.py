#!/usr/bin/env python3
"""Chapter 17: MCP definitions, A2A delegation and computer use, priced. Arithmetic only, no API calls.
ASSUMED throughout: placeholder prices $1/$5 per million, cache reads at 0.1 of input; Fieldstone's support
agent connected to four MCP servers (ticketing 18 tools, CRM 25, billing 12, knowledge base 9) at a mean
300 tokens a definition; runs of 8 steps; 40,000 runs a month."""
from costlab.protocols import *
from costlab.multimodal import claude_image_tokens, screen_run, Prices

p = P()
servers = [(18, 300), (25, 300), (12, 300), (9, 300)]
d = definition_tokens(servers)
runs = 40_000
print(f"== MCP: {sum(n for n, _ in servers)} tools, {d:,} definition tokens on every step")
for label, c in (("uncached", False), ("cached", True)):
    per = run_overhead(p, 8, d, cached=c)
    print(f"{label:9s}: ${per:.4f} a run, ${per * runs:,.0f} a month")
lazy = deferred_overhead(p, 8, index_tokens=1_200, loaded_tokens=3 * 300, search_calls=1)
print(f"tool search: ${lazy:.4f} a run, ${lazy * runs:,.0f} a month (index 1,200 tokens, 3 tools loaded)")
print(f"a fifth server of 40 tools adds ${run_overhead(p, 8, 40 * 300) * runs:,.0f} a month uncached")

print("\n== A2A: handing a refund check to a partner's agent (800-token hand-off)")
a = delegation(p, 800, remote_price=0.04)
b = delegation(p, 800, remote_price=None, remote_tokens_in=9_000, remote_tokens_out=700)
print(f"remote agent priced per task $0.04: caller pays ${a['total']:.4f}, tokens visible: {a['visible_as_tokens']}")
print(f"remote agent run in-house, 9,000 in / 700 out: caller pays ${b['total']:.4f}, tokens visible: {b['visible_as_tokens']}")

print("\n== computer use: a 30-step run on a 1280x800 screen")
t, w, h = claude_image_tokens(1280, 800)
print(f"one screenshot: {t:,} tokens ({w}x{h})")
pp = Prices()
for keep in (None, 3):
    r = screen_run(pp, 30, t, text_in_per_step=150, out_per_step=120, system_tokens=4_000, keep_last=keep)
    lab = "all screenshots kept" if keep is None else f"last {keep} kept"
    print(f"{lab:22s}: {r['tokens_in']:>9,} in, {r['tokens_out']:,} out, ${r['cost']:.4f} a run")
t2, w2, h2 = claude_image_tokens(1920, 1080, "high")
r = screen_run(pp, 30, t2, 150, 120, 4_000, keep_last=3)
print(f"1920x1080 on a high-resolution model, last 3 kept: {t2:,} tokens a shot, ${r['cost']:.4f} a run")
