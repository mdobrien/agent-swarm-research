# LLM agent swarm orchestration: case studies (sourced, as of 2026-10-18)

Labels: **[CR]** means the company reported it. **[IV]** means it was independently verified or is publicly inspectable. **[2nd]** means it comes only from secondary press. Almost every scale number below is [CR].

---

## 1. Prime Intellect: rewriting Prime Agent in Rust (release Oct 9, 2026)
Source: https://www.primeintellect.ai/blog/prime-agent-rust

**Scale [CR]**
- **Rewrite phase:** 1,981 agents and 192.99B tokens, over "two weeks."
- **Performance hill-climb phase:** 228 agents and 35.70B tokens, over 3 days.
- **Combined:** 2,209 agents, 228.70B tokens and 16,758 messages between agents.
- **Compute:** GLM-5.3 served by Prime Inference, plus 10,000+ Prime Sandboxes.
- **Cost:** not disclosed.

**Harness:** Prime Agent ran its own rewrite. It uses a persistent Python REPL with `rlm.spawn(...)` to start recursive subagents that can message each other, and daemon-backed sessions. Repo: https://github.com/PrimeIntellect-ai/prime-agent (MIT, about 22k stars [IV]). Related paper: https://arxiv.org/abs/2608.23552.
- The orchestrators and their agents ran on two 8-core CPU nodes, each running more than 100 concurrent subagents. Compilation, type-checking and diffing were sent out to sandboxes.

**Sandbox technology:** each Prime Sandbox is a hardware-virtualized microVM with its own guest kernel. Prime positions it against gVisor containers. The VMM is not named. The platform reports more than 20k concurrent sandboxes [CR]. https://primeintellect.ai/blog/sandboxes (Sep 23, 2026)

| Primitive | Implementation |
|---|---|
| Decomposition | Root agent orders tasks topologically by dependency. In the hill-climb, profiling produced a "hypothesis backlog." |
| Roles | Four per task: Planner (spec, TypeScript ground-truth behavior, parity verifier), Implementer (own worktree), adversarial Reviewer (different model, separate context), Verifier (fresh sandbox). The root orchestrator writes no code. |
| Integration | One PR per feature, merged only after review and verification both pass. Failures go back to the Implementer with the findings. |
| Verification | Differential parity suites run the TypeScript and Rust versions side by side: TUI frame diffs, transcript and provider-request diffs, protocol message types, and a component-by-component feature audit. In the hill-climb, baseline and candidate run alternately on the same sandbox, plus neighboring benchmarks. Each accepted change becomes the new baseline. |
| Isolation | Git worktrees for code, plus microVM sandboxes. |
| Human role | Kept in the loop to find problems, direct changes and review results. Team set priorities together with the orchestrator. |

**Lessons [CR]**
- Parity tests "only verified the behavior they exercised." Dogfooding and beta-user traces caught the gaps.
- Keeping generation separate from verification reduced bias.
- The hill-climb deliberately had no numeric targets, because a fixed threshold becomes a stopping point.
- The code was split into 9 crates with a one-way dependency graph that Cargo enforces. The largest file is about 2.5k lines, versus about 15k in the TypeScript version.

**Caveats**
- The 13–14x startup speedup leaves out inference, so it does not show an end-to-end gain for users. https://runtimewire.com/article/prime-intellect-prime-agent-rust-rewrite
- The post does not say which model the "different model" Reviewer used.

---

## 2. Cursor: FastRender, then self-driving codebases, then swarm economics

**a) "Scaling long-running autonomous coding" (Jan 14, 2026).** https://cursor.com/blog/scaling-agents
- **Scale [CR]:** hundreds of concurrent agents. The browser ran for "close to a week" and produced more than 1M lines of code across 1,000 files, using "trillions of tokens."
- **Flat design that failed:** peer agents coordinated through one shared file.
  - With locks, agents held them too long or never released them: "Twenty agents would slow down to the effective throughput of two or three."
  - Optimistic concurrency was simpler but still left confusion.
  - With no hierarchy, agents became risk-averse and churned.
