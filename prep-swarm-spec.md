# Spec: Subscription Prep Swarm → Prime Agent Scaling Runs (scapy → Rust)

**Created:** 2026-10-19 · **Issue:** `scratch/issues/20261019-1-subscription-swarm-preps-prime-agent-runs.md` · **Supersedes:** custom-harness phases in `build-plan.md`
**Math:** `scratch/scripts/scaling_math.py`, `scratch/scripts/sandbox_costs.py` (all $ figures derived; assumptions inline)

## 1. Intent

No harness development. Two stages:
1. **Prep swarm (left side):** ~10 agents running under your Claude and OpenAI subscriptions, coordinated via Mattermost, build everything Prime Agent needs: oracle, Rust core, Field Guide, task manifest, infra, the Prime Agent factory machine, the run queue and cost estimates.
2. **Scaling runs (right side):** Prime Agent on EC2 + Prime Sandboxes + GLM-5.3 fp8 on **Sail Research** (OpenRouter, US-pinned; no fp4) ports scapy layers at 5 → 25 → 100 agents, producing a **scaling curve** and a **full-port cost estimate**.

## 2. Decisions (from interview)

| Topic | Decision |
|---|---|
| Prep swarm runtime | Subscriptions, unmonitored. Per md issue, you tell **one Claude Code session** and **one Codex session** to "launch 5 subagents to do X"; repeat per issue |
| Where it runs | **EC2 dev box** (subscriptions logged in there; laptop stays clean) |
| Coordination | **Mattermost, full coordination**: all 10 subagents post status, claim work, hand off, and cross-review in channels (agent-chat conventions). Md issues in git stay the source of truth for specs and decisions |
| Work split | **By workstream.** Claude: oracle, Rust core, Field Guide, manifest. Codex: infra, Prime Agent setup, factory machine, run queue, watchdog, exporter. Each side reviews the other |
| Rust core | **Swarm proposes, swarm decides** via a mechanical **oracle bake-off** (§5) |
| Your role | **Gate approvals only** (§6) |
| Spend authority | **No fixed total. Budget raised ad hoc, one tier at a time.** Before each launch agents post a cost estimate for the tier plus the **productivity/cost curve** from runs so far (§7.1); you approve that tier's envelope |
| Reasoning effort | **High.** Quality comes before cost. 10K output tokens per turn is the planning case until T1 measures the real number |
| Run models | **GLM-5.3 fp8 on Sail Research via OpenRouter** ($0.50 / $1.505 / $0.119 per 1M tokens, in / out / cache read). US providers only, in `only` order Sail → Novita fp8 → Io Net fp8, with `allow_fallbacks:false`. **No fp4/nvfp4.** No endpoint lists bf16, and Z.ai itself serves fp8. Prime Inference (list price $1.40 / $4.40) is used only if it becomes cheaper |
| Top tier | **Stop at 100**, pending spend. Nothing beyond 100 until the scaling math (§8) is reviewed |
| Success | **Scaling curve** (η, $/layer, failure modes per tier) + **full-port cost estimate**: 62 core layers as the base, plus per-group estimates for contrib, TLS/ASN.1/crypto, and send/sniff/automata |

## 3. Architecture

```
EC2 dev box (on-demand, stop when idle)
├─ Claude Code session (Max sub) ── 5 subagents ─┐
├─ Codex session (Pro sub) ──────── 5 subagents ─┼─► Mattermost (docker-compose on the box)
├─ Mattermost server                              │    #coord  #claims  #handoffs  #reviews  #gates
├─ git: scapy-rs/, oracle/, infra/, runs/ (worktree per subagent)
└─ run queue: runs/queue/*.yaml → launcher (Codex-built script)
                    │
                    ▼
Prime Agent daemon (EC2 run box, separate) ──► GLM-5.3 fp8 @ OpenRouter (Sail → Novita → Io Net)
        │ builds/tests/oracle
        ▼
Prime Sandboxes (microVM, no network for oracle runs)
```

