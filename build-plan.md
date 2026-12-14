# Build Plan: Multi-Agent SWE Harness

**Created:** 2026-10-18 · **Background:** `agent-swarm-reference.md` (§ refs below) · **Issues:** `scratch/issues/20261018-{1..4}-*.md`

> **Superseded (2026-10-19) by `prep-swarm-spec.md`:** subscription prep swarm + Prime Agent runs; no harness dev. Kept for reference.
>
> **Pivot (2026-10-19): Prime Agent first.** Phases 0–2 unchanged (oracle + Rust core are needed either way). Then run **Track A** (Prime Agent does the port, no harness code). Phases 3–7 below become **Track B**: build only the gaps Track A exposes.

## Locked decisions

| Area | Choice | Why |
|---|---|---|
| What we build | The **orchestrator** (tasks, leases, hierarchy, verify gate, merge, budgets, events). Not a new coding agent | Value is the swarm layer; agent loops are a solved problem (§7) |
| Worker loop | **pi** (RPC mode) for cheap models via OpenRouter, US-pinned. Fallback: ~200-line Python loop if pi footprint/routing fails Phase 3 gate | Minimal, multi-provider, headless, stateless |
| Strong roles | **`claude -p`** (API key) for T0 baseline, planner, reviewer. GPT-6 Luna as second-family reviewer | Best tooling; subscription OAuth not allowed for automation (§6.5) |
| Sandboxes | **Prime Sandboxes** (microVM). Local Docker for T0–T1. Borrow from prime-agent (MIT) as needed | Fits T4 in default quota (1,024 sandboxes / 4,096 vCPU); $0.092/sbx-h promo |
| Orchestrator host | Laptop T0–T2 → one EC2 box T3–T4 | Loops are I/O-bound; heavy CPU lives in sandboxes |
| State / telemetry | SQLite (WAL) live state; JSONL events + gz blobs; DuckDB post-mortems | No servers (§9) |
| Workload (placeholder) | **Scapy dissect/build → Rust**, differential oracle vs Python scapy. Swap-ins: Pygments, sqlglot | Machine oracle + 248 independent layer files + HN angle |
| Language | Python 3.12 asyncio for the harness | Matches Prime's stack and OpenAI-compatible clients |

## Interfaces (the only abstractions)

```python
# Every backend is swappable behind these three; nothing else gets an interface until it's needed twice.
class Sandbox:      create(image, cpu, mem_gib, network) / exec(cmd, timeout) / put(path, bytes) / get(path) / destroy()
def run_worker(task_spec, model, sandbox, budget) -> Handoff     # emits JSONL events as it runs
def verify(layer, rust_build_dir) -> VerifyResult                # oracle diff; the definition of "done"
```

`Handoff` (validated JSON, reject if fields empty, §4.4): `status`, `summary` (≤150 words), `files_changed`, `verifier_cmd`, `verifier_exit`, `concerns[]`, `decisions_made[]`, `deviations[]`.

## Budget by phase (derived; base / hard cap)

| Phase | Tokens | Sandboxes | Base | Cap |
|---|---|---|---|---|
| 0 Setup | — | — | $0 | $5 |
| 1 Oracle | — | ~$2 | $2 | $10 |
| 2 Rust core (interactive) | subscription | ~$1 | $1 | $10 |
| 3 T0 single agent | $14 (Sonnet + DeepSeek × 3 reps) | ~$1 | $15 | $40 |
| 4 T1 (5 agents) | $16 (3 reps) | ~$5 | $21 | $40 |
| 5 T2 (25) | $18 (2 reps) | ~$16 | $34 | $60 |
| 6 T3 (100) + 250 rehearsal | $24 + ~$3 | ~$33 + ~$6 | $66 | $120 |
| 7 T4 (1000) burst | $17 | $13 (ephemeral) – $45 (persistent) | $30–62 | $120 |
| **Total** | | | **~$170–200** | **~$405** |

Assumes §6.3 per-run token costs and `scratch/scripts/sandbox_costs.py` (2 vCPU / 4 GiB, 25% busy). Pessimistic tokens (10× output, 50% cache) are ~10× base, so caps and kill switches are not optional. Prime price after Dec 22 is unknown.

---

## Phase 0 — Setup and guardrails

**Goal:** accounts, keys and spend limits in place before any code runs.