- **Replacement:** Planners (which can spawn sub-planners), then Workers (no coordination between workers; they push their own changes), then a Judge that decides each cycle whether to continue. Each cycle starts fresh.
- **Integrator role:** dropped because it was a bottleneck.
- **Model per role:** GPT-5.2 held up better than Opus 4.5 on long autonomous work (Opus "stopped earlier, took shortcuts"). GPT-5.2 also planned better than GPT-5.1-Codex.
- **Prompts:** mattered more than the harness for coordination.

**b) "Towards self-driving codebases" (Feb 5, 2026).** https://cursor.com/blog/self-driving-codebases
- **Scale [CR]:** "~1,000 commits per hour across 10M tool calls" in one week, with several hundred agents per machine.
- **Hierarchy:** the root planner owns scope and writes no code. Sub-planners own narrow slices. Workers use their own repo copy and send back a single handoff (results, concerns, deviations, findings) to the planner that asked for the work.
- **Error tolerance vs green commits:** requiring 100% correctness on every commit serialized the system. Cursor accepted a small, steady error rate and keeps a separate green branch with periodic snapshots and a fixup pass.
- **Designs that failed:** shared-state file, a rigid planner/executor/worker/judge pipeline, a continuous executor holding too many roles (stalled, claimed it was done too early), and a central integrator.
- **Infrastructure:** one large machine per run. Disk I/O from concurrent builds became the bottleneck, at "many GB/s."
- **Prompting:** numeric constraints ("Generate 20-100 tasks") worked better than vague instructions.

**c) "Agent swarms and the new model economics" (Jul 20, 2026).** https://cursor.com/blog/agent-swarm-model-economics
- **Test:** SQLite in Rust, built from its docs and graded with sqllogictest under a 4-hour cutoff.
- **Cost by model mix [CR]:** GPT-5.5 as both planner and workers cost $10,565, of which workers were $9,373. Opus 4.8 planner with Composer 2.5 workers cost $1,339, of which workers were $411. The planner was about two-thirds of the cost on a small share of tokens.
- **Token share:** workers used at least 69% of tokens, and more than 90% in most runs.
- **Custom VCS:** peaks around 1,000 commits/sec, versus about 1,000 commits/hr on Git for the browser run.
- **Old vs new harness (Grok 4.5) [CR]:**

| Measure | Old harness | New harness |
|---|---|---|
| Merge conflicts | >70,000 (before pause, under 2 h) | <1,000 (4 h) |
| Conflicts on hottest file | 7,771 | 47 |
| Crates | 54 | 9 |

- **Results:** suite pass rates were 11–77% on the old harness and 73–85% on the new one. Every new configuration eventually reached 100%.
- **Fixes for named failures:**
  - Split-brain (duplicate implementations): no two subtrees may decide the same question.
  - Planner contention: shared design docs, compile-checked references and a reconciler.
  - Lost or abandoned merges: a neutral third-party merge agent.
  - Megafiles: workers flag them, new commits are blocked, and an outside agent splits the file.
  - Ossification (agents avoid touching core code): intentional breakage is allowed with an explanatory comment, and the compiler surfaces the downstream failures.
- **Other mechanisms:** a "Field Guide" index.md injected into every agent under a line budget, and stacked review lenses that are deliberately decorrelated.
- **Model choice:** frontier models are needed for decomposition and design; cheap models can follow explicit specs. GPT-5.6 Sol was swapped out because of "runaway spirals."

**Caveats on FastRender**
- The Register reported an 88% CI job failure rate and quoted the Cursor CEO saying the browser "kind of" works. https://www.theregister.com/2026/01/22/cursor_ai_wrote_a_browser/
- HN critics said it depends heavily on Servo components (html5ever, cssparser), and a Taffy author confirmed Taffy is used. https://hn.svelte.dev/item/46649046
- Lin says the agents picked the dependencies and that Taffy was not intended. https://skybrian-links.exe.xyz/link/100
- The dependency list is [IV] (public). "Doesn't compile" is disputed [2nd].

---

## 3. Anthropic

**a) Carlini's C compiler (Feb 5, 2026).** https://www.anthropic.com/engineering/building-c-compiler
- **Scale [CR]:** 16 agents running Opus 4.6 for about 2 weeks, nearly 2,000 Claude Code sessions, 2B input and 140M output tokens, just under $20k.
- **Output:** about 100k lines of Rust that builds Linux 6.9 on x86, ARM and RISC-V, plus QEMU, FFmpeg, SQLite and Postgres.