- **Dev box vs run box are separate.** Prime Agent says it is "not a security sandbox", so it never runs on the dev box where the subscription tokens live.
- **Mattermost:** 10 agents is below the ~16-agent point where chat coordination costs as much as the work it coordinates (reference §8). Use pull mode: agents read channels at task boundaries rather than on every post.
- **Codex networking:** Codex subagents share the parent's sandbox, so allow localhost network access for Mattermost.
- **Dev box size:** c7a.4xlarge (16 vCPU / 32 GiB) is enough for cargo builds plus 10 agents. Cost is about $0.8/h on-demand **[assumption, verify]**, so about $30 for ~40 h of prep.

## 4. Prep workstreams (each = one md issue, 5 subagents)

### Claude side
| # | Issue | Subagent split (5) | Output |
|---|---|---|---|
| C1 | **Oracle** | DNS build-case generator · dissect-case generator (pcaps + Wireshark samples) · Rust comparator crate · seeded-bad variants (≥20) · fast/full-mode runner + Prime image | `oracle/`, golden files, `verify` CLI, precision report |
| C2 | **Rust core bake-off** | 3 competing core proposals · 1 bake-off runner · 1 decision-record writer (§5) | Winning `scapy-rs/core`, `decisions/core.md` |
| C3 | **Field Guide + layer template** | Guide author · template layer (Ether/IP/UDP from winner) · NTP port from the guide only (validation) · manifest generator (bind_layers dependency graph, topological order) · LOC/difficulty tagger per layer | `FIELD_GUIDE.md`, `manifest.json` (layer, deps, LOC, group, difficulty) |

### Codex side
| # | Issue | Subagent split (5) | Output |
|---|---|---|---|
| X1 | **Infra** | Scoped IAM role (EC2 + S3, one region, no IAM/billing) · billing alarms $50/$150/$300 · run-box AMI/launch script · Prime account, image push, region + pricing check · teardown script | `infra/`, verified `create → run → destroy` |
| X2 | **Prime Agent setup** | Install on run box · `models.json` (GLM-5.3 via OpenRouter: `only` = [Sail Research, Novita, Io Net], `quantizations` = [fp8], `allow_fallbacks:false`; Luna/Sonnet reviewers via API key) · disable `/refine` (reproducible reps) · factory machine from the `builder` seed: `foreach` layer → implement → oracle gate → review loop (bounded) → merge · smoke test on 1 layer | `prime-agent/` config + `machines/scapy-port/MACHINE.md` |
| X3 | **Run queue + controls** | Run config schema + launcher · per-tier cost estimator (§8 formulas, live prices; compares OpenRouter US endpoints with Prime Inference and picks the cheaper one) · external budget watchdog (Prime/OpenRouter spend → `prime-agent shutdown`) · log exporter → JSONL schema (reference §9.1) · DuckDB post-mortem report | `runs/queue/`, `estimate.py`, `watchdog.py`, `export.py`, `postmortem.md` template |

**Cross-review:** each side's output gets one review pass from the other side's subagents, posted in `#reviews`, before its gate.

## 5. Rust core bake-off (mechanical decision)

1. Three subagents each propose a core (traits for Field / Layer / Packet, and the API style).
2. Each proposal ports **Ether, IPv4, UDP, DNS**.
3. Score, in priority order:
   1. Oracle pass % (full mode).
   2. A fresh subagent ports **NTP** using only that proposal's Field Guide draft. Score is pass/fail plus turns used.
   3. Dissect throughput on a fixed pcap.
4. Highest score wins. The decision record captures the scores, the losing designs, and a rationale under 200 words.
5. Ties: the other model family's reviewer breaks the tie.

## 6. Your gates (approval only)