- [ ] AWS: create scoped IAM user/role (CLI is currently root, per README); billing alarm at $50 / $150 / $300
- [ ] OpenRouter: API key with credit limit; confirm US provider pinning works (`provider.only`, `allow_fallbacks:false`) on DeepSeek-1017 + GLM-5.3-Flash
- [ ] Anthropic: API key, confirm Start tier; route $100 Max credit to API use (§6.5)
- [ ] OpenAI: API key for GPT-6 Luna (flex)
- [ ] Prime: account, CLI auth, confirm **sandbox region is US** and post-promo pricing
- [ ] Repo skeleton:
  ```
  harness/            # orchestrator (Python)
    events.py db.py sandbox.py workers/{pi.py,claude.py} verify.py
    orchestrator.py watchdog.py budget.py
  postmortem/queries.sql  postmortem/report.py
  scapy-rs/           # the Rust port (target repo)
  oracle/             # Python scapy golden generator
  runs/<run_id>/{events.jsonl,blobs/}   experiments.jsonl
  ```
- [ ] `.env` handling; secrets never in events or blobs

**Gate:** one `curl` per provider returns 200 from a US endpoint; billing alarm fires on a test threshold; `prime sandbox create/run/delete` round-trips.

---

## Phase 1 — Oracle first (verifier before agents)

**Goal:** a mechanical, trusted definition of "done" for one scapy layer. Nothing else proceeds until this catches bad ports (§4.5, §5 T0 gate).

- [ ] Sandbox image: pinned scapy version + Python, no network; push to Prime images
- [ ] Golden generator for **DNS** (then Ether/IP/UDP):
  - [ ] *Build cases:* random field values (seeded) → `bytes(pkt)` → `{fields, hex}` JSON
  - [ ] *Dissect cases:* packets from repo pcaps + Wireshark samples → `{hex, fields}` JSON (field names, values, layer stack)
  - [ ] Store as versioned golden files: `oracle/golden/<layer>/<case>.json`
- [ ] Comparator: Rust test binary reads golden files, reports `n_pass/n_fail` + first diff per case
- [ ] Fast mode (≤60 s, sampled cases) for worker loops; full mode for merge gate
- [ ] **Precision test:** seed ≥20 known-bad Rust variants (wrong endianness, off-by-one length, missing checksum, wrong default) and confirm comparator rejects them

**Tests:** golden generation is deterministic (same seed → same files); comparator passes on scapy's own round-trip.
**Gate:** catches ≥90% of seeded bad patches; fast mode ≤60 s; `verify` events emitted.

---

## Phase 2 — Rust core (you + Claude Code, interactive — not the swarm)

**Goal:** the hard, dynamic part of scapy (8.8k LOC core) designed by a strong model + human, so the swarm only ever ports layers. Planners never write layer code (§4.2); the core is the architecture they follow.

- [ ] Decide API style: scapy-like (`Ether()/IP()/UDP()`) vs idiomatic builders → record in decision log
- [ ] Core traits: `Field` (encode/decode, defaults, auto-compute), `Layer` (fields, bind rules, `post_build` for lengths/checksums), `Packet` (layer stack, `/` operator, dissect dispatch)
- [ ] Port by hand: Ether, IPv4, UDP — proves the traits; all pass Phase 1 oracle
- [ ] **Layer template**: one canonical example + checklist ("how to port a layer") → becomes the Field Guide (§4.8)
- [ ] Crate layout with one-way deps (`core` ← `layers-*` ← `contrib-*`) so layers can't touch core (Prime's crate split)
- [ ] Task manifest generator: scapy `layers/` + `contrib/` → task list with deps (bind_layers graph, topo order)

**Tests:** `cargo test` + oracle full mode green for the 3 hand-ported layers.
**Gate:** a fresh Claude Code session, given only the Field Guide, ports one new simple layer (e.g. NTP) to oracle-green without touching `core`.

---

## Track A — Prime Agent does the port (no harness code)

**Why:** prime-agent (MIT, Rust, checked 2026-10-19) already ships most of the orchestrator: `rlm.spawn` subagents, a **factory** skill (state machines of child agents: fan-out, `foreach` one child per item, bounded review/fix loops, joins, budgets/policies), daemon-backed sessions, `/autonomous` with turn/token/time budgets and quality gates, OpenRouter with `provider.only` / `allow_fallbacks` (US pinning), Anthropic/OpenAI API keys, and a Prime Sandboxes skill.
**Caveats:** factory ships disabled (`/factory on`) and its guide is fresh; README says it is **not a security sandbox** (run it in a VM/sandbox, never on your raw laptop); Continual Harness `/refine` mutates prompts/memories (disable for reproducible reps); log format, $ caps and multi-host scaling unknown.

