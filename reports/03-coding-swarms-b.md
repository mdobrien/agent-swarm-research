# Large-scale coding swarms: primitives and lessons (research notes, as of 2026-10-18)

**Legend:** **[CR]** = company or author reported. **[IV]** = independently verified or checked by a third party. **[2nd]** = secondary coverage only.
**Caveat:** I read the pages through a summarizing fetch tool. Check exact figures and model names against the linked pages before quoting them.

---

## 1. Prime Intellect: "Rewriting Prime Agent in Rust" (Oct 9, 2026)
Primary source: [primeintellect.ai/blog/prime-agent-rust](https://www.primeintellect.ai/blog/prime-agent-rust) (authors K. Thomas, S. Müller, S. Karten). Secondary: [RuntimeWire](https://runtimewire.com/article/prime-intellect-prime-agent-rust-rewrite).

- **Scale [CR]:** Your numbers check out against the activity chart. Total is 2,209 agents, 228.70B tokens and 16,758 agent-to-agent messages, split as:
  - Rust implementation: 1,981 agents, 192.99B tokens.
  - Performance hillclimb: 228 agents, 35.70B tokens.
  - The prose rounds these to "2,000+ agents, 200B+ tokens, 10,000+ Prime Sandboxes, GLM-5.3 on Prime Inference".
  - Wall-clock: the rewrite took "over two weeks", the hillclimb 3 days, then several more weeks of polish.
  - **No $ cost is reported.**
- **Harness/orchestrator [CR]:** Prime Agent orchestrated its own rewrite (the reference calls it "a self-improving RLM harness").
  - A single root agent wrote no product code. It split the work into a topologically sorted task list, monitored tasks, merged finished work and agreed priorities with humans.
  - A second orchestrator ran the hillclimb.
  - Compute: orchestrators and agents ran on **two 8-core on-demand CPU nodes**, each holding 100+ concurrent subagents plus their CPython kernels. Compile, type-check and diff ran in Prime Sandboxes.
  - The daemon "relays messages between agents". The mechanism is not described.
- **Roles / state machine [CR]:** Each task goes Planner → Implementer → Reviewer → Verifier.
  - Planner: writes the spec, the ground-truth TypeScript behaviour and a parity verifier.
  - Implementer: works in its own git worktree.
  - Reviewer: adversarial, uses a *different model* in a separate context.
  - Verifier: compiles and runs parity checks in a fresh sandbox.
  - A failure loops the task back to the implementer with findings. The PR merges only when both review and verification pass.
  - Stated reason: the author of code is biased when judging it.
  - Plan: generalize this into a "factory of finite state machines".
- **Architecture [CR]:** 9 crates with a one-way dependency graph enforced by Cargo.
  - The TUI depends only on a shared-types crate, which also holds the single daemon protocol definition.
  - Platform code sits behind traits; Windows support came from implementing them.
  - Largest file went from about 15k lines in TypeScript to about 2.5k in Rust.
- **Gating [CR]:**
  - Differential TUI parity: the TypeScript and Rust binaries run against a scripted model and the rendered terminal frames are diffed.
  - Diffs of transcripts and provider requests.
  - Checks of every protocol message type.
  - A component-by-component audit marking each part matching, partial or missing.
  - Hillclimb merges needed 2 reviewers on different frontier models; 144+ experiment and audit records were logged.
  - Benchmark noise checks withheld unstable results, and builds ran in alternating order.
- **Not disclosed:** task store format, queue mechanics, how conflicts were resolved, cost, reviewer model names.
- **What broke [CR]:**
  - Parity tests "only cover what they exercise". Daily dogfooding and beta-user traces found bugs and missing behaviour outside that coverage. No specific bugs are named.
  - Humans still found problems, directed changes and reviewed all results.
  - No numeric targets were given to the hillclimb, because a threshold becomes a stopping point.
- **Results:** cold start 14.18× faster, but the comparison table says 13.22×; the post has internal inconsistencies. RuntimeWire notes the benchmarks exclude inference and don't show better end-to-end results for customers. **No independent verification found.**

## 2. Cursor: FastRender and the swarm research series (Wilson Lin)
- **"Scaling long-running autonomous coding" (Jan 14, 2026)** ([cursor.com/blog/scaling-agents](https://cursor.com/blog/scaling-agents)) [CR]
  - Hundreds of concurrent agents; browser at 1M+ LOC across about 1k files in about a week, using "trillions of tokens".
  - Other runs: Solid→React migration (+266K/−193K over 3 weeks); Java LSP (550K LOC); Win7 emulator (1.2M LOC); Excel clone (1.6M LOC).
- **Why flat coordination failed:**
  - A shared coordination file guarded by locks: agents held locks too long, never released them, crashed while holding them, or edited without locking. **20 agents performed like 2–3.**
  - Optimistic concurrency was more robust, but with no hierarchy agents became risk-averse, made small safe changes and churned.
  - Fix: **planners and recursive sub-planners create tasks; workers execute in isolation without coordinating with each other; a judge decides at the end of each cycle whether to continue, and the next cycle starts fresh.**
  - An **integrator** agent for quality and conflicts "created more bottlenecks than it solved" and was removed, since workers could resolve their own conflicts.
- **Model choice:**
  - GPT-5.2 was better at long autonomous work and a better planner than GPT-5.1-Codex.
  - Opus 4.5 "stops earlier and takes shortcuts".
  - They now assign the best model per role.
  - Quote: "The harness and models matter, but the prompts matter more."
- **"Towards self-driving codebases" (Feb 5, 2026)** ([cursor.com/blog/self-driving-codebases](https://cursor.com/blog/self-driving-codebases)) [CR]
  - Throughput: about 1,000 commits/hr peak and 10M tool calls in a 1-week run; "many thousands" of agents overall, with runs peaking at "several hundred".
  - The architecture went through six stages:
    1. Single Opus agent.
    2. Rust harness on a single VM.
    3. Shared file.
    4. Planner, executor and judge roles.
    5. A continuous executor, which got overloaded.
    6. The final design: a root planner that does no coding, recursive subplanners, and workers on their own repo copies that each submit one handoff upward. Planners keep receiving updates after they consider themselves "done".
  - **Error tolerance:** requiring every commit to be 100% correct serialized the system, because one typo stalled everyone. They accepted a small, stable error rate fixed by other agents, plus a final "green" branch with periodic snapshots and a fixup pass.
  - Infra:
    - One large machine per run, avoiding distributed-systems work.
    - Disk became the hotspot (many GB/s of build artifacts).
    - Git and Cargo locks were bottlenecks.
    - Splitting into self-contained crates gave "multiple times more throughput".
  - Observability: every message, action and output was logged with timestamps, and the logs were mined (e.g. mass `git restore` contention).
  - Other failures:
    - Vague specs.
    - Missing timeouts.
    - Resource leaks and deadlocks.
    - Unwanted dependencies (fixed with a dependency policy).
    - A first architecture that couldn't evolve.
- **Wilson Lin interview** ([simonwillison.net/2026/jan/23/fastrender](https://simonwillison.net/2026/jan/23/fastrender)) [CR]
  - Peak was **about 2,000 concurrent agents**, about 300 per machine, with work streams split across machines. Nearly 30k commits, "thousands of commits per hour" at peak.
  - A demo snapshot showed 9 planners and 111 active tasks.
  - Runs can't be steered, only stopped.
  - GPT-5.2's vision was used for screenshot-vs-golden diffs. Specs are vendored as git submodules.
  - Most commits had no merge conflicts thanks to partitioning.
- **Independent checks [IV]:**
  - [Willison built and ran it](https://simonwillison.net/2026/jan/19/scaling-long-running-autonomous-coding) after a README fix. It rendered mostly correctly, but **CI had been failing** at announcement.
  - Critics reported it didn't compile and that it uses html5ever, cssparser and rquickjs ([HN](https://news.ycombinator.com/threads?id=nindalf), [SecurityLab](https://www.securitylab.ru/news/568508.php) [2nd]).
  - Lin admitted agents chose dependencies, including vendored Taffy, which went against the from-scratch goal.
  - Note the gap: "~2k" agents comes from the interview, while the blog says "several hundred" per run.
- **"Agent swarms and the new model economics" (Jul 20, 2026)** ([cursor.com/blog/agent-swarm-model-economics](https://cursor.com/blog/agent-swarm-model-economics)) [CR]
  - Task: SQLite in Rust from the 835-page manual only, graded against a hidden sqllogictest suite.
  - Cost: **Opus 4.8 planner + Composer 2.5 workers = $1,339, vs $10,565 for GPT-5.5 as both planner and worker.** Workers used ≥69% of tokens (usually >90%), but the frontier planner was about ⅔ of cost.
  - A custom VCS reached about **1,000 commits/sec**, vs about 1k/hr on git.
  - Old vs new swarm:
    - Merge conflicts: 70k+ vs <1k.
    - Hottest file: 7,771 conflicts (from 1,173 agents) vs 47.
    - Crates: 54 vs 9.
    - Engine LOC: 64k vs 9.9k.
  - New primitives:
    - Planners own design decisions, with no two subtrees deciding the same question.
    - Shared design docs with compile-checked references, plus a *reconciler* agent.
    - A neutral merge-conflict agent.
    - "Megafile" flags that block commits until the file is split.
    - "Licensed intentional breakage" (out-of-scope core changes allowed with a comment).
    - Stacked review lenses decorrelated by model and transcript access.
    - A self-authored "Field Guide" index auto-injected into every agent, with a line budget.
  - Failure modes:
    - Split-brain design.
    - Planner contention.
    - Ossification (agents avoid touching core code).
    - Runaway spirals: the old Grok run made 68k commits in 2h, mostly churn.
    - GPT-5.6 Sol was too sensitive to emphasized wording, so they fell back to GPT-5.5.

## 3. Anthropic: Carlini's 16-agent C compiler (Feb 5, 2026)
Primary source: [anthropic.com/engineering/building-c-compiler](https://www.anthropic.com/engineering/building-c-compiler) [CR]

- **Scale:** 16 parallel Opus 4.6 agents, about 2,000 Claude Code sessions, 2B input and 140M output tokens, **just under $20k**, 2 weeks. About 100k lines of Rust; builds Linux 6.9 on x86, ARM and RISC-V.
- **Harness:**
  - A bash `while true` loop relaunching Claude Code with `--dangerously-skip-permissions`.
  - One Docker container per agent, each cloning from a bare repo mounted at `/upstream` and pushing back.
- **Coordination:**
  - Lock files in `current_tasks/`; git push races break ties between agents claiming the same task.
  - Frequent merge conflicts, which Claude resolved.
  - **No orchestrator, no messaging, no goal manager.** Each agent picks the "next most obvious" problem.
- **Tests as oracle:**
  - About 99% pass rates on suites including GCC torture tests.
  - Stricter CI was added late because new features kept breaking old ones.
  - For the kernel, GCC was a known-good oracle: compile random files with GCC and the rest with ccc, then delta-debug the failing pairs.
- **What parallelized:** independent failing tests, and later one OSS project per agent (SQLite, Redis, Lua…).
- **What didn't:** the kernel build was one monolithic task. All 16 agents hit the same bug and overwrote each other's fixes until the GCC-oracle split.
- **Specialist roles:** dedup, compiler performance, generated-code performance, Rust-design critic, docs.
- **Advice for LLM-facing harnesses:**
  - Print only a few lines; write full logs to files with `ERROR` greppable on one line.
  - Precompute summary statistics.
  - Counter "time blindness" with a `--fast` deterministic 1–10% sample per agent.
  - Keep READMEs and progress files updated, since every container starts with no context.
- **Limits [CR]:**
  - No 16-bit x86 codegen (it falls back to GCC) and no assembler or linker of its own.
  - Its optimized output is less efficient than GCC with optimizations *off*.
- **[IV]:** [Issue #1, "Hello world does not compile"](https://github.com/anthropics/claudes-c-compiler/issues/1): missing `stddef.h`/`stdarg.h`; works with explicit `-I` paths. The [README](https://raw.githubusercontent.com/anthropics/claudes-c-compiler/main/README.md) itself says "do not use… not validated".

## 4. Official multi-agent guidance
- **Claude Code agent teams** ([docs](https://code.claude.com/docs/en/agent-teams), experimental, behind `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`)
  - Primitives:
    - A lead.
    - Teammates, each with its own context.
    - A shared task list (pending / in-progress / completed, with dependencies; **claiming uses file locking**).
    - Per-agent JSON mailboxes.
    - Hooks `TeammateIdle`, `TaskCreated` and `TaskCompleted` (exit code 2 blocks and sends feedback).
  - Guidance:
    - **Start with 3–5 teammates** and 5–6 tasks per teammate.
    - Token cost scales linearly.
    - Avoid two teammates editing the same file.
    - Research and review are the easiest wins.
  - Limits: no nested teams, the lead is fixed, task status can lag and block dependent tasks, and leads stop early.
- **Anthropic migration playbook** ([claude.com/blog/ai-code-migration](https://claude.com/blog/ai-code-migration), Jul 16, 2026) [CR]
  - Steps: build a "strong judge" first and validate it on broken code; write a rulebook; run a throwaway stress-test migration; then a mechanical, resumable queue → compile-fix → run → parity.
  - Quote: "fix the process (loop) that produced the code".
- **OpenAI Codex**
  - [Cloud tasks](https://learn.chatgpt.com/docs/cloud): each task gets its own workspace from a published environment, with per-environment network allowlists, ending in commit or PR.
  - [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents):
    - Concurrency is capped by `agents.max_concurrent_threads_per_session`; examples use 6–8, and no default is stated.
    - Subagents **inherit the parent sandbox**; there's no separate read-only isolation.
    - Guidance: "use parallel agents for read-heavy tasks… be more careful with parallel write-heavy workflows".
  - I found no official guidance for 100+ agent swarms.

## 5. Other notable efforts
- **Bun Zig→Rust port** ([Anthropic](https://claude.com/blog/ai-code-migration)) [CR]
  - About 1M LOC in under 2 weeks; **5.9B uncached input + 690M output tokens ≈ $165k**; 100% of the existing tests passing in CI before merge.
  - **19 regressions after merge**, all since fixed.
  - Smaller models implement, larger models review.
  - Two adversarial reviewers, with a third agent breaking ties.
  - **A single build daemon is the only process allowed to rebuild**, batching fixer patches.
  - Secondary coverage cites "dozens" of parallel agents and an 11-day timeline ([Techzine](https://www.techzine.eu/news/devops/142873/bun-switches-from-zig-to-rust-with-claudes-help/), [Stackademic](https://blog.stackademic.com/bun-is-leaving-zig-for-rust-and-zig-is-mostly-fine-b1219f195f0d)) [2nd]; LOC figures differ between them.
- **Krieger Python→TypeScript port** (same Anthropic source) [CR]
  - 165k LOC over a weekend; "hundreds of agents"; about 27M tokens.
  - 8 phase gates and 3 adversarial review rounds; a parity diff of every command against the Python original.
  - **The full migration ran 3×, and the first two outputs were discarded.**
- **ProgramBench** ([arXiv 2605.03546](https://arxiv.org/abs/2605.03546), May 2026; Yang, Press et al.)
  - 200 rebuild-from-binary-plus-docs tasks (FFmpeg, SQLite, PHP…), with tests generated by agent-driven fuzzing, across 9 models.
  - **No task was fully solved; the best model passed ≥95% of tests on only 3% of tasks.** Models favour monolithic single-file designs.
  - It appears to test single agents. It's relevant to swarms because decomposition is the weak point.
- **Fleet migration of 500+ micro-frontends** ([GitNation talk](https://gitnation.com/contents/from-one-repo-to-hundreds-building-an-ai-agent-fleet-for-large-scale-code-migrations)) [2nd/CR]: cost-aware model routing, risk-ordered rollout, and some repos still needed a human.

---

## Cross-cutting: recurring primitives
1. **Hierarchy over flat peers.** Planners that never code and workers that never plan; Cursor credits the gain mainly to context efficiency ([Cursor Jul](https://cursor.com/blog/agent-swarm-model-economics)). Carlini's flat design worked only at 16 agents with a strong oracle.
2. **A task graph plus claiming.**
   - Prime: a topologically sorted list.
   - Claude Code: a task list with dependencies and file-lock claiming.
   - Carlini: lock files in git.
   - Cursor dropped *shared-state locks* at scale.
3. **Isolation per worker:** worktrees (Prime), containers with a cloned repo (Carlini), repo copies (Cursor), fresh sandboxes for verification (Prime).
4. **Generation separated from verification:**
   - Adversarial reviewers in separate contexts, using a *different model* (Prime, Bun, Cursor's "decorrelated lenses").
   - Review is cheap compared with the work it audits.
5. **A mechanical oracle as the merge gate:** differential/parity tests against a reference (Prime TS↔Rust, Bun's suite, Krieger's diff, Carlini's GCC oracle, Cursor's hidden sqllogictest).
6. **Model tiering by role:** frontier models plan and review, cheap models implement. Cursor reports about 8× cost spread.
7. **Modular structure as a throughput lever:** 9 crates in both Prime and the new Cursor run; Cursor saw multiple× gains from crate splits.
8. **Serialized chokepoints only where they're physical:** a single build daemon (Bun), a root agent as merger (Prime).
9. **LLM-shaped observability:**
   - Terse output with log files on disk, and sampled tests (Carlini).
   - Full timestamped transcripts mined after the fact (Cursor).
   - Experiment ledgers (Prime).
   - A shared, budgeted "Field Guide" for agents (Cursor).
10. **Periodic fresh starts and drift resets:** a judge per cycle, scratchpad rewrites, auto-summarization (Cursor).

## Cross-cutting: recurring failure modes
- **Lock contention and stale locks** collapse throughput (Cursor: 20 agents → 2–3).
- **Monolithic tasks or files** make agents trample each other: Carlini's kernel, Cursor's megafiles and 7,771-conflict hotspot, ProgramBench's single-file bias.
- **Central integrators or gates become bottlenecks** (Cursor removed theirs). Strict per-commit green **serializes** the swarm, so the fix is tolerating a small error rate plus a final green branch.
- **Risk aversion and ossification:** agents avoid core or hard work and churn small changes.
- **Split-brain design and planner contention:** duplicate inconsistent implementations, 54 crates instead of 9.
- **Runaway spirals and churn:** 68k commits in 2h; model sensitivity to emphasized prompt wording.
- **Oracle gaps give false confidence:**
  - Prime's parity holes surfaced in dogfooding.
  - Bun had 19 post-merge regressions.
  - Carlini's "hello world" failed outside the test harness.
  - FastRender's CI was red at announcement.
- **Spec and dependency drift:** agents pull in libraries that violate "from scratch" (FastRender/Taffy) or build obscure features from vague specs.
- **Infrastructure hotspots:** disk I/O from hundreds of builds, git/Cargo lock contention, a git ceiling of about 1k commits/hr, which led Cursor to a custom VCS.
- **Early-stopping and status lag:** leads or teammates declare done prematurely (Claude Code docs, Cursor's Opus 4.5 notes).

**Unresolved:**
- Prime has no $ cost, task-store or conflict-handling details, and no reviewer model names.
- No public run-level agent count or token totals for Cursor's SQLite runs.
- There's no official OpenAI or Anthropic guidance for 100+ agent swarms specifically.
- The secondary-only Bun details (agent count, 11 days) are unconfirmed.