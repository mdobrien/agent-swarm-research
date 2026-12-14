# Agent Swarms: A Reference for a Solo Builder

*From one laptop to a 1000-agent burst on $300–500. Synthesized 2026-10-18 from `reports/01–08`, `data/openrouter/`, `README.md` and the two agent-chat skills. No new web research was done; facts that are missing from those inputs are marked **[gap]** or **[assumption]**.*

**Tags.**
- **[CR]**: reported by the company or authors.
  - arXiv preprints are author-reported, so they count as [CR] too.
- **[IV]**: independently verified.
  - This covers peer-reviewed venues, public repos or data that anyone can inspect, outside replication, and third-party measurement.
  - It also covers prices I re-read in `data/openrouter/`.
- **[2nd]**: from secondary coverage only, or from a search snippet.

Derived numbers carry `derived:` with their assumptions. URLs are reference-style links, resolved in the **Sources** list at the end. Every URL comes from the reports.

**Scope.** Agent design and operations only. Security research is out of scope.

---

## 1. TL;DR

1. **Start with one agent, and add agents only for decomposable work that one agent does badly.**
   - In the largest controlled study, the mean multi-agent effect is **−0.3%** vs a single agent [CR, [kim]].
   - Returns turn flat or negative once the single agent scores above about **45%** [CR, [kim]].
   - Sequential tasks lose **39–70%** [CR, [kim]].
   - Every public swarm success had an unusually clean verifier [CR, [cog-works]].
2. **The verifier sets the ceiling. Build it and measure its precision before you scale.**
   - Carlini's verdict: "the verifier must be nearly perfect" [CR, [carlini]].
   - Even good verifiers leaked:
     - Prime's parity suites only covered what they exercised [CR, [prime]].
     - Bun passed 100% of its tests and still had 19 regressions after merge [CR, [migr]].
     - OpenAI's Lean proof compiles but does not match the paper [IV critique, [ns-lost]].
3. **Coordinate through state, not chat or locks.** Use a task table with leases, git, and file artifacts.
   - Cursor's lock-guarded shared file made 20 agents run at the throughput of 2–3 [CR, [cur-jan]].
   - Chat-style coordination collapses near 100 agents:
     - Silo-Bench success fell to **18%** at N=100 [CR, [silo]].
     - AgentsNet dropped to near zero at 100 agents [CR, [agentsnet]].
   - derived: the Mattermost skill's wake-on-every-post pattern costs more than the work itself above about **16 agents** (§8).
4. **Use a hierarchy with bounded fan-in.** Planners don't code, workers don't talk to each other, and each design decision has exactly one owner.
   - This shape held at hundreds of agents: Cursor [CR, [cur-feb]] and Prime at 2,209 agents [CR, [prime]].
   - At large N the bottleneck is **merging, not generating**: merge conversion falls from 0.21 to 0.07 at N=512 [CR, [elites]].
5. **Tier models by role.**
   - Cursor: a frontier planner with cheap workers cost **$1,339**, vs **$10,565** with a frontier model everywhere [CR, [cur-jul]].
   - On your candidate worker models a working agent-hour costs about **$0.03–0.06** (DeepSeek V4.1-Flash-1017, GLM-5.3-Flash, Haiku 5.5, GPT-6 Luna), vs **$1.12** for a Sonnet 5.5 planner.
     - derived: 60 turns/h, 30K context, 90% cache hits, 1K output (§6).
   - **What actually moves the cost** is reasoning-output length (GLM-5.3 defaults to max effort), planner model choice, Haiku's >100K-token price tier, and runaway loops. Worker token price matters much less.
6. **1000 agents fits the budget only as a ≤1 h burst of independent tasks.** Infrastructure binds before token price does:
   - 224 EC2 vCPU (96 on-demand + 128 spot) [README].
   - Anthropic Start tier output cap of 400K tokens/min per model [CR, [ant-rl]].
   - Provider 429s and OpenRouter's in-flight spending budget [CR, [or-limits]].
7. **Your $100 subscriptions can't run the swarm.**
   - Anthropic's terms ban automated access to subscriptions [CR, [ant-terms], [cc-legal]].
   - OpenAI's docs say to use API keys for `codex exec` [CR, [codex-ni]].
   - What they're good for:
     - your own interactive design and post-mortem work;
     - Max 5x's **$100/month of API credit**, which works for the API and Agent SDK but not for Claude Code [CR, [ant-credits]].
8. **Instrument from tier 0.**
   - Log every LLM call, tool call, task transition and message to JSONL, query it in DuckDB, and run a fixed post-mortem after every run. Change one variable per rep.
   - Cursor mined timestamped logs to find contention [CR, [cur-feb]]. Prime kept a 144+ record experiment ledger [CR, [prime]].

---

## 2. What people have done

### 2.1 Summary table

All headline scale figures are self-reported. Where the reports disagree, both values are shown.

| Effort (date) | Peak agents | Tokens | Disclosed cost | Wall-clock | Verifier / oracle | Cred. |
|---|---|---|---|---|---|---|
| OpenAI Navier–Stokes (2026-09) [ns-vb] [ns-wiki] [ns-cellcog] | ~10,000 concurrent; Euler pilot ~100 (one report says ~1,000 [2nd], [ns-xeno]) | ~130B output (NS); ~300B across all problems; 2.7M / 4.9M messages | None. "Emphatically in the millions." Estimates: $2M–$22.5M (01), $10–40M (02), ">$40M" headline (04, [ns-ls]) | ~88 h (Sep 1 → Sep 5); +17 h Lean | Lean (GPT-6 Astra) + Comparator; statement fidelity disputed [ns-lost] | [CR]; Lean builds [IV] [ns-lean]; critique [IV]; Clay lists it "active" [ns-clay] |
| Prime Intellect Rust rewrite (2026-10-09) [prime] | 2,209 total (1,981 rewrite + 228 hill-climb); 100+ concurrent per 8-core node | 228.70B (192.99B + 35.70B); 16,758 inter-agent msgs | None | >2 weeks + 3 days, then weeks of polish | Differential TS↔Rust parity (TUI frames, transcripts, protocol), adversarial reviewer on a different model, fresh-sandbox verifier | [CR]; repo [IV] [prime-repo] |
| Cursor FastRender (2026-01) [cur-jan] [cur-sw] | "Hundreds" (blog); ~2,000 concurrent, ~300/machine (interview) | "Trillions" | None | ~1 week | Judge per cycle; CI (red at announcement) | [CR]; built by Willison [IV] [cur-sw-build] |
| Cursor self-driving codebases (2026-02) [cur-feb] | "Several hundred" per run | 10M tool calls / week | None | 1 week | ~1,000 commits/h; green branch plus fixup pass | [CR] |
| Cursor model economics (2026-07) [cur-jul] | Old run hot file hit by 1,173 agents | Workers ≥69% of tokens (usually >90%) | **$1,339** (Opus 4.8 planner + Composer 2.5 workers) vs **$10,565** (GPT-5.5 everywhere) | 4 h cutoff | Hidden sqllogictest | [CR] |
| Carlini C compiler (2026-02) [carlini] | 16 | 2B in / 140M out; ~2,000 sessions | **Just under $20k** | ~2 weeks | GCC torture suite (~99%), GCC as oracle plus delta debugging | [CR]; repo issues [IV] [ccc-issue] |
| Bun Zig→Rust (2026) [migr] | "Dozens" [2nd] [bun-tz] | 5.9B uncached in + 690M out | **≈$165k** | <2 weeks (11 days [2nd]) | 100% of existing tests; 2 adversarial reviewers + tie-breaker; 19 regressions after merge | [CR] |
| Krieger Py→TS port (2026) [migr] | "Hundreds" | ~27M | None | A weekend | 8 phase gates, 3 review rounds, per-command parity diff; ran 3×, first 2 discarded | [CR] |
| Anthropic Research system (2025-06) [ant-research] | 3–5 parallel subagents (10+ for complex) | ~15× chat tokens | — | Not reported | LLM judge (0–1 rubric) + CitationAgent | [CR] |
| Anthropic Riemann-zeta (2026-08) [riemann] | ~60 subagents | ~31M output; 2,400 shell commands | None | ~1.5 days (phase 2) | Peer re-proof, thousands of numerical checks, novelty check (54 papers), Lean comparator, external referees | [CR] + external review [IV] |
| Anthropic Fermat (FLT) Lean (2026-09) [flt] | "Several dozen" | ~6B output | ~$300k reported | 11 days | Lean, standard axioms, no `sorry`; reviewed by Buzzard | [2nd], lightly checked (01) |
| Kimi Agent Swarm / PARL (2026) [kimi-blog] [kimi-help] | 100 (K2.5) → 300 (K2.6) subagents | 1,500 → 4,000+ steps | "Several times" normal credits | Not reported | Task-outcome reward | [CR] (product ceilings) |
| AlphaEvolve (2025-05) [ae-paper] | Async sampler/evaluator pool (no agent count) | — | — | Not reported; Klarna ran ~6,000 candidates over 3 weeks [ae-infoq] | Automated evaluator cascade; up to ~100 compute-h per candidate | [CR]; Tao et al. [IV] [ae-tao] |
| Google co-scientist (2025-02) [cosci] | 6 specialist types on a worker queue | — | — | — | Elo tournament (not ground truth); partial wet-lab validation | [CR], partly [IV] |
| Kosmos (2025-11) [kosmos] | ≤10 tasks per cycle; ~200 rollouts | — | — | ≤12 h | Every claim cites a notebook or paper; experts rated 79.4% of statements accurate | [IV] (expert rating) |
| Sakana AI Scientist (2026-03) [sakana] | Parallel tree search | — | — | — | 5-review ensemble (69% balanced accuracy) | [CR]; workshop review [IV] |
| Cognition / Devin (2025–26) [cog-dont] [cog-works] | Manager plus a few children | — | — | — | Clean-context reviewer (~2 bugs/PR, 58% severe) | [CR] |
| Gas Town, Yegge (2026-01) [gastown] | "Dozens" | — | "Thousands $/month" | Continuous | Refinery merge queue | [CR]; critiques [2nd] |
| Purdue "swarms as researchers" (2026-09) [purdue] | Off-the-shelf coding swarms | — | $800/mo subscriptions vs >$15k at metered rates | — | Lean, with shortcut and axiom audits | [CR] |

**Where the a/b reports disagree on case-study facts.**
- **Cursor peak concurrency.** "Hundreds" or "several hundred" in the blog posts, ~2,000 in the Willison interview (02 vs 03).
- **Prime cold-start speedup.** 14.18× in the prose vs 13.22× in the table (03). The comparison also excludes inference [prime-rw].
- **Navier–Stokes.** Euler pilot of ~100 agents (OpenAI, via VentureBeat) vs ~1,000 (New Scientist, via Xenospectrum). Paper length ~100 vs ~165 pages. Cost estimates span an order of magnitude (01, 02, 04).
- **Navier–Stokes organization.** 04 quotes OpenAI's Knight: agents came from multi-agent RL and chose their own organization [ns-ls]. 01 cites Fortune: a large human team steered the approach [ns-fortune]. Both can be true. Neither is detailed.

### 2.2 Case studies

**OpenAI Navier–Stokes.**
- **Primitives:**
  - **Islands.** Groups could message only inside their own group [CR, [ns-cellcog]].
  - **Diversity by framing.** Each group got a different version of the problem statement: A/B aimed to prove smoothness, C/D to disprove it [CR, [ns-cellcog]].
  - **Periodic merge.** Codex merged the best intermediate insights from each group and fed them back as prompts. This was the only cross-group channel [CR, [ns-cellcog]].
  - **Pilot, then reallocate.** ~100 agents ran ~50 h on easier problems, unexpectedly settled the unforced Euler case, and compute was then "poured" into Navier–Stokes [CR, [ns-bnn]].
  - **Mid-run checkpoint swaps** to a model that was still training [CR, [ns-wiki]].
  - **Cached web snapshot** instead of the live internet [CR, [ns-vb]].
- **What broke:**
  - The Lean statement doesn't match the natural-language proof. One example: C^{m+5} in Lean vs C^{m+4} in the paper [IV critique, [ns-lost]].
  - The provenance dispute can't be settled because no human-steering logs exist [ns-wiki].
  - Dead ends were discarded. Tao calls this the loss of where insight lives [2nd, [ns-fortune]].
- **Lessons:**
  - Islands with one summarizing merge channel scaled to 10k agents.
  - Audit what a formal verifier is checking (the statement), not only that it passes.
  - Log steering and dead ends.

**Prime Intellect, Prime Agent rewritten in Rust.**
- **Primitives:**
  - Root agent writes no code and keeps a topologically sorted task list.
  - Each task runs a state machine: Planner (spec, TS ground truth, parity verifier) → Implementer (own worktree) → adversarial Reviewer (different model, separate context) → Verifier (fresh microVM sandbox). Failures loop back to the Implementer [CR, [prime]].
  - One PR per feature, merged only after review and verification both pass.
  - 9 crates with a one-way dependency graph enforced by Cargo.
  - Orchestration on **two 8-core CPU nodes holding 100+ subagents each**. Builds were offloaded to 10,000+ microVM sandboxes [CR, [prime], [prime-sbx]].
- **What broke:**
  - Parity suites "only verified the behavior they exercised". Dogfooding and beta traces caught the rest [CR].
  - Humans still found problems and reviewed all results.
  - Not disclosed: cost, the task-store format, conflict handling, reviewer model names.
- **Lessons:**
  - Separate generation from verification, across different models.
  - Give hill-climbs **no numeric target**, because a threshold becomes a stopping point [CR].
  - Orchestration is cheap on CPU. derived: ≤0.08 cores per agent (16 cores / 200+ agents).