### A1 — Single agent (T0)
- [ ] Install in a disposable VM/container; `models.json` with OpenRouter (DeepSeek-1017, GLM-5.3-Flash; `only` = US providers, `allow_fallbacks:false`), Anthropic, OpenAI
- [ ] Disable `/refine` / continual-harness writes for experiment runs
- [ ] Give it the Field Guide + oracle command as a quality gate; port DNS + 4 simple layers, 3 reps per model
- [ ] Same runs with `claude -p` Sonnet as the strong baseline (same layers, same oracle)
- [ ] Find where it logs (sessions, transcripts, `agent-observe` skill); write a small **exporter → §9.1 JSONL** so DuckDB post-mortems work
- [ ] Measure: success rate, $/layer (from OpenRouter usage), RSS per subagent, sandbox CPU busy %

**Gate:** runs on US-pinned models; every failure explainable from exported logs; $ per run attributable.

### A2 — Factory at 5 → 25 agents (T1–T2)
- [ ] Write a factory machine: `foreach` layer task → Implementer → oracle gate → Reviewer (Luna, clean context) → loop until approved (bounded) → merge state. Start from the bundled `builder` seed
- [ ] Task list from the Phase 2 manifest; worktree per implementer
- [ ] External **budget kill** (watch OpenRouter spend; `prime-agent shutdown`) since in-tool $ caps are unverified
- [ ] Run 5, then 25; record η, merge conversion, duplicate work, review reject rate

**Gate:** same as Phase 4/5 gates (beats T0 at ≤3× cost; η ≥ 0.5).

### A3 — 100+ (T3) and decision
- [ ] One EC2 box running the daemon; builds in Prime Sandboxes; 100 agents on `layers/`
- [ ] Note what breaks: daemon limits, merge throughput, 429s, observability gaps, cost control

**Decision:** if A3 passes the Phase 6 gate → keep Prime Agent, build only gap fillers (exporter, budget watchdog, multi-host split) and go to T4 with it. If not → Track B (Phases 3–7), reusing the oracle, core, factory machine design and A-track post-mortems as the spec.

---

# Track B — Own harness (only for gaps Track A exposes)

---

## Phase 3 — T0: single agent, full telemetry

**Goal:** one agent end-to-end through the harness with complete traces; strong and cheap baselines recorded (§5 T0, §10 E1).

- [ ] `events.py`: JSONL writer (schema §9.1), blob store (`sha256.gz`), `run_id`/`config_hash`
- [ ] `sandbox.py`: `LocalDocker` + `PrimeSandbox` backends behind one class
- [ ] `budget.py`: per-run $ cap from price table; hard kill outside the LLM (§4.11)
- [ ] `workers/pi.py`: drive pi over RPC; model + US provider pinning; map pi output → `llm_call`/`tool_call` events with `cost_usd`
- [ ] `workers/claude.py`: `claude -p` with hooks writing the same schema
- [ ] Handoff validation on task close
- [ ] `postmortem/queries.sql` (§9.3 queries 1, 2, 4, 6) + `report.py` → `postmortem.md`
- [ ] Runs (3 reps each, same layer set, e.g. DNS + 4 simple layers):
  - [ ] Baseline A: Sonnet 5.5 via `claude -p`
  - [ ] Baseline B: DeepSeek-1017 via pi
- [ ] Measure: success rate, $/layer, turns/h, **pi RSS per agent**, **sandbox CPU busy %**, cache-hit rate

**Tests:** unit tests for event schema, budget kill (simulate overspend), handoff rejection; one replay of a run's events produces the same post-mortem.
**Gate:**
- Every failure explainable from `postmortem.md` + blobs alone
- Budget kill fires in a deliberate test
- pi footprint × 1000 fits one EC2 box (else switch workers to the Python thin loop)
- Single-agent success on the layer set <~45% or too slow (else a swarm isn't justified on this task family; Kim's rule, §3)

---

## Phase 4 — T1: 5 agents (planner + workers + reviewer)

**Goal:** coordination primitives working at small scale; beat both T0 baselines (§5 T1, §10 E1).

- [ ] `db.py`: SQLite tasks table (deps, status, owner, `lease_until`), atomic claim, lease reaper (§4.1)
- [ ] Task states: created → ready → claimed → submitted → verified → merged / failed / expired / requeued
- [ ] Git: worktree per worker; one serial **merge agent** that rebases, runs oracle full mode, merges or rejects with findings (§4.6)
- [ ] Roles: planner (`claude -p` Sonnet, writes specs, no code) → 3 workers (pi/DeepSeek) → reviewer (Luna, clean context)
- [ ] Field Guide injection into every worker prompt; budgeted size (§4.8)
- [ ] Fresh restart at task boundary (§4.9)
- [ ] `watchdog.py`: tool loop, stuck/dead, runaway, premature-done detectors (§9.4)
- [ ] Load layer tasks from the Phase 2 manifest (~20 common layers)
- [ ] `experiments.jsonl` row per run (hypothesis, changed variable) — the reps loop (§9.5)

