#!/usr/bin/env python3
"""Chapter 14: post-training the 8B open-weight model of the GPU lab. USD, invented and ASSUMED: $22.22 a
device-hour (the endpoint rate), 989 TFLOP/s peak, 35% achieved in training and 5% in generation; 20,000
preference pairs of 600 tokens a sequence; human comparison $1.20 with review; judge comparison $0.00185
(1,600 in / 50 out at $1/$5); 5% human audit of judge labels; four runs for a hyperparameter sweep.
Writes runs/simulated/posttrain-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.posttrain import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")
N, PEAK, RATE = 8.03e9, 989, 22.22
PAIRS, TOK = 20_000, 600
runs = {
    "SFT adapter (4N)": sft(N, 20_000, TOK, 3, factor=4.0),
    "DPO full": dpo(N, PAIRS, TOK, 2),
    "reward model (8B)": reward_model(N, PAIRS, TOK, 1),
    "PPO loop, 4 iterations": ppo(N, N, 10_000, 300, 300, 4),
}
p(f"{'run':24s} {'device-h':>9s} {'compute $':>10s} {'x4 sweep':>9s}")
cost = {}
for k, f in runs.items():
    h, usd = compute_usd(f, PEAK, RATE)
    cost[k] = usd
    gen_share = hours(f["gen"], PEAK, 0.05) / h if h else 0
    p(f"{k:24s} {h:>9.1f} {usd:>10,.0f} {usd * 4:>9,.0f}" + (f"   generation {gen_share:.0%} of hours" if f["gen"] else ""))
human = labels_usd(PAIRS, human_usd=1.20)
judge = labels_usd(PAIRS, judge_usd=0.00185, audit_share=0.05)
p(f"preference labels for {PAIRS:,} pairs: human ${human:,.0f}; judge with 5% audit ${judge:,.0f}")
dpo_total = human + 4 * cost["DPO full"]
rl_total = human + 4 * (cost["reward model (8B)"] + cost["PPO loop, 4 iterations"])
p(f"DPO, human labels, 4-run sweep: ${dpo_total:,.0f} ({human / dpo_total:.0%} labels)")
p(f"reward model + PPO, human labels, 4-run sweep: ${rl_total:,.0f} ({human / rl_total:.0%} labels)")
p(f"DPO, judge labels, 4-run sweep: ${judge + 4 * cost['DPO full']:,.0f}")
(pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/posttrain-2026-12-01.txt").write_text(buf.getvalue())