| Primitive | Implementation |
|---|---|
| Decomposition | None centrally. Each agent picks the "next most obvious" failing test. |
| Queue/claim | A lock file in `current_tasks/*.txt` inside git. When two agents collide, git sync forces the second to choose another task. |
| Coordination | A bare upstream repo. No orchestrator and no messaging. |
| Integration | Pull, merge, push, remove lock. Conflicts were "frequent" and Claude resolved them. |
| Verification | GCC torture suite and similar suites (99% pass). A `--fast` mode runs a deterministic 1–10% sample per agent. Strict CI was added late. GCC used as an oracle plus delta debugging. |
| Isolation | A fresh Docker container per agent running in a `while true` loop. |
| Roles | Specialists for deduplication, performance, codegen efficiency, Rust design critique and docs. |

- **Failures:** late regressions; all 16 agents hit the same kernel bug and overwrote each other's fixes, until GCC split the work file by file; the 16-bit boot code generator went over the 32KB limit, so GCC is used for that phase; no native assembler or linker.
- **Lessons:** the verifier has to be nearly perfect, keep output small and greppable, make parallelism come from independent failing tests, and use an oracle when the work is one monolithic task.

**b) Multi-agent research system (Jun 13, 2025).** https://www.anthropic.com/engineering/multi-agent-research-system
- **Structure:** an Opus 4 lead with Sonnet 4 subagents, 3–5 run in parallel. It scored +90.2% over single-agent Opus 4 [CR].
- **Tokens:** usage alone explains 80% of performance variance on BrowseComp. Multi-agent runs use about 15x the tokens of a chat.
- **Failures:** spawning 50 subagents for simple queries, and duplicated work when delegation was vague.
- **Fixes:** effort-scaling rules written into prompts, and a delegation spec for each subagent (objective, output format, tools, boundaries).
- **Operations:** plan saved to memory, resume from checkpoints, rainbow deploys, and an LLM judge on a 0–1 rubric.
- **Remaining limit:** subagents run synchronously, so the slowest one blocks the lead.

**c) Claude Code agent teams (experimental).** https://code.claude.com/docs/en/agent-teams
- **Components:** a lead, peer teammates, a shared task list (pending, in progress, completed, with dependencies, claimed under file locks), and JSON mailboxes at `~/.claude/teams/{team}/inboxes/{agent}.json`.
- **Gates:** `TaskCompleted`, `TaskCreated` and `TeammateIdle` hooks; exit code 2 blocks the action.
- **Limits:** no nested teams, one team per session, task status "can lag."
- **Guidance:** 3–5 teammates with 5–6 tasks each, and each teammate owns its own files.

---

## 4. OpenAI Navier–Stokes run (announced Sep 8, 2026), orchestration only
Sources: https://openai.com/index/navier-stokes-solution/ (blocked for fetch; figures via the next two), https://venturebeat.com/technology/openai-solves-longstanding-math-problem-with-10-000-agent-swarm-but-cant-rule-out-benefitting-from-a-researchers-private-codex-data, https://en.wikipedia.org/wiki/Navier%E2%80%93Stokes_priority_controversy

**Scale [CR]**
- **Agents and time:** on the order of 10,000 concurrent agents in the winning group, 88 hours from launch on Sep 1 to resolution on Sep 5.
- **Navier–Stokes alone:** 2.7M messages and about 130B output tokens.
- **All problems attempted:** 4.9M messages and about 300B tokens.
- **Model:** an unreleased internal model, still in training.
- **Cost:** "millions of dollars," per Bubeck and Brown. Estimates of $10–40M exist only in secondary sources.

**Partitioning**
- Agent groups were assigned across open problems. Agents could talk only within their own group.
- They could run code and read a cached copy of the internet.
- About 100 agents produced an unforced Euler result in about 50 hours. That result was then given to the Navier–Stokes groups as a starting point, and resources were moved to that problem.
- Codex consolidated promising intermediate ideas across groups.

**Verification:** GPT-6 Astra formalized the proof in Lean in about 17 hours. The formalization is public (Lean 4.34.0-rc2) with a Comparator check [IV for buildability]. https://github.com/openai/NavierStokesAndEuler

