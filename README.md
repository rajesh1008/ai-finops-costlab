# costlab: code for *AI FinOps*

costlab is the working code that accompanies the book **AI FinOps: Controlling LLM, Token and Agent Costs in Production** by Rajesh Ranjan Mahapatra. It is a small cost ledger built from scratch in Python: a gateway Meter that records every model call, structured cost records that keep measured, estimated and billed figures apart, an attribution hierarchy, cost per outcome, budgets and kill switches, caching and routing experiments, and the labs that produced the numbers printed in the book.

Every example follows Fieldstone Analytics, the book's running case. Fieldstone is a fictional company. Its invoices, customers and amounts are synthetic and illustrative, not market benchmarks.

## Requirements

- Python 3.12 or later (tested on 3.13)
- An Anthropic API key, only if you want to rerun the labs that make real calls. The test suite needs no key and makes no network calls.

## Install

```bash
git clone https://github.com/rajesh1008/ai-finops-costlab.git
cd ai-finops-costlab
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python3 -m pip install -e ".[dev]"
```

The `dev` extra installs pytest plus numpy, scipy, DuckDB and pandas, which some scripts and tests use. If you only want to run the labs, `pip install -e ".[labs]"` is enough.

## Run the tests

```bash
python3 -m pytest
```

On 1 December 2026 the suite ran 566 tests, all passing, with no API key set.

## Run the labs with your own key

costlab reads the key only from the `ANTHROPIC_API_KEY` environment variable. Nothing in the repository stores, prints or logs a key. Copy `.env.example` to `.env` (git ignores it) or export the variable in your shell:

```bash
export ANTHROPIC_API_KEY=your-key-here
python3 scripts/smoke_anthropic.py          # one tiny call to check the key works
python3 scripts/cache_experiment.py         # example: the Chapter 12 cache write-then-read lab
```

Scripts that call the API stop with `ANTHROPIC_API_KEY is not set` when the variable is missing. Most labs make tens to a few hundred short calls on Haiku-class models; check the docstring at the top of each script for the call count before you run it, and remember that you pay for those calls.

Rerunning a lab writes its output over the recorded file in `runs/`. Use `git diff runs/` to compare your results with the book's, and `git checkout runs/` to restore the originals.

## Real-API lab mode on xAI's Grok API (`xai-api`)