| Gate | You approve | Evidence agents must post in `#gates` |
|---|---|---|
| G1 Oracle | Oracle is trustworthy | ≥90% of seeded-bad variants caught; fast mode ≤60 s; determinism check |
| G2 Core | Bake-off result | Score table + decision record (you confirm; you don't pick) |
| G3 Infra | Infra ready (no run spend yet) | IAM policy diff, alarm test, Prime round-trip, run-box teardown proof |
| G4 First paid run | T1 envelope + launch | T1 cost estimate (§8, at high effort), factory smoke test passed on 1 layer, watchdog kill tested |
| G5 Next tier | Next tier's envelope (ad hoc) | **Productivity/cost curve** (§7.1) updated with the last run, the post-mortem, and a next-tier estimate built from *measured* $/layer and output per turn |

## 7. Run plan (right side)

| Tier | Agents | Work | Reps |
|---|---|---|---|
| T1 | 5 | ~20 most common layers (Ether, IP, TCP, UDP, ICMP, IPv6, DNS, DHCP, ARP, …) | 2 |
| T2 | 25 | Remaining simple + medium core layers | 1–2 |
| T3 | 100 | Rest of the 62 core layers (only after G5 and the §8 review) | 1 |

**Measured per run:** output tokens per turn at high effort, layers oracle-green, $/layer (tokens + sandboxes), output tokens per turn (GLM's reasoning length), η = throughput(N) / (N × T1 per-agent throughput), merge conversion, review reject rate, 429s, and failure tags (MAST).

### 7.1 Productivity/cost curve (the artifact behind every budget decision)

Regenerated automatically after every run by X3's post-mortem script into `runs/curve.csv` and `runs/curve.md`, and posted to `#gates`.

| Column | Definition |
|---|---|
| `run_id`, `tier`, `N` | Run, tier, concurrent agents |
| `wall_h`, `agent_h` | Wall-clock hours; agent-hours |
| `usd_tokens` (by provider), `usd_sandbox`, `usd_total` | Actual spend: OpenRouter-reported cost per call, plus Prime billing |
| `out_tok_per_turn` | Mean output tokens per turn, reasoning included |
| `layers_green` | Layers newly merged and oracle-green this run |
| **`usd_per_layer`** | `usd_total / layers_green`. The cost axis |
| **`layers_per_hour`** | `layers_green / wall_h`. The productivity axis |
| `eta` | `layers_per_hour / (N × T1 layers per agent-hour)`. Scaling efficiency |
| `marginal_usd_per_layer` | Δ$ / Δlayers versus the previous tier, at equal wall-clock |
| `usd_per_kloc` (by difficulty bucket) | Feeds the §9 full-port re-estimate |
| `proj_full_port_usd` (per group) | Measured `usd_per_kloc` × group kLOC |

**How to read it at G5:**
- Go up a tier if `layers_per_hour` grows with N (η ≥ 0.5) and `usd_per_layer` stays within about 1.5× of T1.
- Stop or fix if adding agents raises `usd_per_layer` without raising `layers_per_hour`; that's coordination overhead.

## 8. Scaling math (prior; replace with measured values after T1)

Assumptions: 60 turns/h, 30K context, 90% cache hit, run lengths T1/T2 4 h and T3 2 h, every agent on GLM-5.3, Prime Sandboxes $0.092/sbx-h (promo until Dec 22).
- **Target:** Sail Research fp8, $0.50 / $1.505 / $0.119 per 1M tokens (in / out / cache read).
- **Backups (fp8, US-HQ):** Novita $0.70 / $2.20 / $0.13; Io Net $0.49 / $2.60 / $0.19.
- **List price, for comparison:** $1.40 / $4.40 / $0.26. This is what Prime Inference, Together, Fireworks and others charge. GLM-5.3 defaults to **max reasoning effort**, so output per turn is the main cost driver.

**$ per run, tokens (sandboxes in last column):**

| Tier (agent-h) | Sail fp8, 1K out | 3K out | 10K out | Novita fp8, 3K out | List price, 3K out | Sandboxes |
|---|---|---|---|---|---|---|
| T1 (20) | 7.5 | 11 | 24 | 15 | 29 | 1.8 |
| T2 (100) | 37 | 55 | 119 | 73 | 147 | 9.2 |
| T3 (200) | 75 | 111 | 237 | 147 | 293 | 18 |
| **Ladder** (T1 × 2 + T2 + T3) | **127** | **188** | **403** | 249 | 498 | 31 |

**What this means:**
- **Planning case is high effort, 10K output:** about $24 for T1, $119 for T2 and $237 for T3 per run, plus sandboxes. The whole ladder is about $435.
- **If high effort averages closer to 3K output:** the ladder is about $220. T1 measures which it is, and G5 re-estimates.
- **The envelope is approved per tier, so the decision points are:** about $50 for T1 × 2, then about $130 for T2, then about $255 for T3.
- **Failover to Novita costs about 1.3× more,** and to list-price providers about 2.6×. Track which provider actually served each request (the `provider` field per call).
- **Levers, with effort fixed at high:** run length, agent count, whether planners and reviewers use GLM or a cheaper model, and retry and turn caps.

## 9. Full-port cost estimate (prior)

Method:
- **Prior:** Carlini's anchor of ~2B input + 140M output tokens per ~100k Rust LOC, which works out to 20M input + 1.4M output tokens per kLOC. Assumes Rust LOC ≈ Python LOC, 90% cache hit, and a 0.5–3× range.
- **Calibration:** after T1/T2, replace the prior with **measured $/kLOC by difficulty bucket**, then re-estimate.
- **Uncertainty:** Prime's own rewrite used 193B tokens, so tokens per LOC can be far higher than Carlini's anchor.
- **High reasoning effort:** if it triples output tokens, Sail's cost rises from $5.25 to about $9.5 per kLOC. That puts core layers at about $680, contrib about $885, TLS + ASN.1 about $200, and send/sniff about $130. Treat the table's upper half as more likely.

| Group | Python kLOC | Sail fp8 $ (range) | Novita fp8 $ | List price $ |
|---|---|---|---|---|
| **Core layers (base)**, 62 files | 71.6 | **376** (188–1,128) | 488 | 977 |
| Contrib, 186 files | 93.5 | 491 (245–1,473) | 638 | 1,276 |
| TLS + ASN.1 + crypto | 21.4 | 112 (56–337) | 146 | 292 |
| send / sniff / automata + arch | 13.5 | 71 (35–212) | 92 | 184 |
| *Extra layer pkgs (msrpce, windows)* | 19.1 | 100 (50–300) | 130 | 260 |

**Caveats by group:**
- **Core framework** (15k LOC) is built in prep on subscriptions, so it isn't in these numbers.
- **TLS/crypto** is harder to check against the oracle, because random fields and keys need fixed seeds.
- **send/sniff/automata** needs raw sockets and privileged networking. It can't run in sandboxes with networking off, so building a reliable checker for it would cost extra beyond the estimate.

## 10. Risks

| Risk | Mitigation |
|---|---|
| Subscription terms: 2 sessions × 5 subagents, unmonitored, could be read as non-"ordinary" use; enforcement "without prior notice" | Keep it to 2 interactive sessions that you start per issue; no headless OAuth; API keys for anything scripted |
| 5-hour usage windows exhausted by 10 subagents | Stagger the Claude and Codex issues; size issues to fit one window |
| Mattermost chatter grows | Pull mode, digest per issue, cap posts per agent |
| Prime Agent factory is opt-in and newly documented | X2 smoke test on 1 layer before G4 |
| `/refine` changes prompts between reps | Disabled in X2; config hash recorded per run |
| High effort makes output long and costly | Intentional. The watchdog kills on **spend rate** (> 1.5× the tier estimate per hour) and on loops, not on output length |
| US-only: Prime Sandbox region unknown; Sail is US-HQ (datacenter not listed) | X1 verifies before G3; if a US datacenter is required, GMICloud fp8 costs about 1.9× Sail |
| Sail capacity or speed under 100 agents (no published speed numbers) | Novita and Io Net in the `only` list; T2 measures the 429 rate and time to first token per provider |
| Prime sandbox promo ends Dec 22 | Front-load runs; re-price at G5 |

## 11. Unresolved questions
- Can GLM-5.3's reasoning effort be set through OpenRouter on Sail's endpoint?
- Will Sail hold up under 100 concurrent agents? Its speed isn't published, and Novita and Io Net are the backups.
- Should Mattermost run on the dev box itself, or should your existing laptop server be tunnelled in?
- Should msrpce/windows (19k LOC) count as core layers or as a separate group?