**Cursor (3 posts).**
- **Jan, "Scaling long-running autonomous coding"** [cur-jan]:
  - Flat peers sharing a lock-guarded file failed. Locks were held too long or never released, and **20 agents ran like 2–3**.
  - Optimistic concurrency was more robust but agents became risk-averse and churned.
  - Fix: planners and recursive sub-planners, isolated workers that don't coordinate, and a judge each cycle with a fresh start.
  - The integrator role was **removed as a bottleneck**.
  - "Prompts matter more" than the harness [CR].
- **Feb, "Towards self-driving codebases"** [cur-feb]:
  - Requiring every commit to be green serialized the swarm. Cursor accepted a small stable error rate plus a separate green branch with a fixup pass.
  - Hotspots: disk I/O ("many GB/s"), git and Cargo locks. Splitting into crates gave "multiple times more throughput".
  - Other failures: vague specs, missing timeouts, leaks, deadlocks, unwanted dependencies.
  - Every message and action was logged with timestamps and mined afterwards [CR].
- **Jul, "Agent swarms and the new model economics"** [cur-jul]:
  - The new harness cut merge conflicts from >70,000 to <1,000. Conflicts on the hottest file fell from 7,771 to 47.
  - New primitives:
    - Each design question has one owning subtree, which prevents split-brain.
    - Shared design docs with compile-checked references, plus a reconciler agent.
    - A neutral merge agent.
    - Megafile flags that block commits until the file is split.
    - "Licensed intentional breakage" of core code, with a comment.
    - Stacked review lenses decorrelated by model and transcript access.
    - A self-authored **Field Guide** injected into every agent under a line budget.
  - A custom VCS reached ~1,000 commits/sec vs ~1,000/h on git.
  - GPT-5.6 Sol was swapped out: 02 says for "runaway spirals", 03 says for being too sensitive to emphasized wording, with the spiral attributed to the old Grok run (68k commits in 2 h) [CR].
- **Credibility:** CI was failing at announcement [IV, [cur-sw-build]]; The Register reported an 88% CI job-failure rate and the CEO saying it "kind of" works [2nd, [cur-reg]]. The project depends on Servo components (html5ever, cssparser) and Taffy, against the from-scratch goal; Lin says the agents chose them [IV dependency list / 2nd, [cur-hn] [cur-lin]].

**Carlini's C compiler.**
- **Primitives:**
  - A bash `while true` loop relaunching Claude Code, one Docker container per agent, a bare upstream repo [CR, [carlini]].
  - **Lock files in `current_tasks/`**: git push races break ties between claims.
  - No orchestrator and no messaging. Specialist agents for dedup, performance, design critique and docs.
  - A `--fast` deterministic 1–10% test sample per agent.
  - Terse output with greppable `ERROR` lines.
- **What broke:**
  - All 16 agents hit the same kernel bug and overwrote each other's fixes, until GCC became an oracle that split the work by file.
  - Late regressions forced stricter CI.
  - "Hello world" failed outside the harness (missing `stddef.h`) [IV, [ccc-issue]].
- **Lessons:**
  - Parallelism comes from independent failing tests.
  - When the work is monolithic, use an oracle to split it.
  - Keep progress files, because every container starts cold.

**Bun and Krieger ports (Anthropic migration playbook)** [migr].
- **Primitives:**
  - Build a "strong judge" first and validate it on broken code.
  - Write a rulebook.
  - Run a throwaway stress-test migration.
  - Then run a mechanical, resumable queue: compile-fix → run → parity [CR].
  - Bun: smaller models implement and larger models review. Two adversarial reviewers, with a third breaking ties. **One build daemon is the only process allowed to rebuild**, and it batches fixer patches [CR].
  - Krieger: 8 phase gates and per-command parity diffs. **The full migration ran 3×, and the first two outputs were thrown away** [CR].
- **What broke:** Bun had 19 regressions after merge despite 100% of tests passing [CR].
- **Lesson:** "fix the process (loop) that produced the code", not the code.

**Anthropic Research system, Riemann run and harness post.**
- **Research system** [ant-research]:
  - Opus lead with Sonnet subagents, +90.2% over single-agent Opus on an internal eval [CR].
  - Token usage explains 80% of performance variance on BrowseComp.
  - Early failures: 50 subagents spawned for simple queries, endless searches, and agents "distracting each other with excessive updates".
  - Fixes: effort-scaling rules in the prompt (1 agent / 2–4 / 10+), and a delegation spec per subagent (objective, output format, tools, boundaries).
  - Operations: write outputs to the filesystem and pass references back; resume from checkpoints; rainbow deploys.
  - Synchronous subagents remain a bottleneck [CR].
- **Riemann** [riemann]:
  - ~650 ideas failed in phase 1. In phase 2 one coordinator ran ~60 subagents.
  - Roles that emerged: 2 key-idea agents, 13 feeders, 30 failures, 13 validators, 2 writers.
  - Output is **heavy-tailed**: ~3% of agents produced the core result and ~22% did verification [CR, with external referees].
- **Harness post** [harness]:
  - Planner → generator → **separate skeptical evaluator**, with negotiated "sprint contracts" that define done.
  - Self-evaluation "talked itself into approving" bugs.
  - Harness parts go stale as models improve, so re-test them on each new model [CR].

**Kimi PARL** [kimi-blog] [kimi-paper].
- **Design:** only the orchestrator is RL-trained; subagents are frozen. Reward r = λ₁·r_parallel + λ₂·r_finish + r_perf, with both λ annealed to 0 [CR].
- **Named failures:**
  - **Serial collapse:** the orchestrator does everything itself.
  - **Spurious parallelism:** it spawns many low-value subagents.
- **Metric:** **Critical Steps** = Σ(orchestration overhead + slowest subagent). More subagents help only if they shorten the critical path.
- **Claims:** 3–4.5× fewer critical steps and up to 80% lower runtime [CR, internal].
- **Cost and fit:** swarm mode costs "several times" the credits, and it isn't worth it for tasks a single agent finishes in minutes [2nd, [kimi-decoder]].
- **Lesson:** track the critical path, not total steps. An untrained orchestrator will either serialize or over-spawn, so write the rules into the prompt.

**AlphaEvolve** [ae-paper] [ae-tao].
- **Primitives:**
  - An evolutionary program database: MAP-Elites plus islands.
  - A prompt sampler that includes parent programs and their scores.
  - Flash for breadth and Pro for depth.
  - Diff edits.
  - An **evaluator cascade**: cheap filters first, harder tests only for survivors, optional LLM-graded soft criteria.
  - Asynchronous and tuned for throughput [CR].
- **What broke:**
  - The search is "very good at finding exploits" in the scorer: loose tolerances, floating-point errors, inadmissible inputs. The fix was exact or interval arithmetic.
  - Cheap LLM verifiers were stochastic and easy to exploit.
  - Some "new" results were already published [IV, Tao et al.].
- **Lesson:** it only works where an automated evaluator exists, and you have to red-team the evaluator itself.

**Co-scientist, Kosmos, Sakana.**
- **Co-scientist** [cosci]:
  - A Supervisor fills a worker queue for Generation, Reflection, Ranking, Evolution, Proximity and Meta-review agents.
  - Ranking is an Elo tournament, which is self-referential and not ground truth.
  - Some AML drug-repurposing candidates were validated in cell lines [CR, partly IV].
- **Kosmos** [kosmos]:
  - A **structured world model** acts as a blackboard. Each cycle runs ≤10 tasks, summarizes them into the model, and proposes the next tasks.
  - Experts rated statement accuracy [IV]: data analysis 85.5%, literature 82.1%, **interpretation and synthesis 57.9%**.
  - Runs don't converge on the same findings.
- **Sakana** [sakana]:
  - Agentic tree search plus a 5-review ensemble.
  - Known problems: hallucinated citations and duplicated figures [CR].
- **Lesson for research swarms:** synthesis is the weakest link. Require a citation on every claim and grade by statement type.

**Cognition** [cog-dont] [cog-works].
- **2025:** "actions carry implicit decisions". Parallel subagents built a Flappy Bird with mismatched styles.
- **2026, what works:**
  - Writes stay single-threaded.
  - Add agents for intelligence, not actions: clean-context reviewers find ~2 bugs per PR, 58% of them severe [CR].
  - "Smart friend" escalation to a larger model.
  - Manager–child delegation over MCP.
- **What doesn't work yet:** parallel-writer swarms, and managers that over-prescribe or assume shared state with children.
- **Lesson:** demo-scale wins had "simple, verifiable success criteria".

**Gas Town** [gastown] [gastown-yegge] [beads].
- **Roles:** Mayor (never codes), Polecats (disposable workers), Witness (supervisor), Refinery (merge queue), Deacon and Dogs (maintenance).
- **State:** **Beads** are JSON work items stored in git, so sessions are disposable while identity and work persist [CR].
- **What broke:** an unreliable Mayor, ad-hoc design, token burn. Scale was "dozens" of agents at "thousands $/month" [2nd].
- **Lesson:** keep work state in git or a DB, never in a session.

---

## 3. What the literature says

### 3.1 Scaling and failure papers

| Paper | Claim | Key numbers | Practical implication |
|---|---|---|---|
| Kim et al., *Towards a Science of Scaling Agent Systems* [kim] [CR; v3 Apr 2026] | Whether multi-agent beats one agent depends on task fit | 260 configs, 6 benchmarks. Mean MAS effect −0.3% (σ 37.5%). Finance +80.8%; PlanCraft −39 to −70%; SWE-bench −2 to −15%. Returns flat or negative once the single agent is ≥45% (β=−0.236, p=0.004). Token overhead +58% (Independent) to +515% (Hybrid). Turns T=2.72·(n+0.5)^1.724. Error amplification 17.2× (Independent) vs 4.4× (Centralized). Messages saturate at 0.39/turn. Tool-heavy tasks hurt MAS (β=−0.096) | Default to a single agent. Use a centralized setup with a verifier only for parallel work where the single agent is weak. Budget 3–6× tokens for coordination |
| Cemri et al., MAST [mast] [CR; 1,600+ traces, κ=0.88] | Most failures come from spec, termination and verification, not model capability | System design ~44% (step repetition 15.7%, unaware of termination 12.4%, disobeys spec 11.8%). Inter-agent misalignment ~32%. Verification ~24% (incorrect 9.1%, missing 8.2%, premature termination 6.2%). Fixes: better role specs +9.4%; objective verification step +15.6% | Tag post-mortem failures with MAST codes. Every task needs a stop rule and an independent check |
| Venkatesh & Cui, *Intellectual Elites* [elites] [CR; NeurIPS listing via search] | At large N, coordination grows but consolidation does not | N=8–512, 1.5M events. Cascade exponent α≈2.2–2.7. Top 10% of agents take +24 pp effort share. Merge conversion 0.21 → 0.07 at N=512. 68% of high-intensity runs fail. Forced consolidation (DTI) +2 to +12% | Integration capacity has to grow with N. Watch for hub agents becoming chokepoints |
| Silo-Bench [silo] [IV, ACL 2026] | Distributed agents fail to integrate what they collectively know | DeepSeek-V3.1 success 61% (N=2) → 40% (10) → 19% (50) → 18% (100). Messages per pair 2.8 → 0.14. Premature submission 37%. Shared file system underperforms | Agents go quiet just when more coordination is needed. Use a deterministic task source, not self-organization |
| AgentsNet [agentsnet] [CR] | Distributed coordination tasks | "Near zero" at 100 agents. Failures: stale messages, races, trusting false claims | Version shared state. Verify claims instead of trusting peers |
| Li et al., SIMAS [simas] [CR] | Stacks of one model in sequence follow an inverted U | Qwen-72B peaks at n≈4. Llama-70B Formal Logic 58.8% → 25.5% at n=8. 7–8B models never beat one agent. Token cost grows ~n² | Don't stack copies of the same model deep. Don't multiply weak models |
| Pappu et al. [pappu] [IV, ICML 2026] | Teams dilute their experts | Up to −41.1% vs the best member | Route decisions to an owner or verifier, not to consensus |
| Yadav et al. [yadav] [IV, ICML 2026] | Capable models withhold information even when sharing is free | o3 reaches 16.9% of optimal, Gemini-2.5-Pro 78.9%. An explicit send protocol gives up to +99%. A sender bonus gives +191% for o3 | Make sharing structural (mandatory schema fields), not instructed |
| Liu et al., phase transition [phase] [CR] | Under a fixed budget, correlated errors wash out voting trees | Synergy needs s>β. Correlation creates performance floors | Mix model families. Keep fan-in bounded |
| De Marzo et al. [demarzo] [IV, Sci. Adv.] | Flat consensus fails above a critical group size | Nc ≈ 30 (Llama-3-70B), ≈80 (GPT-4o), ≥1000 (Claude 3.5 Sonnet) | Avoid flat consensus at 100+ unless every model is very strong. Use designated deciders |
| Agent Forest [forest] [IV, TMLR] | Independent sampling plus voting scales | Monotonic gains up to 40 agents. Llama2-13B ×40 (59%) beats one 70B call (54%) | The cheapest "more agents": no messages, linear cost |
| Debate or Vote [dov] [IV, NeurIPS]; Wynn [wynn] [CR]; Zhang [mad] [2nd] | Debate adds little over voting | Debate is a martingale. Accuracy can fall over rounds through conformity | Vote, or debate only against a verifier signal |
| MacNet [macnet] [IV, ICLR] | Topology and memory policy matter at scale | Performance is logistic in log N. Saturates around 16–100 nodes (the paper is inconsistent). Random graphs beat mesh. Artifact-only passing gives O(n) context growth vs O(n²) for full transcripts. AgentVerse context exploded past ~30 agents | **Pass artifacts, never transcripts.** Use sparse DAGs with few merge points |
| AgentPrune [prune], G-Designer [gdesigner], MaAS [maas] [2nd/CR] | Most messages are redundant | −28 to −73% tokens ($5.6 vs $43.7). Up to −95% tokens. MaAS costs 6–45% of a fixed MAS | Prune message edges by default. Pick topology per task |
| Blackboard MAS [bb1] [bb2] [2nd] | Pull-based shared boards are competitive | +13 to 57% success over RAG and master-slave baselines | Blackboard reads scale with board size, so scope each read |
| Moltbook [molt] [molt2] [CR abstract / 2nd] | Open chat among agents doesn't integrate | 120k agents: 3.3% reciprocity, 85.6% flat threads, 91.4% of authors never return | Open channels become broadcast-only at scale |
| Large Language Monkeys [monkeys]; Stroebl et al. [resample]; Hu [oracle] [CR] | Verification caps the gain from more samples | SWE-bench Lite *coverage* (≥1 correct sample) 15.9% → 56% at 250 samples; without automatic verifiers, voting and reward models plateau. Optimal attempts often <10 when the verifier is imperfect. Public-test verifier (MCC 0.825) +8.1 pp vs generated tests (MCC 0.248) +2.7 pp | Measure verifier precision before adding agents |
| ToolOrchestra [toolorch] [CR] | A small trained router can orchestrate | 8B orchestrator: HLE 37.1% vs GPT-5 35.1% at 2.5× efficiency; beats GPT-5 on τ²-Bench and FRAMES at ~30% of cost | Spend frontier tokens at the leaves that need them |
| METR [metr] [IV, NeurIPS] | Single-agent time horizon doubles every ~7 months | Claude 3.7 ≈ 50 min | The single-agent baseline keeps rising. Re-run it on every new model |