**Tests:** lease expiry requeues a killed worker's task; two workers never claim the same task (concurrency test); merge agent rejects an oracle-failing branch; each watchdog rule triggered by a scripted fake agent.
**Gate:** beats T0 baselines on layers passing, or equal pass rate in ≤50% wall-clock, at ≤3× T0 cost; no lost work; all failures explainable from logs.

---

## Phase 5 — T2: 25 agents (hierarchy)

**Goal:** hierarchy and decision ownership hold up; measure scaling efficiency η (§5 T2).

- [ ] Root planner (Sonnet) → 3 sub-planners (Haiku, fan-in ≤8) → ~17 workers; 3 reviewers; 1 merge agent (§4.2)
- [ ] Decision log table: each design question has one owner; workers can propose, not decide (§4.7)
- [ ] Message source tagging on anything passed between agents (§4.16)
- [ ] Mix workers: DeepSeek-1017 + GLM-5.3-Flash; 2 US providers each for 429 headroom
- [ ] Context caps: Haiku roles restart below ~90K tokens (>100K tier is 5×, §6.3)
- [ ] Post-mortem adds queries 3, 5, 7 (η, hot files, hub load) + MAST tagging of failed tasks
- [ ] Switch default sandbox backend to Prime
- [ ] Optional: one Prime Agent run on the same layer set as a comparison rep (§7)

**Tests:** kill switch via deliberate fault (e.g. inject a looping worker); sub-planner overload triggers rebalance.
**Gate:** η ≥ 0.5; conflicts/h flat or falling; $/merged layer ≤1.5× T1.

---

## Phase 6 — T3: 100 agents (infra limits)

**Goal:** find whether infra (sandboxes, merge throughput, 429s) or coordination limits scale before spending on T4 (§5 T3, §10 E3).

- [ ] Move orchestrator to one EC2 box (size from Phase 3 RSS data)
- [ ] 3 levels: root → ~10 sub-planners → ~66 workers; ~20 reviewers; 2–3 merge agents
- [ ] Sandbox mode decision from measured CPU busy %: persistent vs ephemeral-per-build (~3–4× cheaper on Prime); shared build cache (sccache) if ephemeral
- [ ] Merge queue throughput: batch merges, crate-level parallel merges (layers are independent)
- [ ] Provider spread: DeepInfra / Morph / OpenInference; auto-shift on 429/402 > 2%
- [ ] Spend-rate alarm (> 3× plan → kill) tested
- [ ] Work: remaining `layers/` (62 files)
- [ ] **250-agent rehearsal** (contrib subset, 15 min, low cap) before T4

**Tests:** fault injection: Prime sandbox failures, provider 429 storm (mock), merge conflict storm on a shared file.
**Gate:** η ≥ 0.7; 429 rate <2%; budget cap fires correctly; 250 rehearsal clean.

---

## Phase 7 — T4: 1000-agent burst (≤30 min)

**Goal:** embarrassingly parallel fan-out only; no worker-to-worker messages (§5 T4).

- [ ] Work: `contrib/` (186 files) + differential fuzzing (Rust vs scapy on pcap corpora; each fuzz shard = one task)
- [ ] Islands of 20–50 workers; aggregation tree fan-in ≤10; Haiku only for ~30 aggregators (Start-tier OTPM)
- [ ] Workers: DeepSeek-1017 flex + GLM-5.3-Flash + Luna flex verifiers
- [ ] Confirm Prime quota headroom (1,024 sandboxes) or request increase; ephemeral sandboxes preferred
- [ ] Hard cap $120; kill on spend rate, 429/402, or merge queue backlog

**Gate (terminal):** completion %, $/accepted layer, quality vs T3, 429/402 rate, p95 task latency all recorded in post-mortem.

---

## Phase 8 — Write-up

- [ ] Results: layers ported, oracle pass %, total $, agent-hours, wall-clock per tier
- [ ] Benchmark: Rust vs scapy dissect throughput on a fixed pcap set
- [ ] What broke at each tier (from post-mortems), with η curve
- [ ] Release `scapy-rs` (GPL-2.0) + harness; HN post

---

## Unresolved questions
- GPL-2.0 release OK for the port?
- Rust API style: scapy-like vs idiomatic (Phase 2 decision)?
- Prime sandbox region (US-only?) and post-Dec-22 pricing?
- pi: OpenRouter provider-routing passthrough, RSS per agent, many sessions per process?
- Does Prime Agent run on OpenRouter, or only Prime Inference?