From 16 November 2026 new labs prefer real calls to xAI's Grok API over the keyless modes. `costlab/backends/xai.py` calls xAI's OpenAI-compatible Chat Completions endpoint (`https://api.x.ai/v1/chat/completions`) and records, for every call, what the response reports: prompt tokens, cached prompt tokens (`usage.prompt_tokens_details.cached_tokens`), completion tokens, reasoning tokens, xAI's own billed cost (`cost_in_usd_ticks`, 1 tick = 10^-10 USD) and wall-clock latency. It also prices the call itself at xAI's list prices (dated 16 November 2026, from https://docs.x.ai/docs/models and `GET /v1/models`); on the runs so far the two agree to the tick.

| Model | Input | Cached input | Output | Long-context rate (prompt of 200k tokens or more) |
|---|---:|---:|---:|---|
| `grok-4.20-0309-non-reasoning` (lab default) | $1.25 | $0.20 | $2.50 | $2.50 / $0.40 / $5.00 |
| `grok-4.3` | $1.25 | $0.20 | $2.50 | $2.50 / $0.40 / $5.00 |
| `grok-4.7` | $2.00 | $0.50 | $6.00 | $4.00 / $1.00 / $12.00 |

USD per million tokens. The `/v1/models` endpoint gives the same prices as integers in units of 10^-10 USD per token (12500 = $1.25 per million).

Outputs go to `runs/xai/` and start with a `mode: xai-api` line naming the model and the pricing date and source. A figure from this mode is a measurement on xAI's Grok API at xAI's prices. It is not a Claude measurement. Where an output has an "as-if Anthropic" column, that column re-prices the same xAI token counts at Anthropic list prices from `costlab/price_table.py` (cached tokens as cache reads). It is a comparison calculation only, because the tokenizer and model are different.

```bash
export XAI_API_KEY=your-xai-key-here
python3 scripts/xai_prompt_cache_lab.py      # 19 calls, $0.046 on the 16 November run, about 20 minutes because of the gaps
python3 scripts/xai_output_cap_lab.py         # 40 calls, about $0.039 on the 16 November run: four max_tokens caps on 10 open questions; only the 1,200 cap finished any reply
python3 scripts/xai_reasoning_lab.py         # 36 calls, about $0.036 on the 16 November run: direct answer, written working and hidden reasoning on 12 tasks
```

xAI caches matching prompt prefixes automatically. Setting the `x-grok-conv-id` header (the backend's `conv_id=` argument) sends calls to the same server, which makes a hit likelier but never certain. If the xAI call fails, labs fall back to the keyless modes below.

Before any commit, run `python3 scripts/secret_scan.py . --staged`. It looks for Anthropic and xAI keys, GitHub tokens and box-local paths.

## Keyless lab modes (no API credit needed)

From 16 November 2026 the Anthropic account behind the book had no API credit, so new labs run in one of two keyless modes. Every output they write starts with a `mode:` line and lives in its own folder, never mixed with the real-API recordings in `runs/`.

| Mode | Folder | What is measured | What is calculated |
|---|---|---|---|
| `local-model` | `runs/local-model/` | Token counts, latency and prefix-cache hits on a small open-weights model (Qwen2.5-1.5B-Instruct, GGUF Q4_K_M) served on CPU by llama.cpp's `llama-server` | Dollars, from Anthropic's published list prices in `costlab/price_table.py` |
| `simulated` | `runs/simulated/` | Nothing; no model is called | Dollars from the same price table and the token counts the lab states as assumptions |

`costlab/price_table.py` holds Anthropic's per-million-token prices (input, 5-minute and 1-hour cache writes, cache reads, output, the 50% batch discount and Haiku 5.5's long-prompt tier) with the date they were read and the source URL. `costlab/backends/local.py` talks to the local server and maps its numbers onto Anthropic's billing lines: tokens served from the local prefix cache are priced as cache reads, the uncached part of a declared prefix as a cache write, other prompt tokens as input and generated tokens as output. `costlab/backends/simulated.py` prices sessions under a 5-minute or 1-hour cache TTL with no model at all.

Read these outputs for what they are. A local-model figure is a measurement on a small open model with its own tokenizer, priced as if Anthropic had billed those tokens; a simulated figure is arithmetic. Neither is an Anthropic invoice measurement.

To run the local-model mode:

```bash
# download a llama.cpp release build (llama-*-bin-ubuntu-x64.tar.gz) and the model file
curl -L -o qwen2.5-1.5b-instruct-q4_k_m.gguf \
  https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf
./llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8088 -t 4 -c 4096 --parallel 1
python3 scripts/local_prefix_cache_lab.py --priced-as claude-haiku-4-5
```

Set `COSTLAB_LOCAL_URL` if the server is elsewhere. The simulated mode needs nothing: `python3 scripts/sim_cache_gap_economics.py`. A bursty-traffic version (which cache lifetime wins when most gaps are short and some are long): `python3 scripts/sim_bursty_ttl_lab.py`.

## Recorded outputs

The files in `runs/` are the outputs printed in the book. The lab outputs were recorded from real Anthropic API calls made between 9 and 15 November 2026 (Asia/Calcutta time), mainly on `claude-haiku-4-5-20251001` and `claude-haiku-5-5`, with a few calls on `claude-sonnet-4-6`. Each file name carries its run date, and each script's docstring names the model it used. Simulation scripts (names ending in `_sim.py` and the `worked_examples_*.py` files) make no API calls; their outputs are deterministic and seeded.

Files in `runs/xai/` were recorded from real calls to xAI's Grok API on 16 November 2026 and priced at xAI's list prices; they are not Anthropic measurements. The first, `prompt-cache-gaps-2026-11-16.txt`, shows warm calls reusing 3,584 of about 3,695 prompt tokens at $0.00089 against $0.00450 for a cold call, one miss at a 30-second gap while a 10-minute gap still hit, and no reuse at all when the varying question comes before the shared text. The second, `thinking-three-ways-2026-11-16.txt`, runs 12 tasks three ways: the non-reasoning model answering directly (5 of 12 right, $0.0019), the same model writing short working (11 of 12, $0.0041) and the reasoning model (12 of 12, $0.0298, of which 9,877 output tokens were hidden reasoning billed at the output rate). The third, `output-caps-2026-11-16.txt`, sends 10 open questions with `max_tokens` of 60, 150, 400 and 1,200: caps up to 400 cut every reply (finish reason `length`, $0.0111 billed at the 400 cap for nothing finished), while at 1,200 all ten finished at a mean of 782 tokens and $0.0207.

Files in `runs/simulated/` dated 2026-12-01 come from five offline scripts that make no API calls: `gpu_sizing_lab.py` (Chapter 14, arithmetic on datasheet peaks for one 80 GB accelerator and an 8-billion-parameter model shape), `branching_lab.py` (Chapter 17, exact branching-process arithmetic plus a seeded simulation), `reservations_lab.py` (Chapter 18, budget reservations under concurrency; the thread-stress and compare-and-set lines vary from run to run with thread timing), `edos_lab.py` (Chapter 7, denial-of-wallet loss bounds) and `gl_bridge_lab.py` (Chapter 23, invoice lines to general-ledger journals from `fixtures/fieldstone_invoices.json`). Seven more make no API calls either: `protocols_lab.py` (Chapter 17, MCP definitions, A2A delegation and computer-use screenshots), `focus_ingest_lab.py` (Chapter 6, invented billing exports in `fixtures/fieldstone_exports_2026-10.json` reconciled by issuer), `multimodal_lab.py` (Chapter 2, image, audio and video token counts from the vendors' published rules), `elasticity_lab.py` (Chapter 10, with a seeded simulated pilot), `k8s_alloc_lab.py` (Chapter 24), `carbon_lab.py` (Chapter 25) and `industry_cases.py` (Chapters 8 and 25, thirteen invented outside cases with baseline, allocation, implementation cost, quality gate and return). Four more make no API calls: `appraisal_lab.py` (Chapters 3 and 25, net present value, benefits realisation and capital allocation), `memory_lab.py` (Chapters 13 and 5, memory lifecycle policies and multi-day workflow wake-ups), `control_tower_lab.py` (Chapter 6, a status table over simulated daily rows) and `entitlements_lab.py` (Chapter 20, seats, allowances and pooled credits over simulated use). Nine more make no API calls: `voi_redteam_lab.py` (Chapters 19 and 7, value of information for an evaluation and red-team campaign sizing), `focus_conformance_lab.py` (Chapter 6, column-rule checks on the ingested October table), `carbon_levers_lab.py` (Chapter 25, four carbon levers priced per tonne), `quant_lab.py` (Chapters 11 and 9, a routing linear programme, a bandit against A/B tests, and reserved capacity under uncertain demand with CVaR; needs numpy and scipy), `sovereign_lab.py` (Chapter 14, in-region, sovereign, confidential and on-device inference), `gpu_telemetry_lab.py` (Chapter 24, a GPU pool charged from scheduler records and DCGM gauges, and the cost of the telemetry), `posttrain_lab.py` (Chapter 14, preference data and compute for DPO and a reward-model loop) and `speech_ocr_lab.py` (Chapter 2, speech output, latency by stage and OCR against page images). Eight more make no API calls: `pooling_lab.py` (Chapter 9, partial pooling of per-tenant cost per request), `real_options_lab.py` (Chapter 20, the value of waiting before a commitment and of a portability option), `kv_reuse_lab.py` (Chapter 12, KV-cache reuse across replicas, an offload tier and per-tenant isolation), `kgraph_lab.py` (Chapter 16, a knowledge graph beside the index, and storage tiers), `memory_types_lab.py` (Chapter 13, four kinds of agent memory), `spending_authority_lab.py` (Chapter 21, an agent's authority to pay out credits), `owned_gpu_antipatterns_lab.py` (Chapter 28, entries A49 to A55) and `specialist_lab.py` (Chapters 4, 6, 11, 14, 20 and 22: shadow AI, the warehouse and feature store, a classical model, licence terms, marketplaces and supply risk, and a high-risk compliance regime). Every input to them is an assumption stated in the script.

Two files, `runs/api-blocked-2026-11-10.txt` and `runs/api-blocked-2026-11-11.txt`, record the periods when the account had no API credit. Labs that could not run were left unrun; no output was invented to fill the gap.

Prices in `costlab/prices.py` are dated placeholders taken from vendor pages on the dates shown in that file. Check current vendor pricing before you reuse any cost figure.

## Layout

| Path | What is there |
|---|---|
| `costlab/` | The package: Meter, cost records, prices, attribution, budgets, caching, routing and the other building blocks (63 files) |
| `scripts/` | One script per lab or simulation; most docstrings name the chapter, the model and the number of calls |
| `tests/` | pytest suite, mostly named by chapter (`test_ch12.py` and so on) |
| `runs/` | Recorded outputs from the real-call labs and simulations |
| `fixtures/` | Synthetic Fieldstone invoices used by the early chapters |

## Chapter map

The table lists the package modules and scripts each of the book's 30 chapters refers to. Test file names start with the chapter number (`test_ch12.py` and so on). The `worked_examples_*.py` scripts hold the offline, seeded arithmetic behind the invented worked examples; each one serves several chapters, and its docstring lists them.

| Ch | Chapter | Package modules (`costlab/`) | Scripts (`scripts/`) |
|---:|---|---|---|
| 1 | A Hundred and Eighty Thousand Dollars Nobody Can Explain | `gateway.py`, `prices.py`, `decision_views.py`, `ch01_evidence.py`, `mixed_line_bounds.py` | `worked_examples_i.py`, `decision_views_lab.py`, `ch01_evidence_audit.py`, `mixed_line_bounds_lab.py` |
| 2 | The Anatomy of an AI Bill | `multimodal.py`, `prices.py` | `billed_output_lab.py`, `multimodal_lab.py`, `cache_experiment.py`, `cost_stack.py`, `reasoning_tokens.py`, `reasoning_trials.py`, `tier_boundary.py`, `tool_floor_lab.py`, `worked_examples_n.py`, `speech_ocr_lab.py` |
| 3 | Baseline and Value | `appraisal.py`, `outcome.py`, `investment_boundary.py` | `investment_boundary_lab.py`, `appraisal_lab.py`, `outcome_denominators.py`, `outcome_table.py`, `ownership_queue.py`, `retention_gap.py`, `spend_to_revenue.py`, `worked_examples_i.py`, `worked_examples_l.py` |
| 4 | The Gateway as the Meter | `hierarchy.py`, `specialist.py` | `gateway_reconcile.py`, `hierarchy_rename.py`, `tags_demo.py`, `worked_examples_i.py`, `specialist_lab.py` |
| 5 | Sessions, Agents and the Cost of a Conversation | `memorylife.py`, `runs_graph.py`, `waste.py` | `context_growth.py`, `fieldstone_session_table.py`, `fold_rules_lab.py`, `fold_summary_lab.py`, `loop_injection.py`, `memory_lab.py`, `null_session.py`, `retry_waste.py`, `self_predict_lab.py`, `session_percentiles_demo.py`, `session_replay_lab.py`, `worked_examples_a.py`, `worked_examples_h.py` |
| 6 | Cost Records and Observability | `controltower.py`, `focus.py`, `focusingest.py`, `stopreason.py`, `views.py`, `specialist.py` | `cache_write_burst.py`, `control_tower_lab.py`, `focus_ingest_lab.py`, `histogram_percentile_sim.py`, `otel_mapping.py`, `three_views.py`, `worked_examples_h.py`, `focus_conformance_lab.py`, `specialist_lab.py` |
| 7 | Anomaly Detection, Alerts and Runaway-Cost Response | `alertreplay.py`, `anomaly.py`, `edos.py`, `voi.py` | `alert_replay_lab.py`, `edos_lab.py`, `alert_threshold_sim.py`, `anomaly_detectors.py`, `worked_examples_j.py`, `voi_redteam_lab.py` |
| 8 | Cost per Outcome and Margin | `cases.py`, `prices.py` | `billed_output_lab.py`, `industry_cases.py`, `cpo_bootstrap_sim.py`, `cpo_repeats_lab.py`, `cpst_ledger.py`, `margin_by_customer.py`, `margin_runaway_sim.py`, `worked_examples_i.py`, `worked_examples_n.py` |
| 9 | Forecasting and Benchmarking AI Spend | `quant.py`, `pooling.py` | `forecast_backtest.py`, `peer_rank_sim.py`, `price_decay_migration.py`, `repeat_spread_lab.py`, `repeat_spread_summary.py`, `variance_decomp.py`, `worked_examples_f.py`, `quant_lab.py`, `pooling_lab.py` |
| 10 | Pricing Agents | `elasticity.py` | `elasticity_lab.py`, `pricing_outcomes.py`, `worked_examples_h.py` |
| 11 | Autonomy, Routing and Cascades | `cascade.py`, `cascade_hard.py`, `quant.py`, `specialist.py` | `billed_output_lab.py`, `cascade_hard_lab.py`, `cascade_policies.py`, `confidence_cascade_lab.py`, `rule_first_lab.py`, `rule_first_summary.py`, `triage_breakeven.py`, `triage_rules_vs_llm.py`, `worked_examples_h.py`, `worked_examples_m.py`, `xai_reasoning_lab.py`, `quant_lab.py`, `specialist_lab.py` |
| 12 | Caching: Prompt Caches, Semantic Caches and the Tokens Never Sent | `cachelab.py`, `kvreuse.py` | `cache_bigprefix_lab.py`, `cache_economics.py`, `cache_floor_repeats_lab.py`, `cache_health.py`, `cache_hierarchy_gap_lab.py`, `cache_hierarchy_lab.py`, `cache_hierarchy_sizes_lab.py`, `cache_layout_lab.py`, `cache_longreply_lab.py`, `cache_min_prefix_lab.py`, `cache_pause_lab.py`, `cache_stagger_lab.py`, `cache_substagger_lab.py`, `cache_write_burst.py`, `history_cache_lab.py`, `semantic_cache_false_hits.py`, `ttl_bigprefix_lab.py`, `xai_prompt_cache_lab.py`, `kv_reuse_lab.py` |
| 13 | Context Diet | `context.py`, `memorylife.py`, `prices.py`, `kgraph.py` | `compaction_cache_cost.py`, `compaction_lab.py`, `context_lab_summary.py`, `exchange_rate_toy.py`, `memory_lab.py`, `output_constraint_lab.py`, `prompt_diet_lab.py`, `tool_index_lab.py`, `tool_output_lab.py`, `memory_types_lab.py` |
| 14 | Serving Modes and Model Ownership | `gpusizing.py`, `posttrain.py`, `serving.py`, `smallmodels.py`, `sovereign.py`, `specialist.py` | `batch_scale_lab.py`, `gpu_sizing_lab.py`, `batch_scale_summary.py`, `batch_summary.py`, `serving_economics.py`, `small_model_lab.py`, `small_model_summary.py`, `posttrain_lab.py`, `sovereign_lab.py`, `specialist_lab.py` |
| 15 | Retries, Loops and Waste: The Money That Bought Nothing | `retries.py` | `contamination_lab.py`, `contamination_summary.py`, `short_reply_lab.py`, `truncation_retry_lab.py`, `xai_output_cap_lab.py` |
| 16 | The Retrieval Bill | `retrieval.py`, `kgraph.py` | `reindex_lab.py`, `retrieval_k_summary.py`, `selector_answerer_lab.py`, `kgraph_lab.py` |
| 17 | What an Agent Run Costs | `branching.py`, `prices.py`, `protocols.py` | `agent_run_summary.py`, `branching_lab.py`, `protocols_lab.py`, `cache_race_lab.py`, `fanout_lab.py`, `multi_agent_lab.py`, `multi_agent_summary.py`, `run_forecast_replay.py`, `worked_examples_b.py`, `worked_examples_h.py`, `worked_examples_l.py` |
| 18 | Budgets, Kill Switches and the Degradation Ladder | `budgets.py`, `reservations.py` | `budget_policy_lab.py`, `budget_policy_summary.py`, `maxtokens_lab.py`, `maxtokens_probe.py`, `output_cap_lab.py`, `reservations_lab.py`, `worked_examples_b.py`, `worked_examples_g.py` |
| 19 | Shadow Mode and the Cost of Knowing | `voi.py` | `judge_cost_lab.py`, `judge_lab.py`, `judge_summary.py`, `output_variance_lab.py`, `worked_examples_h.py`, `voi_redteam_lab.py` |
| 20 | Vendor Contracts, Commitments and the Cost of Optionality | `entitlements.py`, `realoptions.py`, `specialist.py` | `commit_lab.py`, `contract_structures.py`, `entitlements_lab.py`, `optionality_lab.py`, `portability_lab.py`, `portability_summary.py`, `tokenizer_lab.py`, `worked_examples_a.py`, `worked_examples_g.py`, `real_options_lab.py`, `specialist_lab.py` |
| 21 | Cost Policy as Code and Customer-Facing Caps | `policy.py`, `authority.py` | `fair_use_lab.py`, `policy_lab.py`, `worked_examples_b.py`, `worked_examples_e.py`, `worked_examples_h.py`, `spending_authority_lab.py` |
| 22 | The Cost Evidence Pack and the Model Change | `evidence.py`, `focus.py`, `modelchange.py`, `prices.py`, `specialist.py` | `evidence_focus_check.py`, `evidence_pack_lab.py`, `model_change_followup.py`, `model_change_summary.py`, `worked_examples_h.py`, `specialist_lab.py` |
| 23 | Showback, Chargeback and the Team That Runs AI FinOps | `glbridge.py`, `review.py` | `gl_bridge_lab.py`, `review_lab.py`, `showback_cache_lab.py`, `showback_summary.py`, `worked_examples_b.py` |
| 24 | FinOps Tooling and Cost-Aware Engineering | `explainer.py`, `gputelemetry.py`, `k8salloc.py` | `explainer_lab.py`, `k8s_alloc_lab.py`, `explainer_summary.py`, `pr_estimate_lab.py`, `pr_estimate_summary.py`, `tooling_lab.py`, `gpu_telemetry_lab.py` |
| 25 | The Board Pack and the AI FinOps Maturity Model | `appraisal.py`, `boardpack.py`, `carbon.py`, `cases.py` | `appraisal_lab.py`, `carbon_lab.py`, `industry_cases.py`, `maturity_lab_g2.py`, `worked_examples_b.py`, `carbon_levers_lab.py` |
| 26 | Quarters One and Two | `firstmeter.py`, `firstmeter_hard.py` | `bypass_injection.py`, `cost_stack.py`, `eval_subset_sim.py`, `firstmeter_hard_lab.py`, `firstmeter_hard_summary.py`, `firstmeter_lab.py`, `firstmeter_summary.py`, `levers_layout_lab.py`, `levers_stack_lab.py`, `levers_stack_summary.py`, `worked_examples_f.py`, `worked_examples_g.py`, `worked_examples_h.py` |
| 27 | Quarters Three and Four | `segments.py` | `forecast_variance_lab.py`, `interval_coverage_sim.py`, `killswitch_lab.py`, `killswitch_pages_lab.py`, `killswitch_summary.py`, `loop_growth_lab.py`, `loop_growth_summary.py`, `worked_examples_h.py` |
| 28 | Anti-Patterns in AI FinOps, and the Control That Stops Each | `antipatterns_extra.py`, `ownedgpu.py` | `antipattern_baseline.py`, `antipattern_extra_lab.py`, `antipattern_lab.py`, `worked_examples_l.py`, `owned_gpu_antipatterns_lab.py` |
| 29 | The AI FinOps Interview, From Both Sides | shared modules only | `interview_baseline.py`, `interview_grade_lab.py`, `interview_plausible_h55gen_lab.py`, `interview_plausible_h55match_lab.py`, `interview_plausible_lab.py`, `interview_plausible_summary.py`, `worked_examples_h.py` |
| 30 | What Will Change and What Will Not | `canary.py`, `claims.py`, `prices.py` | `canary_edge_lab.py`, `canary_lab.py` |

## Licence

MIT. See `LICENSE`. Copyright (c) 2026 Rajesh Ranjan Mahapatra.

### Feature-platform economics (Chapter 6)

Run `python scripts/feature_economics_lab.py` for the synthetic comparison of daily,
hourly, streaming and two-region refresh. `costlab/feature_economics.py` separates
physical infrastructure charges from incremental gateway fallback cost, models a
backfill, and illustrates point-in-time retrieval using both event and availability
time. No API or provider prices are used. Run the targeted tests with
`python -m pytest tests/test_ch06_feature_economics.py`.

### Chapter 1 decision-view lab

Run `python -m scripts.decision_views_lab` from the repository root to reproduce the illustrative billed, effective and delivery-cost comparison. This is an offline management allocation model, not an accounting engine. The offline test suite ran 592 tests on 2 December 2026 with keys unset and no live API calls. The Anthropic SDK remains a declared dependency for live-call labs; the two summary-only scripts now import it only when running live calls.

### Chapter 1 archived-evidence replay

Run `python -m scripts.ch01_evidence_audit` from the repository root. The historical harness printed `resolved` for termination without another tool call; the current harness uses `terminated_no_tool`. Neither status certifies customer acceptance. Archived token counts and estimated USD can be replayed; provider invoice and final answer text are not present.

## Mixed-line uncertainty

Run `python -m scripts.mixed_line_bounds_lab` to reproduce the Chapter 1 two-class bounds and threshold decision. The lab uses synthetic positive USD charges and decimal arithmetic; its intervals are accounting bounds conditional on the supplied assumptions, not confidence intervals. Offline suite: 616 passed on 2 December 2026 with keys unset.

Run `python -m scripts.usage_semantics_lab` for Chapter 2’s synthetic text-only adapter examples and promotional-credit exhaustion schedule. The same hypothetical rates are used across the example providers; this is not a price comparison or live invoice adapter. Missing counters and unresolved write tiers are rejected rather than silently priced as zero. Offline suite: 631 passed on 2 December 2026 with API keys unset.

Chapter 2 tariff audit: `python scripts/tariff_audit_lab.py` compares synthetic whole-request, marginal-input and hybrid tariff policies and the effect of per-event versus aggregate rounding. The original tier example remains a hybrid when `whole_request=False`; the new explicit policy module avoids silently treating it as a pure marginal tariff. No supplier invoice is represented.

Chapter 2 hosted-session fee audit: `python scripts/session_fee_audit_lab.py` reproduces the dated published tariff examples and a synthetic session with separately metered running time and searches. It requires a complete status timeline for a window and applies the explicitly supplied token modifier only to token charges. It does not fetch provider data, implement every tariff, or establish invoice settlement.

Chapter 3 outcome-audit extension: `PYTHONPATH=. python scripts/ch03_outcome_audit.py` demonstrates conditional Wilson intervals, probability-stratified estimates, fixed confusion-matrix correction and credit deductibles. Inputs are synthetic; calibration scenarios are not confidence intervals and credits are not actual settlements. Tests: `tests/test_ch03_outcome_audit.py`.

### Archived judge verdict replay

Run `python -m scripts.judge_replay_lab` from the repository root. This uses archived parsed verdicts and usage only, not live API calls or invoices; abstentions are counted separately from negatives. Output: `runs/judge-replay-C011.json`.

Chapter 3: `scripts/ch03_value_mix.py` demonstrates a synthetic, cohort-aligned incremental-value comparison and a descriptive definition-change bridge (`tests/test_value_mix.py`). Run from the CostLab root with `PYTHONPATH=. python scripts/ch03_value_mix.py`.

Chapter 3 incident planning: `PYTHONPATH=. python scripts/incident_reserve_lab.py` reproduces conditional Poisson mean/tail estimates and an exact rate interval. All severity and exposure assumptions are synthetic; not an accounting provision or fitted loss forecast.

### Chapter 3: as-of outcome ledger

`PYTHONPATH=. python scripts/ch03_cohort_ledger.py` replays a synthetic fixed-cost cohort at three recorded cutoffs. Conditional bounds are not confidence intervals; the lab does not infer source completeness or authenticate adjudications.

Chapter 3 calendar baseline: `PYTHONPATH=. python scripts/ch03_calendar_baseline.py`; explicit day-type scenario assumptions and missing-stratum rejection. Tests: `tests/test_calendar_baseline.py`.

### Chapter 4: stream and retry snapshot replay

`PYTHONPATH=. python scripts/ch04_meter_lifecycle.py` demonstrates producer-event deduplication, cumulative attempt revisions, retry linkage, unknown costs and independent expected-attempt gaps. The reducer is offline; it is not durable transport, authentication or invoice settlement. `tests/test_meter_lifecycle.py` also checks the legacy reconciliation zero-invoice discrepancy boundary.

Chapter 4 gateway exposure: `PYTHONPATH=. python scripts/ch04_gateway_exposure.py` reproduces synthetic conditional outage, cancellation and cache-prefix arithmetic, and reprices the archived stagger experiment. This is not a distributed reservation implementation or supplier-invoice validation. Tests: `tests/test_gateway_exposure.py`.

Chapter 4 attribution history: `PYTHONPATH=. python scripts/ch04_attribution_history.py` replays a synthetic retroactive mapping correction with separate knowledge cutoff and acceptance status, deterministic cent allocation and a distinct idle pool. Tests: `tests/test_attribution_history.py`. Day-grain complete snapshots are a teaching model, not an approval service or invoice settlement system.

### Chapter 4: conditional tag-drift model

From the CostLab root, run `PYTHONPATH=. python scripts/ch04_coverage_drift.py`.
The fixed-pool model applies loss of valid tags first and remediation second. Its
stationary target is not a deadline guarantee, accepted ownership forecast, or
cash saving. The recorded JSON is synthetic, with no provider calls.

Chapter 4 dated pool: `PYTHONPATH=. python scripts/ch04_dated_pool.py` (synthetic uniform daily pool, rational weights and deterministic cent conservation; not settlement or policy approval).

Chapter 5 scoped financial forest: `PYTHONPATH=. python scripts/ch05_scoped_runs.py` demonstrates deduplicated physical attempts, validated parent identity and unknown-cost counts. It is an offline snapshot teaching example, not a production completeness, authentication or settlement control.

### Session policy arithmetic (Chapter 5)

Run `PYTHONPATH=. python scripts/ch05_session_policy.py` from the package root for disjoint cold-start cache buckets, mandatory-recheck versus resampling economics, and archived usage/parsed-score replay. No live API calls or invoice claims. The legacy context_growth.py output is retained for provenance; the corrected model is session_policy.py.

### Chapter 5: held-out estimate diagnostics

Run `python scripts/ch05_prediction_audit.py` from the CostLab root. Replays 72 archived parsed estimate/task pairs with entire task families held out; reports WAPE, factor-of-two accuracy and output-token overhead, not full financial charges or spend limits. Replays 16 archived final rule answers using the original grader and the seeded session distribution; no new API calls. `tests/test_prediction_audit.py` covers validation and family separation.

### Chapter 5: cap policy and durable workflow economics

Run `PYTHONPATH=. python scripts/ch05_workflow_decisions.py`. Exact decimal scenarios compare expected outcome loss, recovery costs, incremental value, model polling, event wake-ups and separately billed retries. The assumptions are synthetic; the module does not implement a durable scheduler, causal inference or a distributed spending gate. The historical `memory_lab.py` remains unchanged.

Chapter 6 billing-evidence lab: `python scripts/ch06_billing_evidence.py` and `pytest -q tests/test_billing_evidence.py`. Synthetic revision replay and exact native-currency invoice residuals; external completeness, authentication, effective-dated rate selection and settlement are not implemented. The original FOCUS-shaped labs are historical subsets, not conformance certificates.

Chapter 6: `python -m scripts.ch06_period_evidence` (or `PYTHONPATH=. python scripts/ch06_period_evidence.py`) reproduces synthetic knowledge-cutoff and FX bridges and replays archived stop-reason records. Missing output quantities and reasons are explicit; these are observed subtotals/bounds, not invoice or completeness evidence.