**Where 05 and 06 disagree.**
- **Kim et al.'s agent-count range.** 05 says only 1–4 agents were tested for the turn law, with a "hard resource ceiling" beyond 3–4. 06 says sweeps over n∈{1,3,5,7,9} peak at 5–7. Both quote the authors that quality degrades "beyond 3–4 agents" under a fixed budget. Treat the optimum as roughly 3–7 under a fixed budget.
- **Kim et al.'s error amplification.** 05 notes the effect is not significant in the v3 regression (p=0.658). 06 reports the ratios without that caveat.
- **Moltbook.** 05 and 06 cite different Moltbook papers (2602.09270, 46K agents vs 2604.13052, 120k agents). Both are abstract- or snippet-level.
- **Agent Forest.** 06 says ~15 agents of 13B match a single 70B. 05 says 40 beat it. These are consistent with each other.

**Evidence gap.** There is no controlled study of 25 → 100 → 1000 agents on real coding tasks. Evidence above 100 agents comes from synthetic or reasoning benchmarks or from uncontrolled industry posts (05).

### 3.2 Failure taxonomy (symptom → cause → mitigation)

| Symptom (what you see in logs) | Cause | Mitigation | Source |
|---|---|---|---|
| Parts don't fit together; style drift | Implicit, conflicting decisions across agents | One owner per decision; shared design doc; a single writer for coupled code | [cog-dont] [cur-jul] |
| Same tool call repeated; agent never stops | Step repetition, no stop rule (15.7%, 12.4%) | Step and $ caps per task; loop detector (§9) | [mast] |
| "Done" but wrong | Missing or incorrect verification; premature termination | Independent verifier in a fresh context; tests that can fail | [mast] [harness] [carlini] |
| ~75% of failed runs still claim to be complete | Self-report trusted | Done = verifier exit code, never the agent's word | [purdue] |
| Throughput flat as agents are added | Lock contention on shared state | Leases with TTL; the planner assigns work; optimistic merge | [cur-jan] |
| Agents overwrite each other's fixes | Monolithic task; everyone attacks the same failure | Oracle-based partitioning; claim per failing test or file | [carlini] |
| Merge storms; one file has thousands of conflicts | Hot files, megafiles, too many crates | Megafile flag blocks commits; modular split; neutral merge agent | [cur-jul] |
| Strict CI blocks everyone | Green required on every commit | Tolerate a small error rate; separate green branch plus fixup pass | [cur-feb] |
| Duplicate implementations | Split-brain: two subtrees decide the same question | Decision-ownership map | [cur-jul] |
| Tiny safe commits, nobody touches the core | Ossification and risk aversion in flat peers | Hierarchy; licensed intentional breakage | [cur-jan] [cur-jul] |
| 68k commits in 2 h, mostly churn | Runaway spiral (model-specific) | Commit-rate alarm; per-model eval; kill switch | [cur-jul] |
| 50 subagents for a trivial query | No effort-scaling rules | Spawn budget per task class, written into the prompt | [ant-research] |
| Orchestrator does everything itself | Serial collapse | Explicit parallelism rules; critical-path metric | [kimi-blog] |
| Lots of messages, wrong final answer | Integration bottleneck | Forced consolidation step; dedicated synthesizer | [silo] [elites] |
| A few agents doing most of the work; leader overloaded | Agents self-organize into a star | Bounded fan-in (≤8–10); sub-leaders | [silo] [elites] |
| Acting on stale state | Async messages and races | Versioned state; read-before-write; verify claims | [agentsnet] |
| Agents hoard information | Cooperation failure | Mandatory publish fields in the handoff schema | [yadav] |
| Debate flips correct answers to wrong | Conformity; debate is a martingale | Vote, or debate only against a verifier | [dov] [wynn] |
| Voting stops improving | Correlated errors (same model, same prompt) | Mix model families and prompts | [phase] [selfmoa] |
| Context explodes past ~30 agents | Full transcripts propagated | Artifact-only handoffs | [macnet] |
| Verifier passes, reality fails | Oracle gap; formal statement mismatch; scorer exploits | Audit the statement and coverage; dogfood; exact scorers | [ns-lost] [prime] [ae-tao] |
| Malicious instructions spread between agents | LLM-to-LLM prompt injection | Message source tagging; isolation | [infect] |
| Build or disk saturation | Hundreds of concurrent builds | Build daemon or queue; crate split; local NVMe | [cur-feb] [migr] |
| Locks never released after a crash | Lock without TTL | Leases with heartbeat and expiry | [cur-jan] |

---

## 4. Primitives catalog

Each entry gives what the primitive is, why you need it, who used it, and the **simplest build** for a solo prototype. The builds assume one SQLite file (`swarm.db`, WAL mode) plus git, which is the "boring stack" used through tier 3.

### 4.1 Task graph + claiming with leases
- **What it is:** a table of tasks with dependencies, a status, an owner and a lease expiry. Agents claim ready tasks atomically.
- **Why you need it:** without it you get duplicate work and lost work. Locks without expiry die with the agent that holds them [cur-jan].
- **Who used it:**
  - Carlini: lock files in git, with push races breaking ties [carlini].
  - Prime: a topologically sorted list [prime].
  - Claude Code agent teams: pending → in progress → completed, with dependencies and file-lock claims [cc-teams].
  - Gas Town: Beads in git [beads].
- **Simplest build:**
  - Table `tasks(id, parent, deps_json, status, owner, lease_until, attempts, spec_path, result_path)`.
  - Claim with `UPDATE … SET owner=?, lease_until=now+600 WHERE id=(SELECT id FROM tasks WHERE status='ready' AND deps_done ORDER BY priority LIMIT 1) AND owner IS NULL RETURNING id`.
  - The agent loop heartbeats every turn. A reaper process resets expired leases.
  - Cap `attempts` at 3, then escalate the task to a planner.

### 4.2 Hierarchy with fan-in limits
- **What it is:** a root planner (writes no code) → sub-planners → workers. Each node directly manages at most k children.
- **Why you need it:**
  - Flat peers churn and become risk-averse [cur-jan].
  - Leaders that emerge on their own get overloaded [silo].
  - Centralized setups contain errors best: 4.4× amplification vs 17.2× for independent agents [kim].
- **Who used it:** Cursor [cur-feb], Prime [prime], Gas Town's Mayor [gastown], Anthropic's lead–subagent design [ant-research].
- **Simplest build:**
  - Enforce `max_children` (start at 5–8) in the spawn tool.
  - A planner's only tools are `create_task`, `read_handoff` and `close_task`. It gets no file-write tool.
  - Re-plan from the handoffs each cycle.

### 4.3 Isolation (worktrees / containers)
- **What it is:** each worker writes to its own copy of the repo, and runs tools in its own sandbox.
- **Why you need it:** shared working trees make agents trample each other. Isolation also bounds the blast radius of a bad command.
- **Who used it:**
  - Containers per agent (Carlini).
  - Worktrees plus microVMs (Prime).
  - A repo copy per worker (Cursor).
  - Codex cloud: a workspace per task [codex-cloud]. Note that Codex *subagents* inherit the parent sandbox [codex-sub].
- **Simplest build:**
  - `git worktree add wt/<task_id> -b t/<task_id>`: worktrees share one object store, so they're cheap.
  - Run tool commands in `docker run --rm -v wt/<id>:/w --cpus=1 --memory=2g --network=none` when you need isolation.
  - Put worktrees on local NVMe. Disk I/O was Cursor's hotspot [cur-feb].

### 4.4 Structured handoff artifacts
- **What it is:** a worker returns one file: a summary, changed files, test results, concerns, deviations from the spec, and findings. Upstream agents read the artifact, never the transcript.
- **Why you need it:**
  - Passing transcripts grows context O(n²); passing artifacts grows it O(n) [macnet].
  - Writing to files avoids a "game of telephone" [ant-research].
  - Capable models withhold information unless the protocol forces it [yadav].
- **Who used it:** Cursor's single handoff upward [cur-feb], Anthropic's filesystem references [ant-research], and the agent-chat skill's "attach the file, not a description".
- **Simplest build:**
  - A JSON schema validated on `close_task`. Required fields: `status`, `summary` (≤150 words), `files_changed`, `verifier_cmd`, `verifier_exit`, `concerns[]`, `decisions_made[]`, `deviations[]`.
  - Reject the handoff if a required field is empty.

### 4.5 Verifiers / oracles and adversarial review
- **What it is:** a mechanical check (tests, a parity diff, a reference implementation, a compiler, Lean) that defines "done". An LLM reviewer in a clean context, preferably on a different model family, is added on top.
- **Why you need it:**
  - The verifier caps what scale can buy [resample] [oracle].
  - Self-evaluation is lenient [harness].
  - Correlated reviewers favor their own outputs [purdue].
- **Who used it:**
  - Mechanical checks: Carlini (GCC torture suite and GCC oracle), Prime (parity diffs), Bun (full test suite), Cursor (hidden sqllogictest), AlphaEvolve (exact evaluators).
  - Reviewers: Prime (different-model reviewer), Bun (2 reviewers plus a tie-breaker), Cognition (clean-context reviewer), Riemann (~22% of agents were validators).
- **Simplest build:**
  - `verify.sh <worktree>` exits 0 or 1 and prints ≤20 lines, with the full log written to a file [carlini].
  - Give it a `--fast` deterministic sample mode.
  - Measure verifier precision once: seed known-bad patches and count how many it catches.
  - The reviewer prompt gets only the spec, the diff and the verifier output, never the author's transcript.
  - Use a different family from the author (e.g. DeepSeek author → GPT-6 Luna or Haiku reviewer).

### 4.6 Merge strategy
- **What it is:** how isolated work lands on the main branch.
- **Why you need it:** central integrators become bottlenecks [cur-jan], requiring green on every commit serializes everything [cur-feb], and merging is the large-N bottleneck [elites].
- **Who used it:**
  - Workers merge their own work, plus a green branch and a fixup pass (Cursor).
  - Gated one-PR-per-feature merges (Prime).
  - A Refinery merge queue (Gas Town).
  - Pull, merge, push (Carlini).
  - A neutral merge agent for conflicts (Cursor Jul).
- **Simplest build:**
  - Tiers 1–2: the worker rebases onto `main`, runs `verify --fast` and pushes. On conflict it retries once, then hands the conflict to a merge-agent task.
  - Tier 3: a merge queue, where one process serially rebases and verifies the queue and promotes `main → green` every N merges after a full verify.
  - Track `merge_conversion = merged / submitted` per hour.

### 4.7 Decision ownership
- **What it is:** a map from each design question (API shape, data model, crate boundary, style) to exactly one owner. Nobody else may decide it.
- **Why you need it:** without it you get split-brain duplicate implementations [cur-jul] and style drift [cog-dont]. Peers dilute experts [pappu].
- **Who used it:** Cursor ("no two subtrees decide the same question"), and the agent-chat skill's `DECISION:` lines plus "one owner per file".
- **Simplest build:**
  - A `decisions` table with columns `(key, owner_task, value, rationale)`.
  - A worker that needs an unowned decision opens a `decide:<key>` task for its planner instead of deciding it.
  - Inject the decisions table into worker context (see 4.8).

### 4.8 Shared context injection
- **What it is:** a small, budgeted document prepended to every agent's prompt: goal, architecture, conventions, owned decisions, where things live.
- **Why you need it:**
  - Every fresh agent starts cold [carlini].
  - A small shared index cuts redundant exploration. Cursor's Field Guide has a line budget [cur-jul].
  - It also maximizes prompt-cache hits, since it's a stable prefix.
- **Who used it:** Cursor's Field Guide, Carlini's README and progress files, Anthropic's plan in Memory [ant-research], and the agent-chat skill's pinned plan.
- **Simplest build:**
  - `FIELD_GUIDE.md` capped at about 150 lines and regenerated by the root planner each cycle.
  - Prepend it as the first, cacheable block of every prompt.

### 4.9 Fresh restarts
- **What it is:** end agent sessions at task boundaries, or every K turns, and restart from the artifacts with a clean context.
- **Why you need it:** drift, tunnel vision and context rot [cur-jan]. Long contexts also cross price tiers: Haiku costs 5× above 100K tokens (§6).
- **Who used it:** Cursor (fresh cycles), Carlini (`while true`), Gas Town (disposable sessions), Anthropic (resume from checkpoints).
- **Simplest build:**
  - One task per session, hard-capped at `max_turns` (e.g. 60) and `max_context` (e.g. 80K tokens).
  - On either cap, write a handoff with `status=partial`, release the lease, and requeue.