**Caveats**
- "Navier-Stokes lost in translation" (Oct 6) argues that the Lean proof does not correspond to the natural-language proof. Lean checks a statement, not whether that statement faithfully represents the problem. http://arxiv.org/abs/2610.08144
- Priority dispute with Buckmaster and Alpöge, and OpenAI's statements about user and Codex data changed over time.
- Clay lists the problem as "active." https://www.claymath.org/news/navier-stokes-announcement

---

## 5. Kimi Agent Swarm with a PARL-trained orchestrator (K2.5 Jan 27, then K2.6 Apr 20, then K3)
Sources: https://www.kimi.ai/blog/kimi-k2-5, https://arxiv.org/abs/2602.02276, https://www.kimi.com/en/help/agent/agent-swarm

- **Design:** only the orchestrator is trained with RL. Subagents are frozen and spawned dynamically.
- **Reward:** r = λ₁·r_parallel + λ₂·r_finish + r_perf, with λ₁ and λ₂ annealed to 0 during training.
- **Serial collapse:** the orchestrator defaults to running everything itself. It is countered by rewarding parallelism early in training.
- **Spurious parallelism:** the orchestrator spawns many low-value subagents. It is countered by r_finish.
- **Latency metric:** CriticalSteps = Σ_t (S_main + max_i S_sub,i). More subtasks help only if they shorten the critical path.

**Scale [CR]**
- **K2.5:** up to 100 subagents and 1,500 steps.
- **K2.6:** up to 300 subagents and more than 4,000 tool calls, with 3–4.5x fewer critical steps and up to 80% lower runtime.
- **K3:** the help page names "K3 Swarm" but gives no figures.

**Caveat:** these are product ceilings, not typical runs. Credit cost is "several times" that of a normal agent task.

---

## 6. Other instructive efforts

**AlphaEvolve, Google DeepMind (May 14, 2025).** https://deepmind.google/discover/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/
- **Loop:** prompt sampler, then a Gemini Flash (breadth) and Pro (depth) ensemble, then automated evaluators, then an evolutionary program database.
- **Results [CR]:** about 0.7% of Google's fleet compute recovered, a 4x4 complex matrix multiplication in 48 scalar multiplications, and improvements on about 20% of more than 50 open problems.
- **Limit:** needs an automated evaluator.

**Google AI co-scientist (Feb 19, 2025).** https://research.google/blog/accelerating-scientific-breakthroughs-with-an-ai-co-scientist/
- **Structure:** a Supervisor puts specialist agents (Generation, Reflection, Ranking, Evolution, Proximity, Meta-review) on a worker queue.
- **Verifier:** an Elo tournament, which is explicitly not ground truth.
- **Validation:** wet-lab results for AML drug repurposing and liver fibrosis [CR, partly lab-validated].

**Cognition (Devin).**
- "Don't Build Multi-Agents" (Jun 12, 2025): actions carry implicit decisions, and the Flappy Bird example shows style drift between subagents. https://cognition.com/blog/dont-build-multi-agents
- "Multi-Agents: What's Actually Working" (Apr 22, 2026): keep writes single-threaded and add agents as intelligence, not actions. https://cognition.com/blog/multi-agents-working
  - Works: generator–reviewer loops with a clean-context reviewer (about 2 bugs per PR, 58% severe [CR]); "smart friend" escalation to a larger model; manager–child delegation over an internal MCP.
  - Does not work yet: parallel-writer swarms, and naive managers that over-prescribe or assume shared state with children.
  - Demo-scale successes had "simple, verifiable success criteria."

**Gas Town, Steve Yegge (Jan 2026).** https://maggieappleton.com/gastown, https://steve-yegge.medium.com/welcome-to-gas-town-4f25ee16dd04
- **Roles:** Mayor (never codes), Polecats (temporary workers), Witness (supervisor), Refinery (merge queue and conflict resolution), Deacon and Dogs (maintenance).
- **State:** "Beads" are JSON work items stored in Git, so sessions are disposable while identity and work persist. https://github.com/steveyegge/beads
- **Scale and cost:** dozens of agents and thousands of dollars a month.
- **Critiques:** ad-hoc design, an unreliable Mayor, and token burn [2nd].

