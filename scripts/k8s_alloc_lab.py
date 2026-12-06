#!/usr/bin/env python3
"""Chapter 24: a month of a shared GPU node pool split across Fieldstone teams. Arithmetic only.
ASSUMED: one node of 4 accelerators at $6.00 a device-hour (an assumed rental rate, not the Chapter 2
endpoint price); 96 vCPU and 1,024 GB; 720 hours; GPU 90%, CPU 6%, memory 4% of node cost. Device 3 is split
into 7 MIG slices; device 4 is time-sliced into 4 replicas. Workloads invented."""
from costlab.k8salloc import *

devices, hours, rate = 4, 720, 6.00
asset = devices * hours * rate
node_total = asset / 0.90
r = Rates(gpu_hour=rate, cpu_hour=node_total * 0.06 / (96 * hours), gb_hour=node_total * 0.04 / (1024 * hours))
pods = [
    Pod("serving", 720, 2, 0.9, 24, 14, 256, 150),                 # the self-hosted 8B model, devices 1 and 2
    Pod("embeddings", 720, 1 / 7, 1 / 7, 4, 3, 32, 20),            # one MIG slice of device 3
    Pod("evaluation", 240, 4 / 7, 0.5, 16, 12, 128, 100),          # four MIG slices of device 3, 10 days
    Pod("notebooks", 720, 1, 0.15, 8, 2, 64, 16, replica_of=4),    # three of four time-slice replicas of device 4
    Pod("notebooks", 720, 1, 0.10, 8, 2, 64, 16, replica_of=4),
    Pod("notebooks", 720, 1, 0.05, 8, 2, 64, 16, replica_of=4),
]
print(f"== node pool cost for the month: ${node_total:,.0f} (GPU share ${asset:,.0f})")
for share in (False, True):
    a = allocate(pods, r, node_total, share_idle=share)
    lab = "idle shared in proportion" if share else "idle kept as its own line"
    print(f"\n{lab}:")
    for k, v in a.items():
        print(f"  {k:14s} ${v:>10,.0f}")
bad = allocate(pods, r, node_total, share_idle=False, honour_replicas=False)
print(f"\n== time-slice replicas charged as whole devices: notebooks ${bad['notebooks']:,.0f}, idle line ${bad['__idle__']:,.0f}")
u = usage_only(pods, r)
print(f"== usage-only view (does not reconcile to the bill): total ${sum(u.values()):,.0f} of ${node_total:,.0f}")
for k, v in u.items():
    print(f"  {k:14s} ${v:>10,.0f}")