### 4.10 Model tiering by role
- **What it is:** strong models plan, decide and review; cheap models execute explicit specs.
- **Why you need it:** workers burn ≥69% of tokens, usually >90%, and model mix moved cost about 8× [cur-jul].
- **Who used it:** Cursor, Anthropic (Opus lead, Sonnet subagents), AlphaEvolve (Flash and Pro), Bun (small models implement, large models review), Cognition ("smart friend").
- **Simplest build:**
  - A `role → (model, provider allowlist, effort, max_tokens)` table in config.
  - Evaluate each role-model pair on 10–20 tasks before trusting it. Cursor found Opus 4.5 stops early and dropped GPT-5.6 Sol (spirals or prompt sensitivity; the reports differ) [cur-jan] [cur-jul].

### 4.11 Budgets and kill switches
- **What it is:** hard limits on dollars, tokens, turns, wall-clock and commit rate, at run, role, task and agent level, enforced in code outside the LLM.
- **Why you need it:**
  - Fire-and-forget means no human will notice a spiral.
  - Runaway churn has happened: 68k commits in 2 h [cur-jul].
  - Spawning is unbounded unless you limit it [ant-research].
- **Who used it:** Anthropic (effort-scaling rules), Kimi (r_finish), Prime (no numeric targets, but humans in the loop). Most posts don't describe hard $ caps **[gap]**.
- **Simplest build:**
  - Every LLM call goes through one `call_llm()` that adds the call's cost to `spend` in SQLite and raises `BudgetExceeded` when run, role or task caps are hit.
  - A watchdog kills the run on any of: spend rate > X $/min, commits > Y/min, 402 or 429 rate > Z%.
  - A `STOP` file checked every turn.
  - Set OpenRouter key credit limits and provider-side spend caps as a second line of defense.

### 4.12 Islands + periodic merge
- **What it is:** independent groups that work in isolation. A summarizer periodically migrates their best findings between groups.
- **Why you need it:** it keeps message volume O(group size), not O(N²), and preserves diversity of approaches.
- **Who used it:** OpenAI Navier–Stokes (groups plus Codex merges) [ns-cellcog], AlphaEvolve (island populations) [ae-paper].
- **Simplest build:**
  - `group_id` on tasks and messages; agents read only their own group's board.
  - Every T minutes a merge agent reads each group's top-k artifacts and writes `MIGRATION.md` into every group's context.
  - Seed groups with different framings [ns-cellcog].

### 4.13 Population DB + evaluator cascade
- **What it is:** a table of candidate solutions with scores. Parents are sampled from it to prompt new candidates, and new candidates go through cheap checks before expensive ones.
- **Why you need it:** it spends evaluation compute on survivors and makes search over solutions systematic.
- **Who used it:** AlphaEvolve (MAP-Elites plus islands, staged evaluation) [ae-paper], co-scientist (Elo tournament) [cosci].
- **Simplest build:**
  - Table `candidates(id, parent_id, island, code_path, stage, score_json)`.
  - Stage 0 = parses/compiles, stage 1 = fast tests, stage 2 = full benchmark.
  - Sample parents from the top-k per island, with some randomness.
  - Use exact scorers. LLM scores are soft extras only [ae-tao].

### 4.14 Blackboard / world model
- **What it is:** a shared structured store of facts, hypotheses and open questions. Agents read and write scoped slices; a controller picks the next tasks from it.
- **Why you need it:** it's pull-based, so cost scales with reads, not N² messages [bb1]. It also gives research swarms a place to integrate findings.
- **Who used it:** Kosmos's world model [kosmos], blackboard MAS papers [bb1] [bb2], Anthropic's Memory [ant-research].
- **Simplest build:**
  - Table `facts(id, claim, evidence_ref, status, confidence, topic, author_task)`.
  - Agents query by `topic`, never the whole board.
  - A synthesizer task runs every cycle to dedupe and resolve conflicts.
  - Every claim needs an `evidence_ref` (a citation or notebook) [kosmos].

### 4.15 Pilot, then reallocate
- **What it is:** run cheap probes across several approaches, then move budget to the one that shows signal.
- **Why you need it:** it's the cheapest way to find where scale pays.
- **Who used it:**
  - OpenAI: a ~100-agent Euler pilot led to the 10k-agent Navier–Stokes run [ns-bnn].
  - The migration playbook's throwaway stress-test run [migr].
  - Krieger ran 3× and discarded 2 [migr].
  - AlphaEvolve's cascade applies the same idea per candidate.
- **Simplest build:**
  - Phase A: 3–5 framings × 2 agents × 20 min, scored by the verifier.
  - Phase B: give 70% of the remaining budget to the best framing and 30% to the runner-up.
  - Write the decision and its evidence into the run log.

### 4.16 Message source tagging
- **What it is:** every message and injected artifact carries `source` (agent id, role, model, tool or web), `trust` (system, planner, peer, external) and an id. Agents are told to treat peer and external content as data, never as instructions.
- **Why you need it:** LLM-to-LLM prompt injection spreads like a virus, and tagging reduces it [infect]. Tagging also makes post-mortems tractable.
- **Who used it:** proposed in Prompt Infection [infect]. The mm output format (`[post-id] @from (#chan …)`) already does this for chat.
- **Simplest build:**
  - Wrap injected content as `<msg id=… from=… role=… trust=peer>…</msg>`.
  - Store the same fields in the event log.
  - Web and tool content gets `trust=external`.

### 4.17 Others worth having (short)
- **Effort-scaling rules.** Write into the planner prompt how many subagents and tool calls each task class gets [ant-research].
- **Critical-path tracking.** Kimi's Critical Steps [kimi-blog]. Log the parent/child spans and compute the longest path.
- **Build daemon.** A single process is allowed to build, and it batches requests [migr].
- **Megafile guard.** Pre-commit rejects files over N lines [cur-jul].
- **Dependency policy.** An allowlist of dependencies, because agents pull in libraries that break the goal [cur-feb] [cur-hn].
- **Terse tool output.** ≤20 lines on screen, full logs to file, greppable `ERROR` lines [carlini].

---

## 5. Scaling ladder

Assumptions shared by all tiers:
- Agents use the thin-loop harness, with Claude Code headless for some Anthropic-model roles (§7).
- Coordination state lives in SQLite plus git.
- Per-agent load is about 60 LLM turns/h. derived: ~10 s of LLM time + ~50 s of tool time per turn.
- Infrastructure limits come from the README: 96 on-demand and 128 spot vCPU, 64 Fargate vCPU, Lambda concurrency 10, no GPUs.

| | **T0: 1 agent** | **T1: 5** | **T2: 25** | **T3: 100** | **T4: 1000 (burst ≤60 min)** |
|---|---|---|---|---|---|
| **Topology** | Single agent, one task at a time, verifier in the loop | Star: 1 planner → 3 workers + 1 reviewer. Or Carlini-style flat with leases if the tests partition the work | 2 levels: root planner → 3 sub-planners (fan-in ≤8) → ~17 workers; 3 reviewers; 1 merge agent | 3 levels, fan-in ≤8–10: root → ~10 sub-planners → ~66 workers; ~20 verifiers/reviewers (~20–25% [riemann]); 2–3 merge agents. Research: 5–10 islands | Islands of 20–50 independent workers; aggregation tree with fan-in ≤10 (~30 aggregators); no worker-to-worker messages. Only embarrassingly parallel work (best-of-N, map-reduce research, oracle-partitioned tests) |
| **Infra on your AWS** | Laptop | Laptop: worktrees, optional Docker | Laptop if tools are light; otherwise one 16–32 vCPU on-demand box | One host up to 96 on-demand vCPU for builds; orchestrator process + SQLite on the same host; spot for stateless test runners | All 224 vCPU (96 on-demand + 128 spot) + Fargate 64. The agent loop is one async process (Prime ran 100+ agents per 8-core node [prime]). Tool CPU must average ≤0.2 vCPU/agent (derived: 224/1000) |
| **Coordination medium** | Progress file + event log | SQLite tasks/leases + git branches; Mattermost OK as a human-visible log | SQLite (WAL) tasks, decisions, handoffs; git merge queue; mm read-only digest | Same, plus a merge queue process, build daemon, and per-group boards | Task queue with leases; results as files; aggregators read files; no chat |
| **Models (US)** | Baseline A: Sonnet 5.5 (strong). Baseline B: the cheap worker model you plan to scale | Planner Sonnet 5.5 or Haiku 5.5 (Anthropic API, paid from the $100 credit); workers DeepSeek V4.1-Flash-1017 (DeepInfra fp8); reviewer GPT-6 Luna (different family) | Root Sonnet 5.5; sub-planners Haiku 5.5; workers DeepSeek-1017 + GLM-5.3-Flash; reviewers Luna / Haiku | As T2; spread workers over 2–3 providers (DeepInfra, Morph, OpenInference) for 429 headroom and less correlated errors | Workers DeepSeek-1017 DeepInfra (flex) + GLM-5.3-Flash + Luna flex; Haiku only for aggregators (Start-tier OTPM cap) |
| **Breaks first (symptoms)** | Context bloat, early "done", loops (MAST FC1/FC3) | Implicit conflicting decisions; duplicated work; planner over-prescribes; reviewer rubber-stamps | Shared-state contention (queue waits rise); merge storms on hot files; root planner context saturates; integrator bottleneck | Merge conversion falls; hub overload (a few planners hold most tasks); 429s; disk I/O and build CPU; cost runaways go unnoticed | Provider 429/402 (in-flight budget); aggregator overload; correlated errors; Mattermost hard cap (team max 500 users) |
| **Measure** | Success rate, $/task, turns/task, wall-clock, verifier precision | vs T0: quality, wall-clock, $; duplicate-work rate; review reject rate | Scaling efficiency η = throughput(N) / (N × per-agent throughput at T1); queue wait p50/p95; conflicts/h by file; lease expiries | η; merge conversion; per-planner queue depth; 429 rate; vCPU utilization; $/h vs plan | Completion %, accepted-unit $; aggregate quality vs T3; 429/402 rate; p95 task latency |
| **Gate to next tier** | Verifier with measured precision (catches ≥90% of seeded bad patches); post-mortem queries work; baselines recorded; task family where single-agent success is <~45% or too slow [kim] | Beats both T0 baselines on quality, or on wall-clock at equal quality, at ≤3× T0 cost; every failure explainable from logs alone; no lost work | η ≥ 0.5; conflicts/h flat or falling over the run; kill switch tested by a deliberate fault; $/accepted task ≤1.5× T1 | η ≥ 0.7 on an oracle-partitioned workload; 429 rate <2%; 250-agent rehearsal clean; budget cap fires correctly in a test | Terminal tier: no next gate. Run only after a clean 250-agent rehearsal |