---

## Cross-case synthesis

### Primitives that recur

| Primitive | Where it appears |
|---|---|
| **Hierarchy where planners never code** | Cursor root planner and sub-planners; Prime Agent root orchestrator; Gas Town Mayor; Anthropic lead; Kimi orchestrator; co-scientist Supervisor. The exception is Carlini's flat design at 16 agents, which only worked because tests partitioned the work. |
| **Strong model plans, cheap model executes** | Cursor ($1.3k vs $10.6k; workers use more than 90% of tokens); Anthropic (Opus lead, Sonnet subagents); AlphaEvolve (Flash for breadth, Pro for depth); Cognition (smart friend). |
| **Git as the coordination medium** | Lock files (Carlini), worktrees (Prime Agent), Beads (Gas Town), Cursor's custom VCS at 1k commits/sec. Mailboxes and handoffs carry messages; shared mutable state files fail. |
| **Generation separated from adversarial review** | Prime Agent Reviewer uses a different model and context; Cursor uses decorrelated review lenses; Cognition uses a clean-context reviewer. |
| **Machine verifier as ground truth** | Parity and differential suites (Prime Agent), sqllogictest (Cursor), GCC torture suite and GCC oracle (Carlini), Lean (OpenAI), automated evaluators (AlphaEvolve). Elo (co-scientist) is the weak version. |
| **Isolation** | Container (Carlini), microVM (Prime Agent), VM per child (Devin), worktree or repo copy (Cursor). |
| **Small injected shared context** | Cursor Field Guide (line budget); AGENT_PROMPT.md (Carlini); memory or plan file (Anthropic). |
| **Fresh restarts over long sessions** | Cursor fresh cycles; Carlini `while true` loop; Gas Town disposable sessions. |

### Failure modes that recur

| Failure mode | Where it showed up |
|---|---|
| **Coordination through shared state collapses** | Lock contention dropped 20 agents to 2–3 agents' worth of throughput (Cursor); 70k merge conflicts; hot files and megafiles. |
| **Central integrator becomes the bottleneck** | Cursor dropped it twice. Prime Agent and Gas Town kept a gated merge, at lower throughput. |
| **Requiring green on every commit serializes the swarm** | Cursor. The fix is a tolerated error rate plus a separate green branch. |
| **Split-brain and implicit decisions** | Duplicate implementations (Cursor, 54 crates); Flappy Bird style drift (Cognition). Fix: assign each design decision to exactly one owner. |
| **Everyone attacks the same bug** | Carlini's kernel bug. Fix: an oracle that partitions the work. |
| **Wrong amount of parallelism** | Serial collapse and spurious parallelism (Kimi); 50 subagents for a trivial query (Anthropic). |
| **Ossification and risk aversion** | Cursor's old and new harnesses. |
| **Verifier gaps get exploited or missed** | Parity only covers what it exercises (Prime Agent); a Lean statement that doesn't match the natural-language proof (OpenAI); "passes tests but no human checked" (Carlini). |
| **Cost and throughput limits outside the models** | Disk I/O (Cursor); worker tokens dominate spend; most cases do not disclose cost. |
| **Model-specific pathologies** | Opus 4.5 stopping early; GPT-5.6 Sol runaway spirals. Each role needs its own model evaluation. |

### Credibility
- Every headline scale figure is self-reported.
- What is independently inspectable: the Prime Agent repo, Cursor FastRender's dependency list, OpenAI's Lean repository, and Kimi's arXiv paper.
- Independent critiques exist for FastRender (The Register, HN) and Navier–Stokes (arXiv 2610.08144, Clay).
- Cognition notes that every swarm success so far had an unusually clean verifier.

---

### Unresolved questions
- Prime Agent: cost, the Reviewer's "different model," and the microVM VMM are not disclosed.
- OpenAI's primary page returned 403 and the archive.org copy could not be fetched, so the OpenAI figures come from VentureBeat and Wikipedia's citations of it.
- No public figures exist for K3 Swarm. I didn't fetch the full K2.5 PARL paper body, so the reward details come from the Kimi blog.
- Cursor has not published the browser run's token count, beyond "trillions."
- I did not research Sakana or large SWE-bench swarms because of the word limit.