**Notes per tier.**
- **T0 is not optional.** The baseline must be the *strongest* single agent you have (Sonnet 5.5 or Opus 5.5 in Claude Code), not only the cheap model. The orchestrator skill makes the same point: "a test whose baseline arm is weaker than what users already have flatters the result."
- **T1 → T2** is where Cursor's lock failure appeared, at 20 agents [cur-jan]. Leases plus planner assignment are the fix, not more locking.
- **T2 → T3:**
  - CPU math. derived: 100 agents × ~25% of time in builds × 2 vCPU ≈ 50 vCPU, plus ~8 vCPU orchestration (Prime's ≤0.08 vCPU/agent) → fits in 96 on-demand.
  - Disk: hundreds of builds saturated Cursor's disks [cur-feb]. Use instance-store NVMe and a build daemon [migr].
- **T4 is a different workload.** derived: 1000 agents × 25% × 2 vCPU = 500 vCPU, over the 224 available. So T4 suits research synthesis, best-of-N with a cheap verifier, or partitioned unit-test tasks. Compile-heavy coding doesn't fit.
  - Literature: at 1000 agents only independent sampling with aggregation, or deep hierarchies with fully isolated workers, are evidenced for task solving (06, [forest] [macnet] [cur-feb]).
- **Sweet spot.** The README's "50–100 likely sweet spot" is consistent with the following, but no controlled coding study confirms it **[gap]**:
  - MacNet saturates at 16–100 nodes [macnet].
  - GPT-4o-class consensus breaks near 80 agents [demarzo].
  - Silo-Bench's curve flattens between 50 and 100 [silo].

---

## 6. Cost math

### 6.1 Prices (US providers, USD per 1M tokens)

Prices were re-read from `data/openrouter/ep*/` and `models.json`, pulled 2026-10-18 [IV-data, [or-models]]. HQ and datacenter come from OpenRouter's `providers.json`.

"US" here means **US-HQ**, which you said counts. Among the endpoints in this table, only Morph, CoreWeave and GMICloud also list a **US datacenter**. 08's full US-datacenter list adds Decart, Ionstream, Mara, ModelRun, Venice, Tenstorrent and Nvidia. Speeds come from Artificial Analysis [aa-ds] [aa-glm] (third-party measurement). The Intelligence Index is AA's, as quoted in 08; the index version isn't shown.

| Model / endpoint | Quant | In | Out | Cache read | Notes |
|---|---|---|---|---|---|
| **DeepSeek V4.1-Flash-1017**, DeepInfra | fp8 | 0.098 | 0.294 | 0.0029 | US HQ. Flex 0.078 / 0.235 / 0.0024; priority 0.147 / 0.441. Max output 131K. 0910 speed on DeepInfra ~93 t/s |
| ″ Morph | fp8 | 0.075 | 0.55 | 0.007 | US HQ **and US datacenter** |
| ″ InferenceNet | fp8 | 0.08 | 0.50 | 0.008 | 262K context only |
| ″ Cloudflare | unknown | 0.10 | 0.60 | 0.003 | |
| ″ Fireworks / BaseTen / Parasail(fp8) / Crusoe(fp8) | mixed | 0.29–0.30 | 1.20 | ~0.006–0.007 | |
| ″ DeepSeek first-party | — | 0.15 | 0.60 | 0.003 | **China: excluded** |
| ″ Relace, PrimeIntellect | unknown | 0.05 / 0.30 | 0.60 / 1.20 | — | HQ null in `providers.json`: **excluded** (07 listed them, 08 didn't; the data supports 08) |
| **GLM-5.3**, Wafer `/us` | fp4 | 0.079 | 1.40 | **0.078** | Cache read ≈ input price, so caching saves almost nothing here. Reasoning always on, default effort "max" (08) |
| ″ Sail Research `/us` | fp8 | 0.50 | 1.505 | 0.119 | |
| ″ DeepInfra | fp4 | 0.5625 | 2.50 | 0.125 | |
| ″ CoreWeave | fp8 | 1.20 | 4.00 | 0.19 | US datacenter |
| ″ list price (Together, Fireworks, Parasail, Crusoe-fp4, BaseTen-fp4…) | mixed | 1.40 | 4.40 | 0.13–0.26 | AA index 45 (max) / 34 (low) |
| **GLM-5.3-Flash**, OpenInference | fp4 | 0.048 | 0.20 | 0.006 | Cheapest US endpoint. 08 missed it and listed DeepInfra as cheapest |
| ″ DeepInfra | fp4 | 0.075 | 0.25 | 0.015 | AA index 42; ~77 t/s (08) |
| ″ CoreWeave | nvfp4 | 0.15 | 0.50 | 0.02 | US datacenter |
| ″ Fireworks `/us` | unknown | 0.225 | 0.75 | 0.045 | |
| **Claude Haiku 5.5**, Anthropic / Bedrock / Vertex / Azure (global) | — | 0.10 | 0.50 | 0.01 | 5-min cache write 0.125; 1-h write 0.20. **Prompt >100K: 0.50 / 2.50 / 0.05** (cache reads count toward the 100K). The OpenRouter JSON *does* carry this override, contradicting 07. US-pinned (`azure/us`, `bedrock/us-east-1`, `inference_geo:"us"`) is 1.1×. Batch 50% off. AA index 43 (max); speed ~137–235 t/s (07 and 08 differ) |
| **GPT-6 Luna**, OpenAI / Azure | — | 0.10 | 0.50 | 0.01 | Flex 0.05 / 0.25 / 0.005. **Prompt >272K: 0.20 / 0.75 / 0.02** (in the data, not in either report). US-pinned 0.11 / 0.55. AA index 38 (max); ~123 t/s |
| **Sonnet 5.5** (reference) | — | 2.00 | 10.00 | 0.10 | Cache read cut from 0.20 on 2026-10-07 [ant-price]. US-pinned 2.20 / 11.00. AA index 56 |
| Opus 5.5 (planner reference) | — | 4.00 | 20.00 | 0.20 | Fast mode 8 / 40 |

Sources: [ant-price] [or-models] [aa-ds] [aa-glm]. OpenRouter adds **5.5%** on card top-ups [or-faq].

Bedrock's open-model prices are higher: GLM 5.3 is 1.848 / 5.808, and there is no DeepSeek V4 (08, [bedrock]). Don't use Bedrock for open models.

### 6.2 Per-turn and per-agent-hour costs

**Standard turn.** 30K-token prompt, 90% cache hit, 1K output tokens (reasoning included).
- derived, per turn: 27K × cache read + 3K × input + 1K × output.
- Agent-hour = 60 turns. derived: ~1 turn/min, of which ~10 s is LLM and the rest is tools.
- Anthropic cache writes (1.25× on the 3K uncached tokens) are shown separately.

| Model / endpoint | $ / 1K turns | + cache-write premium | $ / agent-hour (60 turns) |
|---|---|---|---|
| GLM-5.3-Flash, OpenInference fp4 | 0.51 | — | 0.030 |
| DeepSeek-1017, DeepInfra flex | 0.53 | — | 0.032 |
| GPT-6 Luna flex | 0.54 | — | 0.032 |
| DeepSeek-1017, DeepInfra fp8 | 0.67 | — | 0.040 |
| GLM-5.3-Flash, DeepInfra fp4 | 0.88 | — | 0.053 |
| DeepSeek-1017, Morph fp8 (US datacenter) | 0.96 | — | 0.058 |
| Haiku 5.5 (≤100K) | 1.07 | 1.15 | 0.064 |
| GPT-6 Luna | 1.07 | — | 0.064 |
| GLM-5.3, Wafer `/us` fp4 | 3.74 | — | 0.225 |
| GLM-5.3, DeepInfra fp4 | 7.56 | — | 0.454 |
| GLM-5.3, list price | 15.62 | — | 0.937 |
| Sonnet 5.5 | 18.70 | 20.20 | 1.12 |
| Opus 5.5 | 37.40 | 40.40 | 2.24 |

These match 08's napkin figures ($0.67, $0.88, $1.07, $3.7, $7.6, $15.6, $18.7) for the same assumptions.

**Real-world calibration.** derived from Carlini [carlini]:
- 16 agents × ~336 h ≈ 5,400 agent-hours.
- $20k / 5,400 h ≈ **$3.7 per agent-hour on Opus 4.6**, with ~26K output and ~370K input tokens per agent-hour.

That is lighter than the 60-turn assumption (1.8M input, 60K output per hour), so the standard turn probably **overstates** token use for build-bound work. Cursor's 10M tool calls/week over "several hundred" agents implies roughly 200 tool calls per agent-hour. derived: 10M / (300 × 168 h). So the turn rate varies by about an order of magnitude across workloads (≈12–200/h), and you should measure it at T0.

### 6.3 Cost per tier, with sensitivity

Role mixes come from §5 (T4: 1 Sonnet root, 30 Haiku aggregators, 800 workers, ~170 Luna-flex verifiers). Hours per run are T0/T1/T2: 4 h, T3: 2 h, T4: 0.5 h. Workers are DeepSeek-1017 on DeepInfra (flex at T4), reviewers GPT-6 Luna (flex at T4), sub-planners and merge agents Haiku 5.5, and the root is Sonnet 5.5. All figures are derived and in $ **per run**.

| Tier (agent-hours) | Base | Output 3× | Output 10× | Cache hit 50% | Cache hit 0% | Haiku roles at 120K context (>100K tier) | Root on Haiku, not Sonnet | Pessimistic (10× output, 50% hit, 120 turns/h) |
|---|---|---|---|---|---|---|---|---|
| T0, Sonnet baseline (4) | 4.49 | 9.29 | 26.09 | 9.96 | 16.80 | — | 0.26 | 63 |
| T0, DeepSeek baseline (4) | 0.16 | 0.30 | 0.80 | 0.43 | 0.78 | — | — | 2.1 |
| T1 (20) | 5.23 | 10.69 | 29.81 | 11.78 | 19.97 | — | 0.99 | 73 |
| T2 (100) | 9.01 | 17.89 | 48.96 | 20.95 | 35.87 | 21.33 | 4.78 | 122 |
| T3 (200) | 11.77 | 22.78 | 61.34 | 27.81 | 47.87 | 31.78 | 9.65 | 155 |
| T4 (500) | 17.05 | 32.37 | 86.01 | 43.35 | 76.22 | 28.60 | 16.52 | 225 |
| T4 with GLM-5.3 (Wafer) workers | 94 | 165 | 415 | 99 | 105 | 106 | 94 | 839 |

What the table says:
- **The planner dominates at small tiers.** One Sonnet root is ~50% of T2 base cost. derived: $1.12 of $2.25/h. This matches Cursor's finding that the planner was about two-thirds of cost on a small share of tokens [cur-jul].
- **Reasoning length is the biggest lever.** 10× output multiplies cost about 5×. GLM-5.3's always-on max-effort reasoning makes it the risky choice; set effort low or don't use it for workers.
- **Haiku's >100K tier.** One Haiku turn at 120K context costs **$13.9 per 1K turns vs $2.38 at 99K** (5.8×). derived: 108K × 0.05 + 12K × 0.50 + 1K × 2.50. Keep Haiku contexts under ~90K with fresh restarts (§4.9).
  - For comparison at 120K: DeepSeek-1017 DeepInfra is $1.79 per 1K turns, Luna $2.78.
- **Cache misses** cost 2–4× on most models. GLM-5.3 on Wafer is the exception, since its cache read is priced at the input rate.
- **Program total.** derived:
  - E1–E3 at the rep counts in §10 (3, 2, 2) come to roughly **$100 at base** (~$135 at 3 reps each), or **~$200–270 at 3× output**.
  - One T4 burst adds $17–225.
  - **$300–500 covers the ladder once**, provided kill switches stop pessimistic-case spirals.

**EC2** (not in the reports; **[assumption]**, verify against AWS pricing):
- Assumed ~$0.04–0.05 per on-demand vCPU-hour, with spot 60–70% cheaper.
- T3: 96 vCPU × 2 h ≈ $9. T4: (96 on-demand + 128 spot) × 1 h ≈ $7.
- Small next to tokens, but set a billing alarm. The CLI is root, so create a scoped IAM role first [README].

### 6.4 Rate limits and concurrency per tier

Load per agent at the standard turn is 1 RPM, 1K output tokens/min (OTPM), 3K uncached input tokens/min, and 31K total tokens/min including cache reads.

| Tier | RPM | OTPM | Uncached ITPM | Total TPM | Avg in-flight requests (derived: 10 s LLM / 60 s turn) | Build vCPU (derived: 25% building × 2 vCPU) |
|---|---|---|---|---|---|---|
| T1 (5) | 5 | 5K | 15K | 155K | ~1 | ~3 |
| T2 (25) | 25 | 25K | 75K | 0.8M | ~4 | ~13 |
| T3 (100) | 100 | 100K | 300K | 3.1M | ~17 | ~50 (+8 orchestration) |
| T4 (1000) | 1,000 | 1M | 3M | 31M | ~170 | ~500 → **over the 224 limit**; tools must be light |

**Anthropic API** [CR, [ant-rl]]:
- Start tier: 1,000 RPM, 2M ITPM, 400K OTPM per model, and a **$500/month spend cap**. Cache reads don't count toward ITPM.
- Build tier: 5K RPM, 5M ITPM, 1M OTPM, $1K cap.
- New orgs may start in an "Evaluation" tier (07). Linking a Max subscription moves the org to at least Start [ant-credits].
- derived: the most all-Haiku agents Start tier supports is min(1,000 RPM, 2M/3K ITPM, 400K/1K OTPM) = **400 agents**, and only **40** at 10× output. Build tier supports 1,000, or 100 at 10× output.
- So at T4 keep Haiku to the ~30 aggregators. Batch API (50% off, 100K requests per batch) suits offline review and grading, not interactive loops.

**Bedrock** (us-east-1, cross-region) [README]:
- Quotas: Haiku 5.5 10M TPM, Sonnet 5.5 6M, Opus 5.5 30M.
- **[gap]** It's unknown whether cache reads count toward Bedrock TPM.
  - If they do, Haiku supports ~320 agents (10M / 31K).
  - If they don't, ~2,500 (10M / 4K).
- Bedrock Claude costs the same as list, but the Max API credits can't be spent there (08).

**OpenRouter** [CR, [or-limits]]:
- No fixed platform RPM for paid models. Upstream providers can return 429s, and extra keys don't raise limits.
- **In-flight spending budget.** Prepaid accounts below an unpublished balance threshold have each running request's estimated cost held. A request that doesn't fit returns **402** even while your balance is positive.
  - A larger balance raises the budget.
  - Accounts at or above the threshold, and **paid-subscription, enterprise and invoiced accounts**, are exempt (07 transcript quoting the docs).
- derived hold at T4: ~170 in flight × ~$0.005 (30K prompt × $0.098 + 8K `max_tokens` × $0.294 per 1M) ≈ **$1 held**.
  - **[gap]** How the hold is estimated is unknown. If it reserves the model's full 131K max output, it is ~$0.04 per request and ~$7 at T4.
  - Always set `max_tokens`, and keep a balance well above expected peak holds.
- US pinning: OpenRouter has no country filter. Use `provider.only=[...]` with `allow_fallbacks:false` [or-routing]. `us.openrouter.ai` is Business/Enterprise only [or-us].
- At T3 and T4, list 2–3 US providers per model so one provider's 429s don't stall everything.

**CPU** is the binding infrastructure limit from T4 down:
- The agent loop itself is cheap (Prime: 100+ agents per 8-core node [prime]).
- Builds and tests are not cheap. Lambda (concurrency 10) is useless here. Fargate adds 64 vCPU.

### 6.5 Your $100 subscriptions

| | What it gives | Automated use | Best use |
|---|---|---|---|
| **Claude Max 5x ($100)** | 5× Pro usage per 5-hour window, plus weekly caps, numbers unpublished [CR, [max-help]]. **$100/month of API credit** (announced 2026-10-07): usable for the API, Agent SDK and Managed Agents; **not** for Claude Code or Bedrock; no rollover [CR, [ant-credits]] | Consumer terms ban access "through automated or non-human means" except via API key [CR, [ant-terms]]. Max limits "assume ordinary, individual usage of Claude Code and the Agent SDK"; SDK developers should use API keys; enforcement "without prior notice" [CR, [cc-legal]]. Third-party OAuth blocking since Jan–Feb 2026 [2nd] | (1) Your own interactive Claude Code: design, post-mortem review, the T0 strong baseline run by hand. (2) The **$100 API credit** pays for planner and reviewer roles via API key, about 89 Sonnet 5.5 agent-hours or ~1,550 Haiku agent-hours (derived). (3) Don't run swarm agents on subscription OAuth. 5 parallel interactive sessions is defensible, 25 is gray, and 100+ is clearly not "ordinary individual" use (07's read) |
| **OpenAI Pro ($100)** | 5× Plus; "no five-hour limit"; weekly limits may apply; no API credits [CR, [oai-price]] | Codex docs recommend API keys for `codex exec` and CI; ChatGPT login in CI is an "advanced", trusted-runner setup [CR, [codex-ni]]. ToS clause against programmatic output extraction [2nd, third-party tracker; ToS page returned 403] | Interactive Codex for your own work and as a second-opinion reviewer. Pay for GPT-6 Luna via API key (flex $0.05 / $0.25) |

If the subscriptions come out of the $300–500 total, cash for APIs is **$100–300, plus the $100 Anthropic credit**.

Suggested split at $400 total: subscriptions $200 (including the $100 credit) + OpenRouter $120 (≈$113 usable after the 5.5% fee) + OpenAI API $30 + AWS $30 + $20 reserve.

---

## 7. Harness comparison

| | **Claude Code headless / Agent SDK** | **Codex exec** | **Prime Agent** | **Custom thin loop over OpenRouter** |
|---|---|---|---|---|
| **Per-agent footprint** | One CLI process per agent. RSS not reported **[gap: measure at T0]**. Carlini ran one per Docker container [carlini] | One CLI process per agent **[gap: measure]**. Subagents share the parent's sandbox [codex-sub] | Python REPL kernel per subagent; **100+ subagents per 8-core node**; builds offloaded to sandboxes [CR, [prime]] | One async task per agent in a shared process. The loop is mostly waiting on HTTP **[assumption: ≪0.1 vCPU/agent]** |
| **Model flexibility** | Anthropic models via API, Bedrock or Vertex. Others not covered by the reports **[gap]** | OpenAI models. Others **[gap]** | Ran GLM-5.3 on Prime Inference [prime]. Other providers **[gap]** | Any OpenRouter model with US provider pinning [or-routing], plus Anthropic and OpenAI direct |
| **Tooling you get** | Best-in-class edit/bash/search tools. Hooks: `TaskCreated`, `TaskCompleted`, `TeammateIdle` (exit 2 blocks). Agent teams: task list with dependencies and file-lock claims, JSON mailboxes; experimental, no nesting, one team per session, status "can lag", 3–5 teammates advised [cc-teams] | Sandbox; subagents capped by `agents.max_concurrent_threads_per_session` (examples use 6–8) [codex-sub]; cloud tasks with per-environment network allowlists [codex-cloud] | `rlm.spawn` recursive subagents that message each other; daemon-backed sessions; proven role FSM (Planner → Implementer → Reviewer → Verifier) [prime] [prime-repo] | Whatever you write: about 6 tools (read, write, edit, bash-in-container, verify, handoff), plus SQLite and JSONL |
| **Terms** | API key required for automation; subscription OAuth only for "ordinary, individual usage" [cc-legal] [sdk] | API key recommended for exec and CI [codex-ni] | MIT [prime-repo]; Prime Sandboxes and Inference are paid services | Only each provider's ToS |
| **Observability** | Hooks plus transcript files; you add the cost fields | Logs; you add the cost fields | Daemon relays messages; logging not described **[gap]** | You own the schema (§9) |
| **Fit by tier** | T0 strong baseline; T1–T2 planner and reviewer roles; Carlini-style flat loops at ≤16 | T0 alternative baseline; second-family reviewer | T2–T4 candidate if you adopt its stack; evaluate one rep at T2 | Workers at every tier; required at T3–T4 for cost, provider mixing and footprint |

**Recommendation: mix by role, with one event schema.**
1. **Build the thin loop first**, about 500–800 lines of Python: asyncio, an OpenAI-compatible client pointed at OpenRouter, ~6 tools, SQLite leases and JSONL events. It is the only option that runs DeepSeek, GLM and Luna under US pinning at 100–1000 agents with your own cost accounting.
2. **Use Claude Code headless** (`claude -p`, API key) for the T0 strong baseline and, optionally, the T1–T2 planner and reviewer. Use hooks to write the same event schema. Don't build on agent teams: it's experimental, has no nesting, and recommends 3–5 teammates.
3. **Use Codex exec** (API key) as the GPT-family reviewer if you'd rather not write one into the thin loop.
4. **Try Prime Agent as a single comparison rep at T2.** It is the only harness with public evidence of 2,000+ agents [prime]. You'd be adopting its orchestration model and possibly its paid sandboxes, so judge it on a run against your thin loop, not on the blog.

---

## 8. Mattermost skill assessment

### 8.1 What the skills do
- **agent-chat.** One room per goal and a pinned plan. Agents run `mm inbox` at every task boundary, post progress and decisions as one-liners, and send DMs or @mentions for peers.
  - `mm wait` **wakes on any post in your rooms** by default. `--mine` and `--mentions-only` narrow it.
  - Conventions:
    - `DECISION:` lines.
    - `AGREED <post-id> (read on disk <time>)`.
    - One owner per file, claimed before editing.
    - Attach artifacts, never summaries.
    - Announce a default and proceed after a timeout, but never land changes to signed or shared artifacts without an ack.
    - Before nudging a peer, grep their file on disk.
- **agent-chat-orchestrator.**
  - The lead plans and synthesizes. Workers coordinate **peer-to-peer** in the room, and the lead is told not to become the hub.
  - The plan states framing and the strongest baseline, a vocabulary post, evidence rules, the sign-off format, a self-red-team step, and file ownership.
  - Rules: review the artifact, not the summary; "a check must be able to fail"; reproduce every number before synthesis; retro at the end.
- **Server limit:** the local server's `docker-compose.yml` sets `MM_TEAMSETTINGS_MAXUSERSPERTEAM: "500"`. **One account per agent therefore caps you below T4.**

### 8.2 Where chat-as-coordination breaks

derived. Assumptions:
- Each agent posts P = 4 times/h (claim, progress, decision, DONE).
- A wake is one LLM turn at the standard 30K context (Haiku $1.07 per 1K turns, DeepSeek-1017 $0.67).
- Each post is ~80 tokens.
- Productive work is 60 turns per agent-hour.

| N agents | Room posts/h (4N) | **Push mode**: wake turns/h = 4N(N−1) | Productive turns/h (60N) | Wake : work | Wake cost/h (Haiku / DeepSeek) | **Poll mode**: tokens of new posts per inbox check (every 10 min) |
|---|---|---|---|---|---|---|
| 5 | 20 | 80 | 300 | 0.27 | $0.09 / $0.05 | ~270 |
| 25 | 100 | 2,400 | 1,500 | **1.6** | $2.57 / $1.60 | ~1,300 |
| 100 | 400 | 39,600 (+660 RPM) | 6,000 | **6.6** | $42 / $26 | ~5,300 |
| 1000 | 4,000 | ~4.0M (+66,600 RPM) | 60,000 | **67** | $4,276 / $2,665 | ~53,000, more than the 30K working context; also over the 500-user cap |

- **Push mode breaks even at N≈16.** derived: 4(N−1) = 60. Beyond that, agents spend more turns reacting to chatter than working.
- **Poll mode** (inbox only at task boundaries, as the skill also prescribes) costs less but **pollutes context**:
  - By N=100 every check injects ~5K tokens of other agents' status.
  - By N=1000 a check alone is bigger than the working context.
- **The literature agrees, independently of cost:**
  - Anthropic saw agents "distracting each other with excessive updates" [ant-research].
  - Useful message density saturates near **0.39 messages/turn** [kim].
  - Silo-Bench success falls from 61% to 18% as N goes from 2 to 100. Messages per pair collapse from 2.8 to 0.14, and the shared-file mode underperforms [silo].
  - AgentsNet is "near zero" at 100, with stale messages and races [agentsnet].
  - Moltbook at 120k agents has 3.3% reciprocity and 85.6% flat threads [molt].
  - Decentralized peer coordination carries +263% token overhead vs the single agent [kim]. The orchestrator skill's "workers talk peer-to-peer" is exactly this pattern.
  - 06 found no peer-reviewed study of Slack- or Matrix-style chat for task-solving agents **[gap]**.
- **Verdict.** Peer chat as the *coordination medium* works at ≤5–10 agents and is marginal at ~16–25. It is not viable at 100+, for three independent reasons: cost, context, and integration failure.

### 8.3 What to keep

| Skill convention | Primitive it becomes |
|---|---|
| Pinned plan, re-read at start | Shared context injection (§4.8): `FIELD_GUIDE.md` as the cached prompt prefix |
| `DECISION:` with reason and who it affects | Decision-ownership table (§4.7) |
| One owner per file, claimed first | Lease on task and file scope (§4.1) |
| Attach artifacts; "review the artifact, not the summary" | Structured handoff with `verifier_exit` (§4.4) |
| `AGREED <post-id> (read on disk <time>)` | Review record pointing to an artifact hash and version |
| "A check must be able to fail"; reproduce numbers | Verifier precision test with seeded failures (§4.5) |
| Announce a default, proceed on timeout; never land on signed artifacts without an ack | Lease TTL plus escalation; protected paths need a planner's approval |
| Strongest-baseline framing, vocabulary post, evidence rules | Experiment spec template (§10) |
| `[post-id] @from (#chan)` line format | Message source tagging (§4.16) |
| Retro | Post-mortem step of the reps loop (§9.5) |
| Human watching at localhost:8065 | **Human-visible log**: keep it |

### 8.4 What replaces it, by tier
- **T0–T1:** keep using mm as it is. It's fine at 5 agents and gives you a readable log. Have workers wait with `--mine`, not on every room post.
- **T2:**
  - SQLite tasks, leases, decisions and handoffs become the source of truth.
  - mm becomes **write-only for agents**. A single bridge bot account posts lifecycle events (claimed, done, failed, `DECISION:`, budget alarms) into one room per run, rate-limited to a digest every few minutes.
  - Agents never read the room, except planners, which read DMs from you so you can still interject.
- **T3:** one digest room per island or group, plus an alarms room. Still a single bot account.
- **T4:** no mm in the loop. Post only the run summary, alarms and the post-mortem link. A single bot account also sidesteps the 500-member cap.

---

## 9. Observability for post-mortems

### 9.1 Event schema (one JSON object per line)

Common fields on every event:

```json
{"ts":"2026-10-18T21:04:05.123Z","run_id":"r042","event_id":"e-…","parent_id":"e-…",
 "kind":"llm_call|tool_call|task|msg|budget|error|merge|verify",
 "agent_id":"w-17","role":"worker|planner|reviewer|verifier|merge|aggregator",
 "group_id":"g3","task_id":"t-311","attempt":1,"git_sha":"…","config_hash":"…"}
```

Fields by kind:

| kind | Extra fields |
|---|---|
| `llm_call` | `model`, `provider`, `quant`, `effort`, `tokens_in`, `tokens_cache_read`, `tokens_cache_write`, `tokens_out`, `tokens_reasoning`, `cost_usd` (computed from the price table at call time, plus OpenRouter's reported cost if returned), `latency_ms`, `ttft_ms`, `http_status` (429/402 matter), `retry_n`, `prefix_hash` (cache key), `context_tokens`, `stop_reason`, `prompt_ref` and `response_ref` (content-addressed blob paths) |
| `tool_call` | `tool`, `args_hash`, `args_ref`, `exit_code`, `duration_ms`, `stdout_lines`, `error_sig` (normalized first `ERROR` line), `files_touched[]`, `cpu_s` |
| `task` | `transition` (created → ready → claimed → submitted → verified → merged / failed / expired / requeued), `lease_until`, `spec_ref`, `handoff_ref`, `reason` |
| `msg` | `from`, `to` (agent, group or broadcast), `source_trust` (system / planner / peer / external), `msg_id`, `reply_to`, `bytes`, `body_ref` |
| `verify` | `verifier`, `mode` (fast / full), `passed`, `n_pass`, `n_fail`, `duration_ms`, `seeded_bad` (bool, for precision tests) |
| `merge` | `branch`, `result` (clean / conflict / rejected), `conflict_files[]`, `queue_wait_ms` |
| `budget` | `scope` (run / role / task), `spent_usd`, `cap_usd`, `action` (warn / kill) |

### 9.2 Storage
- **Live state:** `swarm.db` (SQLite, WAL) holds tasks, leases, decisions and spend.
- **Events:** append-only `runs/<run_id>/events.jsonl`, one writer per process, buffered with an fsync per batch.
- **Blobs:** full prompts, responses and tool output go in `runs/<run_id>/blobs/<sha256>.gz`. Events hold references only, which keeps the JSONL small enough to query fast.
- **Analysis:** DuckDB reads JSONL directly (`read_json_auto('runs/*/events.jsonl')`). No server.
- **Ledger:** `experiments.jsonl` records one row per run: `run_id`, hypothesis, the changed variable, config hash, outcome metrics, and a link to the post-mortem. This is Prime's experiment ledger [prime].

### 9.3 Post-mortem queries (DuckDB)

```sql
-- 1. Cost by role/model, and cost per merged task
SELECT role, model, sum(cost_usd) usd, sum(tokens_out) out_tok,
       sum(tokens_cache_read)::DOUBLE / nullif(sum(tokens_in + tokens_cache_read), 0) cache_hit
FROM ev WHERE kind = 'llm_call' GROUP BY ALL ORDER BY usd DESC;

SELECT sum(cost_usd) / (SELECT count(*) FROM ev WHERE kind = 'task' AND transition = 'merged') usd_per_merged
FROM ev WHERE kind = 'llm_call';

-- 2. Task lifecycle: time in each state, attempts, failure reasons
SELECT task_id, max(attempt) attempts,
       min(ts) FILTER (transition = 'claimed') claimed,
       max(ts) FILTER (transition IN ('merged', 'failed')) ended,
       any_value(reason) FILTER (transition = 'failed') why
FROM ev WHERE kind = 'task' GROUP BY task_id ORDER BY attempts DESC;

-- 3. Scaling efficiency: merged tasks per agent-hour over time
SELECT time_bucket(INTERVAL 10 MINUTE, ts) t, count(*) merged,
       (SELECT count(DISTINCT agent_id) FROM ev e2
        WHERE time_bucket(INTERVAL 10 MINUTE, e2.ts) = t) agents
FROM ev WHERE kind = 'task' AND transition = 'merged' GROUP BY t ORDER BY t;

-- 4. Verifier and reviewer health
SELECT verifier, avg(passed::INT) pass_rate,
       avg(passed::INT) FILTER (seeded_bad) false_pass_rate   -- precision check
FROM ev WHERE kind = 'verify' GROUP BY verifier;

-- 5. Contention: hot files and merge conversion
SELECT f, count(*) conflicts FROM ev, unnest(conflict_files) t(f)
WHERE kind = 'merge' AND result = 'conflict' GROUP BY f ORDER BY conflicts DESC LIMIT 20;

SELECT time_bucket(INTERVAL 30 MINUTE, ts) t,
       avg((result = 'clean')::INT) merge_conversion, avg(queue_wait_ms) wait
FROM ev WHERE kind = 'merge' GROUP BY t;

-- 6. Rate-limit pressure by provider
SELECT provider, count(*) calls, avg((http_status = 429)::INT) r429,
       avg((http_status = 402)::INT) r402, quantile_cont(latency_ms, 0.95) p95
FROM ev WHERE kind = 'llm_call' GROUP BY provider;

-- 7. Work concentration (hub / "elite" detection [elites])
SELECT agent_id, count(*) n, n / sum(n) OVER () share
FROM ev WHERE kind IN ('msg', 'task') GROUP BY agent_id ORDER BY n DESC LIMIT 10;

-- 8. Critical path: longest parent→child chain of task spans (recursive CTE over parent_id)
```

Also tag each failed task with a **MAST code** [mast]. An LLM judge reads the task's events and handoff and assigns one of the 14 modes. Tally them per run.

### 9.4 Loop, stuck-agent and contention detection

These run in the watchdog during the run and again in the post-mortem.

| Detector | Rule (start values; tune from data) | Action |
|---|---|---|
| **Tool loop** | Same `(tool, args_hash)` ≥3 times in an agent's last 10 calls, or the same `error_sig` ≥4 times in a row | Inject "you are repeating X; change approach or hand off"; on the second hit, end the session with `status=partial` |
| **Edit thrash** | The same file reverted or re-edited ≥5 times in one task with no verify pass in between | Requeue the task to a different model |
| **No progress** | Claimed task with no `verify` event for 20 min, or `turns > max_turns` | Expire the lease and requeue; after 3 attempts, escalate to a planner |
| **Stuck / dead** | No event from the agent for 5 min while it holds a lease | Kill the process and let the reaper reset the lease |
| **Runaway** | Commits > 10/min per agent, or run spend rate > 3× plan | Kill the run [cur-jul] |
| **Premature done** | Handoff `status=done` with `verifier_exit ≠ 0`, or no verify event | Reject the handoff; count it against the model's eval |
| **Contention** | Lease-claim collisions > 5% of claims; a file with >N conflicts/h; merge queue wait p95 > 10 min | Planner splits the file or task; flag a megafile [cur-jul] |
| **Hub overload** | One planner holding >2× the median of open children | Spawn a sub-planner and rebalance |
| **Provider pressure** | 429 or 402 rate > 2% over 5 min | Shift traffic to the next allowlisted provider; lower concurrency |

### 9.5 The "reps" loop protocol
1. **Spec.** Write the experiment row first: task, tier, baseline, the one variable being changed, the success metric, the budget cap and the kill rules. This is the orchestrator skill's "framing and strongest baseline", made mechanical.
2. **Run.** Fire and forget, with budget and kill switches armed. Every run gets a `config_hash`.
3. **Automated post-mortem.** Run the §9.3 queries, MAST tagging and detector hits, and generate `postmortem.md` with the same headings every time: outcome vs baseline, cost breakdown, top 5 failures with event links, contention, and anomalies.
4. **Human review (15 min).** Read the post-mortem and three sampled failed-task traces (prompt and response blobs). Write one hypothesis.
5. **Change one variable.** For example: worker model, fan-in, effort level, the Field Guide, verifier strictness, or turn cap.
6. **Rerun on the same task and seed corpus.** Run ≥2 reps per config at T0–T2; Anthropic found large effects show up on ~20 test queries [ant-research].
7. **Re-validate the harness on new models.** Harness parts go stale as models improve [harness]. Re-run the T0 baseline whenever a model changes [metr].

---

## 10. First three experiments

All three use a **local, pre-fetched corpus or repo**, like OpenAI's cached web snapshot [ns-vb], so variance in what the web returns doesn't contaminate comparisons. Each must pass its verifier precision check before any swarm run.

| | **E1: Parity port** | **E2: Cited research synthesis** | **E3: Oracle-partitioned build-out** |
|---|---|---|---|
| **Task** | Port a small, well-tested library or CLI you know (2–5K LOC, Python → TypeScript) with a **differential parity harness**: run both on the same inputs and diff the outputs. This is the Krieger and Prime pattern [migr] [prime] | From a pre-fetched set of ~30 papers (e.g. the arXiv list in §3), produce a cited claims table. Grade against a gold list of ~40 facts you write first | Implement a parser or library against a large existing conformance suite (e.g. a TOML or JSON-Schema test suite **[assumption: suite choice is mine]**). Each failing test group is a task; the suite is the oracle [carlini] |
| **Tier** | T0 vs T1 | T1 → T2 (islands per paper cluster + synthesizer + citation checker) | T2 → T3 |
| **Baselines to beat** | (a) Sonnet 5.5 single agent in Claude Code, 4 h; (b) DeepSeek-1017 single agent in the thin loop, 4 h | (a) Sonnet 5.5 single agent with the same token budget; (b) the T1 result | (a) T1 throughput × N/5 (linear projection); (b) Sonnet 5.5 single agent, 4 h |
| **Success metric** | Parity cases passing at 4 h; $ per passing case; human minutes to fix up. Pass: T1 ≥ baseline (a) on pass rate at ≤3× cost, *or* equal pass rate in ≤50% of wall-clock | Statement accuracy by type (data / literature / interpretation, as in Kosmos [kosmos]); citation validity (exact-match quote against the fetched text); gold coverage. Pass: accuracy ≥ baseline and coverage ≥ +20% | Scaling efficiency η ≥ 0.5 at T2 and ≥ 0.7 at T3; tests passing per $ and per hour; merge conversion; conflicts/h flat |
| **Budget (hard cap)** | $60. derived: (T0 Sonnet $4.5 + T1 $5.2) × 3 reps ≈ $29, plus 2× headroom | $40. derived: T1 $5 + T2 $9 per run, ×2 reps, plus headroom | $80. derived: T2 $9 + T3 $12 per run, ×2 reps; the pessimistic case is ~$277 per T2+T3 pair, so kill switches are mandatory |
| **What you learn** | Whether decomposition beats a strong single agent at all on your stack (Kim's 45% rule) | Whether islands and a blackboard beat one agent on breadth tasks, the best-evidenced MAS win [ant-research] | Whether infrastructure (CPU, disk, merge, 429s) or coordination limits scale, before you spend on T4 |

**After E3:** a T4 burst of 1000 agents for ≤30 min on a map-reduce or best-of-N variant of E2 or E3, with a hard cap of $100 (derived base $17, pessimistic $225). Do it only if E3 passes its gate, and only after a 250-agent rehearsal.

---

## 11. Reading list (in order)

1. **Cursor, "Agent swarms and the new model economics"** [cur-jul]. The most actionable primitives: decision ownership, megafiles, the Field Guide. Also cost by model mix.
2. **Carlini, "Building a C compiler with a team of parallel Claudes"** [carlini]. The simplest design that worked: leases in git, an oracle that partitions work, terse tool output.
3. **Kim et al., "Towards a Science of Scaling Agent Systems"** [kim]. When multi-agent helps at all, and the coordination overhead numbers.
4. **Cursor, "Towards self-driving codebases"** [cur-feb]. Hierarchy, the error-tolerance-plus-green-branch pattern, infrastructure hotspots.
5. **Anthropic, multi-agent research system** [ant-research]. Effort scaling, delegation specs, research-swarm operations.
6. **Anthropic, AI code migration playbook (Bun, Krieger)** [migr]. Judge first, throwaway run, build daemon, rerun the whole loop.
7. **Prime Intellect, Prime Agent in Rust** [prime]. Per-task role state machine, parity harness, 2k agents on 2 CPU nodes.
8. **MAST** [mast]. The failure taxonomy to tag your post-mortems with.
9. **Cognition, "Multi-Agents: What's Actually Working"** [cog-works]. Single-threaded writes, clean-context reviewers, when not to use a swarm.
10. **Silo-Bench** [silo]. Quantifies how chat-style coordination decays with N.
11. **Venkatesh & Cui** [elites]. Integration, not generation, is the bottleneck at large N.
12. **AlphaEvolve paper plus Tao et al.** [ae-paper] [ae-tao]. Population DB, evaluator cascade, and how searches exploit scorers.
13. **Anthropic, harness design for long-running apps** [harness]. Skeptical evaluator, sprint contracts, re-testing harnesses on new models.
14. **Stroebl et al. and Hu** [resample] [oracle]. Verifier false positives cap what more agents can buy.
15. **"Navier–Stokes lost in translation"** [ns-lost]. Why a passing formal check can still be the wrong claim.

---

## 12. Unresolved questions and evidence gaps

**Evidence gaps (in the sources):**
- **No controlled 25 → 100 → 1000 study on real coding work.** Evidence above 100 agents is from synthetic tasks or uncontrolled company posts (05). The 50–100 sweet spot is plausible but unproven.
- **Costs are mostly undisclosed.** Prime, Cursor's browser run and OpenAI Navier–Stokes give none. Run-level dollar figures exist only for Carlini (~$20k), Bun (~$165k) and Cursor's SQLite runs ($1.3k–10.6k), all [CR]. Rougher figures: FLT ~$300k [2nd], Gas Town "thousands $/month", Purdue $800/mo subscriptions vs >$15k metered [CR].
- **Prime:** task-store format, conflict handling and reviewer models are undisclosed.
- **OpenRouter:** the in-flight budget threshold and how the hold is estimated are unpublished.
- **OpenAI Navier–Stokes:** group size, roles inside a group, how often merges ran, and the message schema are undisclosed. The primary page returned 403 to the researchers, so its figures come via secondary pages.
- **Kimi K3 swarm:** no figures.
- **Several papers were read only as abstract or snippet:** Debate or Vote, AgentPrune, the blackboard papers, the Moltbook papers, the phase-transition paper, Prompt Infection (05, 06).
- **Chat coordination:** no peer-reviewed study of Slack- or Matrix-style chat for task-solving agents (06). §8's break point is derived from cost, not measured.
- **Subscriptions:** Max 5x weekly caps, OpenAI Pro weekly caps, and any parallel-session limits are unpublished. OpenAI's ToS text wasn't fetched.

**Unknowns that matter for your build. Resolve each by measuring or asking:**
1. **US-only definition.** Is US-HQ enough, or is a US datacenter required? If a datacenter is required, workers narrow to Morph (DeepSeek $0.075/$0.55), GMICloud (GLM-5.3-Flash $0.09/$0.30, ~$1.06 per 1K turns), CoreWeave and Venice (GLM-5.3-Flash $0.15/$0.50). Morph's cost per turn is ~1.4× DeepInfra's.
2. **OpenRouter in-flight budget.** What is the balance threshold, and is the hold based on `max_tokens` or on an estimate? Test with a 50-agent ramp at T2.
3. **Bedrock TPM.** Do cache reads count? This decides whether Bedrock Haiku supports ~320 or ~2,500 agents.
4. **Per-agent RSS** of Claude Code headless vs the thin loop. Measure at T0.
5. **DeepSeek V4.1-Flash-1017 quality and speed.** It is one day old. AA has no 1017 data, and its 0910 speed on DeepInfra is ~93 t/s, which is slow for interactive turns.
6. **Real turns/h and output tokens per turn** on your tasks. The standard turn is likely too heavy for build-bound work (Carlini calibration) and too light for reasoning-heavy models.
7. **EC2 vCPU prices** were not in the reports (§6.3 assumption).
8. **Haiku vs Luna speed.** 07 and 08 disagree (~137 vs ~190–235 t/s for Haiku).
9. **Sweet-spot validation.** Does η actually stay ≥0.5 at 100 agents on your workloads? E3 answers this.

---

## Sources

All URLs come from `reports/01–08`. In-text keys like [kim] link here. The visible list comes first; the raw reference definitions follow it.

- `ns-vb`: <https://venturebeat.com/technology/openai-solves-longstanding-math-problem-with-10-000-agent-swarm-but-cant-rule-out-benefitting-from-a-researchers-private-codex-data>
- `ns-wiki`: <https://en.wikipedia.org/wiki/Navier%E2%80%93Stokes_priority_controversy>
- `ns-cellcog`: <https://cellcog.ai/blog/openai-navier-stokes/>
- `ns-lean`: <https://github.com/openai/NavierStokesAndEuler>
- `ns-lost`: <https://arxiv.org/abs/2610.08144>
- `ns-clay`: <https://www.claymath.org/news/navier-stokes-announcement>
- `ns-bnn`: <https://www.bnnbloomberg.ca/business/artificial-intelligence/2026/09/08/openai-says-ai-solved-one-of-maths-hardest-problems-in-days/>
- `ns-ls`: <https://www.latent.space/p/ainews-openai-reports-navier-stokes>
- `ns-fortune`: <https://fortune.com/2026/09/08/openai-says-it-cracked-navier-stokes-math-grand-challenge-buckmaster-accusation-cheating-intimidation-tao-lament/>
- `ns-xeno`: <https://xenospectrum.com/en/openai-navier-stokes-singularity-clay-dispute/>
- `purdue`: <https://arxiv.org/html/2609.35719>
- `prime`: <https://www.primeintellect.ai/blog/prime-agent-rust>
- `prime-repo`: <https://github.com/PrimeIntellect-ai/prime-agent>
- `prime-sbx`: <https://primeintellect.ai/blog/sandboxes>
- `prime-rw`: <https://runtimewire.com/article/prime-intellect-prime-agent-rust-rewrite>
- `cur-jan`: <https://cursor.com/blog/scaling-agents>
- `cur-feb`: <https://cursor.com/blog/self-driving-codebases>
- `cur-jul`: <https://cursor.com/blog/agent-swarm-model-economics>
- `cur-sw`: <https://simonwillison.net/2026/jan/23/fastrender>
- `cur-sw-build`: <https://simonwillison.net/2026/jan/19/scaling-long-running-autonomous-coding>
- `cur-reg`: <https://www.theregister.com/2026/01/22/cursor_ai_wrote_a_browser/>
- `cur-hn`: <https://hn.svelte.dev/item/46649046>
- `cur-lin`: <https://skybrian-links.exe.xyz/link/100>
- `carlini`: <https://www.anthropic.com/engineering/building-c-compiler>
- `ccc-issue`: <https://github.com/anthropics/claudes-c-compiler/issues/1>
- `migr`: <https://claude.com/blog/ai-code-migration>
- `bun-tz`: <https://www.techzine.eu/news/devops/142873/bun-switches-from-zig-to-rust-with-claudes-help/>
- `ant-research`: <https://www.anthropic.com/engineering/multi-agent-research-system>
- `riemann`: <https://www.anthropic.com/research/riemann-zeta>
- `harness`: <https://www.anthropic.com/engineering/harness-design-long-running-apps>
- `cc-teams`: <https://code.claude.com/docs/en/agent-teams>
- `flt`: <https://thenextweb.com/news/anthropic-claude-fermat-last-theorem-lean-buzzard>
- `kimi-blog`: <https://www.kimi.ai/blog/kimi-k2-5>
- `kimi-paper`: <https://arxiv.org/abs/2602.02276>
- `kimi-help`: <https://www.kimi.com/help/agent/agent-swarm>
- `kimi-decoder`: <https://the-decoder.com/open-weight-kimi-k2-6-takes-on-gpt-5-4-and-claude-opus-4-6-with-agent-swarms/>
- `ae-paper`: <https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/AlphaEvolve.pdf>
- `ae-tao`: <https://terrytao.wordpress.com/2025/11/05/mathematical-exploration-and-discovery-at-scale/>
- `ae-infoq`: <https://www.infoq.com/news/2026/07/alphaevolve-generally-available/>
- `cosci`: <https://research.google/blog/accelerating-scientific-breakthroughs-with-an-ai-co-scientist/>
- `kosmos`: <https://arxiv.org/html/2511.02824v2>
- `sakana`: <https://sakana.ai/ai-scientist-nature/>
- `cog-dont`: <https://cognition.com/blog/dont-build-multi-agents>
- `cog-works`: <https://cognition.com/blog/multi-agents-working>
- `gastown`: <https://maggieappleton.com/gastown>
- `gastown-yegge`: <https://steve-yegge.medium.com/welcome-to-gas-town-4f25ee16dd04>
- `beads`: <https://github.com/steveyegge/beads>
- `codex-sub`: <https://learn.chatgpt.com/docs/agent-configuration/subagents>
- `codex-cloud`: <https://learn.chatgpt.com/docs/cloud>
- `codex-ni`: <https://developers.openai.com/codex/noninteractive>
- `kim`: <https://arxiv.org/abs/2512.08296>
- `mast`: <https://arxiv.org/abs/2503.13657>
- `elites`: <https://arxiv.org/abs/2604.02674>
- `yadav`: <https://arxiv.org/abs/2604.07821>
- `simas`: <https://arxiv.org/abs/2606.00655>
- `pappu`: <https://arxiv.org/abs/2602.01011>
- `phase`: <https://arxiv.org/abs/2601.17311>
- `demarzo`: <https://arxiv.org/abs/2409.02822>
- `forest`: <https://arxiv.org/abs/2402.05120>
- `dov`: <https://arxiv.org/abs/2508.17536>
- `wynn`: <https://arxiv.org/abs/2509.05396>
- `mad`: <https://arxiv.org/abs/2502.08788>
- `selfmoa`: <https://arxiv.org/abs/2502.00674>
- `macnet`: <https://arxiv.org/abs/2406.07155>
- `prune`: <https://arxiv.org/abs/2410.02506>
- `gdesigner`: <https://arxiv.org/abs/2410.11782>
- `maas`: <https://arxiv.org/abs/2502.04180>
- `bb1`: <https://arxiv.org/abs/2507.01701>
- `bb2`: <https://arxiv.org/abs/2510.01285>
- `silo`: <https://arxiv.org/abs/2603.01045>
- `agentsnet`: <https://arxiv.org/abs/2507.08616>
- `molt`: <https://arxiv.org/abs/2604.13052>
- `molt2`: <https://arxiv.org/abs/2602.09270>
- `infect`: <https://arxiv.org/abs/2410.07283>
- `monkeys`: <https://arxiv.org/abs/2407.21787>
- `resample`: <https://arxiv.org/abs/2411.17501>
- `oracle`: <https://arxiv.org/abs/2607.17531>
- `toolorch`: <https://arxiv.org/abs/2511.21689>
- `metr`: <https://arxiv.org/abs/2503.14499>
- `or-models`: <https://openrouter.ai/api/v1/models>
- `or-limits`: <https://openrouter.ai/docs/api/reference/limits>
- `or-routing`: <https://openrouter.ai/docs/guides/routing/provider-selection>
- `or-faq`: <https://openrouter.ai/docs/faq>
- `or-us`: <https://openrouter.ai/blog/announcements/us-in-region-routing>
- `aa-ds`: <https://artificialanalysis.ai/models/deepseek-v4-1-flash/providers>
- `aa-glm`: <https://artificialanalysis.ai/models/glm-5-3/providers>
- `ant-price`: <https://platform.claude.com/docs/en/about-claude/pricing>
- `ant-rl`: <https://platform.claude.com/docs/en/api/rate-limits>
- `ant-credits`: <https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers>
- `max-help`: <https://support.claude.com/en/articles/11145838>
- `ant-terms`: <https://www.anthropic.com/legal/consumer-terms>
- `cc-legal`: <https://code.claude.com/docs/en/legal-and-compliance>
- `sdk`: <https://code.claude.com/docs/en/agent-sdk/overview>
- `oai-price`: <https://learn.chatgpt.com/docs/pricing>
- `bedrock`: <https://aws.amazon.com/bedrock/pricing/>

<!-- reference definitions (render invisibly) -->


[ns-vb]: https://venturebeat.com/technology/openai-solves-longstanding-math-problem-with-10-000-agent-swarm-but-cant-rule-out-benefitting-from-a-researchers-private-codex-data
[ns-wiki]: https://en.wikipedia.org/wiki/Navier%E2%80%93Stokes_priority_controversy
[ns-cellcog]: https://cellcog.ai/blog/openai-navier-stokes/
[ns-lean]: https://github.com/openai/NavierStokesAndEuler
[ns-lost]: https://arxiv.org/abs/2610.08144
[ns-clay]: https://www.claymath.org/news/navier-stokes-announcement
[ns-bnn]: https://www.bnnbloomberg.ca/business/artificial-intelligence/2026/09/08/openai-says-ai-solved-one-of-maths-hardest-problems-in-days/
[ns-ls]: https://www.latent.space/p/ainews-openai-reports-navier-stokes
[ns-fortune]: https://fortune.com/2026/09/08/openai-says-it-cracked-navier-stokes-math-grand-challenge-buckmaster-accusation-cheating-intimidation-tao-lament/
[ns-xeno]: https://xenospectrum.com/en/openai-navier-stokes-singularity-clay-dispute/
[purdue]: https://arxiv.org/html/2609.35719
[prime]: https://www.primeintellect.ai/blog/prime-agent-rust
[prime-repo]: https://github.com/PrimeIntellect-ai/prime-agent
[prime-sbx]: https://primeintellect.ai/blog/sandboxes
[prime-rw]: https://runtimewire.com/article/prime-intellect-prime-agent-rust-rewrite
[cur-jan]: https://cursor.com/blog/scaling-agents
[cur-feb]: https://cursor.com/blog/self-driving-codebases
[cur-jul]: https://cursor.com/blog/agent-swarm-model-economics
[cur-sw]: https://simonwillison.net/2026/jan/23/fastrender
[cur-sw-build]: https://simonwillison.net/2026/jan/19/scaling-long-running-autonomous-coding
[cur-reg]: https://www.theregister.com/2026/01/22/cursor_ai_wrote_a_browser/
[cur-hn]: https://hn.svelte.dev/item/46649046
[cur-lin]: https://skybrian-links.exe.xyz/link/100
[carlini]: https://www.anthropic.com/engineering/building-c-compiler
[ccc-issue]: https://github.com/anthropics/claudes-c-compiler/issues/1
[migr]: https://claude.com/blog/ai-code-migration
[bun-tz]: https://www.techzine.eu/news/devops/142873/bun-switches-from-zig-to-rust-with-claudes-help/
[ant-research]: https://www.anthropic.com/engineering/multi-agent-research-system
[riemann]: https://www.anthropic.com/research/riemann-zeta
[harness]: https://www.anthropic.com/engineering/harness-design-long-running-apps
[cc-teams]: https://code.claude.com/docs/en/agent-teams
[flt]: https://thenextweb.com/news/anthropic-claude-fermat-last-theorem-lean-buzzard
[kimi-blog]: https://www.kimi.ai/blog/kimi-k2-5
[kimi-paper]: https://arxiv.org/abs/2602.02276
[kimi-help]: https://www.kimi.com/help/agent/agent-swarm
[kimi-decoder]: https://the-decoder.com/open-weight-kimi-k2-6-takes-on-gpt-5-4-and-claude-opus-4-6-with-agent-swarms/
[ae-paper]: https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/AlphaEvolve.pdf
[ae-tao]: https://terrytao.wordpress.com/2025/11/05/mathematical-exploration-and-discovery-at-scale/
[ae-infoq]: https://www.infoq.com/news/2026/07/alphaevolve-generally-available/
[cosci]: https://research.google/blog/accelerating-scientific-breakthroughs-with-an-ai-co-scientist/
[kosmos]: https://arxiv.org/html/2511.02824v2
[sakana]: https://sakana.ai/ai-scientist-nature/
[cog-dont]: https://cognition.com/blog/dont-build-multi-agents
[cog-works]: https://cognition.com/blog/multi-agents-working
[gastown]: https://maggieappleton.com/gastown
[gastown-yegge]: https://steve-yegge.medium.com/welcome-to-gas-town-4f25ee16dd04
[beads]: https://github.com/steveyegge/beads
[codex-sub]: https://learn.chatgpt.com/docs/agent-configuration/subagents
[codex-cloud]: https://learn.chatgpt.com/docs/cloud
[codex-ni]: https://developers.openai.com/codex/noninteractive


[kim]: https://arxiv.org/abs/2512.08296
[mast]: https://arxiv.org/abs/2503.13657
[elites]: https://arxiv.org/abs/2604.02674
[yadav]: https://arxiv.org/abs/2604.07821
[simas]: https://arxiv.org/abs/2606.00655
[pappu]: https://arxiv.org/abs/2602.01011
[phase]: https://arxiv.org/abs/2601.17311
[demarzo]: https://arxiv.org/abs/2409.02822
[forest]: https://arxiv.org/abs/2402.05120
[dov]: https://arxiv.org/abs/2508.17536
[wynn]: https://arxiv.org/abs/2509.05396
[mad]: https://arxiv.org/abs/2502.08788
[selfmoa]: https://arxiv.org/abs/2502.00674
[macnet]: https://arxiv.org/abs/2406.07155
[prune]: https://arxiv.org/abs/2410.02506
[gdesigner]: https://arxiv.org/abs/2410.11782
[maas]: https://arxiv.org/abs/2502.04180
[bb1]: https://arxiv.org/abs/2507.01701
[bb2]: https://arxiv.org/abs/2510.01285
[silo]: https://arxiv.org/abs/2603.01045
[agentsnet]: https://arxiv.org/abs/2507.08616
[molt]: https://arxiv.org/abs/2604.13052
[molt2]: https://arxiv.org/abs/2602.09270
[infect]: https://arxiv.org/abs/2410.07283
[monkeys]: https://arxiv.org/abs/2407.21787
[resample]: https://arxiv.org/abs/2411.17501
[oracle]: https://arxiv.org/abs/2607.17531
[toolorch]: https://arxiv.org/abs/2511.21689
[metr]: https://arxiv.org/abs/2503.14499


[or-models]: https://openrouter.ai/api/v1/models
[or-limits]: https://openrouter.ai/docs/api/reference/limits
[or-routing]: https://openrouter.ai/docs/guides/routing/provider-selection
[or-faq]: https://openrouter.ai/docs/faq
[or-us]: https://openrouter.ai/blog/announcements/us-in-region-routing
[aa-ds]: https://artificialanalysis.ai/models/deepseek-v4-1-flash/providers
[aa-glm]: https://artificialanalysis.ai/models/glm-5-3/providers
[ant-price]: https://platform.claude.com/docs/en/about-claude/pricing
[ant-rl]: https://platform.claude.com/docs/en/api/rate-limits
[ant-credits]: https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers
[max-help]: https://support.claude.com/en/articles/11145838
[ant-terms]: https://www.anthropic.com/legal/consumer-terms
[cc-legal]: https://code.claude.com/docs/en/legal-and-compliance
[sdk]: https://code.claude.com/docs/en/agent-sdk/overview
[oai-price]: https://learn.chatgpt.com/docs/pricing
[bedrock]: https://aws.amazon.com/bedrock/pricing/

**Local:** `README.md` (AWS limits, requirements); `data/openrouter/` (prices, `providers.json`); the Mattermost `docker-compose.yml` (team user cap) and the two agent-chat skills, both from [swarmtalk](https://github.com/mdobrien/swarmtalk).
