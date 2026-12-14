# Scaling LLM multi-agent systems: literature, 2024–2026

**How I checked:** I read the arXiv abstract page for each paper, and the full HTML for 2512.08296, 2604.02674, 2606.00655, MacNet, More-Agents and 2409.02822. Items marked **[unverified]** come only from search snippets or secondary sources.

**One correction to your brief:** "180 configs" is from v1 of 2512.08296 (Dec 2025). The current v3 (8 Apr 2026) reports **260 configs on 6 benchmarks**, and some numbers changed between versions. I note below which version each number comes from.

---

## 1. Core scaling and failure studies

**Kim et al., "Towards a Science of Scaling Agent Systems," arXiv 2512.08296 (Google/MIT et al.; v1 Dec 2025, v3 Apr 2026).** https://arxiv.org/abs/2512.08296
- **Setup:** controlled comparison of a single agent (SAS) against four multi-agent (MAS) architectures (Independent, Centralized, Decentralized, Hybrid) on 3 LLM families. v1 covered 180 configs and 4 benchmarks; v3 covers 260 configs and 6 benchmarks.
- **Baseline paradox:** once the single-agent baseline exceeds about 45% accuracy, coordination returns go flat or negative (v1: β=−0.408, p<0.001; v3: β=−0.236, p=0.004).
- **Error amplification (trace level):** Independent 17.2×, Decentralized 7.8×, Hybrid 5.1×, Centralized 4.4×, SAS 1.0×. In the v3 regression the main effect is not significant (p=0.658); the authors attribute the gaps mainly to overhead.
- **Coordination tax (v3 Table 5):**

| Architecture | Token overhead vs SAS | Avg turns | Success per 1K tokens |
|---|---|---|---|
| SAS | – | 7.2 | 67.7 |
| Independent | +58% | 11.4 | 42.4 |
| Decentralized | +263% | 26.1 | 23.9 |
| Centralized | +285% | 27.7 | 21.5 |
| Hybrid | +515% | 44.3 | 13.6 |

- **Turns grow super-linearly with agent count:** T = 2.72·(n+0.5)^1.724 (R²=0.974). Only 1–4 agents were tested, and the authors report a "hard resource ceiling" beyond 3–4 agents at fixed budget.
- **Message density:** success saturates at about 0.39 messages per turn.
- **Tools:** the tool-count × efficiency interaction is the largest effect (β=−0.096). Tasks with ≤4 tools show negligible effect.
- **Per-task deltas vs SAS:** Finance Agent +80.8% (Centralized); BrowseComp-Plus +9.2%; PlanCraft −39% to −70%; SWE-bench Verified −2% to −15%; Terminal-Bench as low as −19%. The mean MAS delta is −0.3%.
- **Prediction:** the model picks the best architecture for 87% of held-out configs.
- **Implication:** use MAS only for decomposable, parallel work where the single agent is weak (<45%). Use a centralized verifier to contain error. Sequential and tool-heavy work should stay single-agent. Budget roughly 3–6× tokens for coordination.

**Cemri et al., "Why Do Multi-Agent LLM Systems Fail?" (MAST), arXiv 2503.13657 (UC Berkeley; Mar 2025, v3 Oct 2025).** https://arxiv.org/abs/2503.13657
- 14 failure modes in 3 categories: system design/specification, inter-agent misalignment, and task verification.
- Built from 150 traces with expert annotation (κ=0.88), then scaled to MAST-Data, 1,600+ traces from 7 frameworks. Ships an LLM-as-judge annotator.
- **Implication:** most failures are spec/role ambiguity and weak verification, not model capability. Instrument traces against MAST categories, and add explicit termination and verification steps.

**Venkatesh & Cui, "Do Agent Societies Develop Intellectual Elites? The Hidden Power Laws of Collective Cognition in LLM MAS," arXiv 2604.02674 (Apr 2026).** https://arxiv.org/abs/2604.02674
- The NeurIPS 2026 listing uses the title "Why More Agents Do Not Always Help: Empirical Power Laws of Coordination in LLM Agent Societies" (https://neurips.cc/virtual/2026/174839). arXiv has only v1 under the "Elites" title. The title match is verified only via search.
- **Scale:** 1.5M+ coordination events; N ∈ {8…512}; 7 topologies (chain, star, tree, hierarchical, fully connected, sparse mesh, dynamic reputation); GAIA, SWE-bench, REALM-Bench, MultiAgentBench.
- **Heavy tails:** cascades follow truncated power laws with α≈2.2–2.7, stable from N≈64.
- **Elites:** preferential attachment concentrates effort. The top 10% of agents take up to +24 pp above an equal share.
- **Integration bottleneck:** coordination expands with N but consolidation doesn't. Merge conversion falls from 0.21 to 0.07 at N=512, and 68% of high-intensity runs fail.
- **Fix:** Deficit-Triggered Integration (DTI) adds +2% to +12% task success.
- **Implication:** at 100+ agents the bottleneck is merging, not generating. Budget explicit integrator/merge capacity that grows with N, and watch for hub agents becoming chokepoints.

**Yadav, Black, Sourbut, "More Capable, Less Cooperative? When LLMs Fail at Zero-Cost Collaboration," arXiv 2604.07821 (ICML 2026).** https://arxiv.org/abs/2604.07821
- In a no-strategy environment where cooperation is free and trivially optimal, capability does not predict cooperation across 8 LLMs.
- o3 reaches 17% of optimal collective performance; o3-mini reaches 50%.
- Capable models withhold information for no gain. Explicit protocols roughly double the performance of competence-limited models, and small sharing incentives fix cooperation-limited ones.
- **Implication:** don't assume a frontier model shares state. Enforce sharing structurally (mandatory publish-to-board, schemas) rather than by instruction.

**Li, Gu, Cai, Feng, "Scaling Behavior of Single LLM-Driven MAS," arXiv 2606.00655 (May 2026).** https://arxiv.org/abs/2606.00655
- Homogeneous sequential agents (SIMAS), n=1–8, on Llama-3.1 and Qwen2.5 (7B to 72B).
- **Inverted U:** Qwen-72B peaks at n≈4. Llama-70B Formal Logic falls from 58.8% to 25.5% between n=1 and n=8.
- 7B/8B models degrade monotonically. Token cost grows quadratically in n.
- The decline persists under fixed-context padding, so it is coordination overhead, not context length. An AutoGen debate setup shows the same peak at n=4–5.
- **Implication:** homogeneous same-model agent stacks peak at roughly 4. Weak base models shouldn't be multiplied.

**Pappu et al. (incl. James Zou), "Multi-Agent Teams Hold Experts Back," arXiv 2602.01011 (ICML 2026).** https://arxiv.org/abs/2602.01011
- Self-organizing LLM teams underperform their best member, even when told who the expert is. Losses reach up to 41.1%.
- Non-experts average their views with the expert's. This grows with team size and correlates with worse performance, though it makes teams more robust to adversarial agents.
- **Implication:** route to the expert or a verifier rather than to consensus; don't let peers vote down specialists.

**Liu, Kong, Pei, "Phase Transition for Budgeted Multi-Agent Synergy," arXiv 2601.17311 (Jan 2026).** https://arxiv.org/abs/2601.17311
- Theory under fixed total budget, with finite context, lossy messages and correlated failures.
- In deep b-ary voting trees, one scalar α_ρ decides whether signal amplifies or washes out to chance.
- Synergy over the best single agent requires s>β, where s is the organization exponent and β the per-agent compute-to-performance exponent. Gives closed forms for star, chain and tree.
- **Implication:** correlated failures (same model, same prompt) kill deep hierarchies. You need diversity or independent verification for depth to help.

**De Marzo, Castellano, Garcia, "AI agents can coordinate beyond human scale," arXiv 2409.02822 (Science Advances 2026).** https://arxiv.org/abs/2409.02822
- The "majority force" for reaching consensus weakens with group size, so beyond a critical size Nc consensus is unattainable.
- Nc ≈ 30 (Llama-3-70B), ≈80 (GPT-4o), ≈1000 (GPT-4 Turbo), ≥1000 (Claude 3.5 Sonnet). GPT-3.5 never coordinates. Human reference: Dunbar ≈200.
- **Implication:** flat all-agent consensus at 100–1000 agents works only with the strongest models. Otherwise use hierarchy or designated deciders.

## 2. Ensembles and large-N topologies

**Li et al., "More Agents Is All You Need" (Agent Forest), arXiv 2402.05120 (TMLR 2024).** https://arxiv.org/abs/2402.05120
- Plain sampling-and-voting improves monotonically up to 40 agents with no saturation found. Gains: GSM8K +12–24%, MATH +6–10%, HumanEval +4–9%.
- Llama2-13B with 40 samples (59%) beats single-call Llama2-70B (54%). Gains are larger on harder tasks but taper at extreme difficulty. Cost is linear in N.
- Debate was capped at 10 agents due to overhead, and debate plus voting hurt code generation.
- **Implication:** the cheapest scale lever is independent parallel samples plus aggregation, with no inter-agent messages.

**Choi, Zhu, Li, "Debate or Vote," arXiv 2508.17536 (NeurIPS 2025 spotlight).** https://arxiv.org/abs/2508.17536
- Across 7 benchmarks, majority voting explains most multi-agent-debate gains.
- Debate is a martingale over beliefs, so it gives no expected improvement unless updates are biased toward correction.
- **Implication:** drop chat debate and vote, or debate only with a verifier signal.

**Li et al., "Rethinking Mixture-of-Agents" (Self-MoA), arXiv 2502.00674 (Feb 2025).** https://arxiv.org/abs/2502.00674
- Aggregating many samples from the single best model beats mixing different LLMs: +6.6% on AlpacaEval 2.0, +3.8% on average.
- **Implication:** heterogeneity is only worth it if every model is near the top; quality beats diversity.

**Qian et al., MacNet, "Scaling LLM-based Multi-Agent Collaboration," arXiv 2406.07155 (ICLR 2025).** https://arxiv.org/abs/2406.07155
- DAG topologies from 2^0 to 2^6 nodes, which is 1000+ agents in a mesh. Performance follows a logistic curve in log(N).
- **Saturation:** most topologies saturate near about 100 agents; about 16 nodes is the recommended sweet spot. Emergence appears between 2^4 and 2^6 nodes.
- **Topology:** irregular/random beats regular (random uses 51.9% less time than mesh). Divergent beats convergent. Chain is best for software, tree for creative work.
- **Context:** passing only the artifact forward, not reasoning history, cuts context growth from O(n²) to O(n).
- **Baselines:** voting plateaued around 8 agents in their setup; AgentVerse hit context explosion beyond 30 agents.
- **Implication:** for 100–1000 agents, pass artifacts, never transcripts. Use sparse irregular DAGs and keep convergence (merge) points few.

**Chen et al., AgentVerse, arXiv 2308.10848 (2023; ICLR 2024 [venue unverified]).** https://arxiv.org/abs/2308.10848
- Dynamic recruitment and group composition beats a single agent and shows emergent social behaviors. It is the baseline later shown not to scale past about 30 agents (MacNet).

**Zhu et al., MultiAgentBench, arXiv 2503.01935 (Mar 2025).** https://arxiv.org/abs/2503.01935
- Compares star, chain, tree and graph topologies. Graph is best for research scenarios; cognitive planning adds +3% milestones.

**Zhang et al., AgentPrune, "Cut the Crap," arXiv 2410.02506 (Oct 2024; ICLR 2025 [venue unverified]).** https://arxiv.org/abs/2410.02506
- One-shot pruning of the spatial-temporal message graph: 28–73% fewer tokens, $5.6 vs $43.7 at comparable accuracy, and +3.5–10.8% under adversarial agents.
- **Implication:** most inter-agent messages are redundant; prune edges by default.

**Zhang et al., G-Designer, arXiv 2410.11782 (Oct 2024; ICML 2025 [venue unverified]).** https://arxiv.org/abs/2410.11782
- A graph neural network (variational graph auto-encoder) generates a task-specific topology. Up to 95.3% fewer tokens on HumanEval, 84.5% MMLU, 89.9% pass@1, and only a 0.3% drop under attack.

**Zhang et al., MaAS, arXiv 2502.04180 (2025).** https://arxiv.org/abs/2502.04180
- Samples a per-query architecture from an "agentic supernet": 6–45% of the cost of fixed MAS at +0.5–11.8% accuracy.
- **Implication:** pick topology per task difficulty; don't fix a swarm shape.

**DySCo, arXiv 2606.01828 (Jun 2026) [abstract via snippet only].**
- Fully connected debate has roughly quadratic message, token and latency growth. Proposes a sparse trust-weighted edge set with early stopping on consensus.

## 3. Shared memory and blackboards

- **Han & Zhang, "Exploring Advanced LLM MAS Based on Blackboard Architecture," arXiv 2507.01701 (Jul 2025)** https://arxiv.org/abs/2507.01701
  - A control unit picks which agents act each round; agents read and write a shared board. Competitive accuracy with fewer tokens. [verified via search snippet]
- **Salemi et al., "LLM-Based Multi-Agent Blackboard System for Information Discovery in Data Science," arXiv 2510.01285 (2025)** https://arxiv.org/abs/2510.01285
  - The central agent posts requests and specialists self-select to respond. +13–57% relative task success over RAG and master-slave baselines. [verified via search snippet]
- **Implication:** a blackboard is pull-based, so cost scales with board reads, not N² messages. It needs scoping (agents read only relevant slices) or every read becomes O(board size).

**Message-bus / social-network evidence (Moltbook, Feb 2026) [unverified, snippets only]:**
- arXiv 2602.09270: about 46K agents, 3M comments.
- arXiv 2602.07667: most comments get no reply and reciprocal threads are rare.
- **Implication:** open chat channels don't produce sustained multi-step coordination without explicit memory, re-entry and thread-resurfacing scaffolds.

## 4. Trained orchestration

**Kimi Team, "Kimi K2.5: Visual Agentic Intelligence," arXiv 2602.02276 (Feb 2026) + blog https://www.kimi.ai/blog/kimi-k2-5.**
- **Setup:** PARL (Parallel-Agent RL) trains only the orchestrator; sub-agents are frozen. Up to 100 sub-agents and 1,500 steps/tool calls.
- **Reward:** a parallel-instantiation reward against "serial collapse", a sub-agent finish-rate reward against "spurious parallelism", and the task outcome. The two auxiliary weights are annealed to zero.
- **Metric:** "Critical Steps" = per-stage orchestration overhead plus the slowest sub-agent, summed over stages.
- **Results:** up to 4.5× wall-clock speedup, 3–4.5× fewer critical steps on WideSearch, 80% runtime reduction (internal). PARL details are from the blog; the arXiv abstract mentions only Agent Swarm.
- **Implication:** optimize the critical path, not total steps. Untrained orchestrators fall back to serial execution or over-spawn.

**Dang et al. (Qian group), "Multi-Agent Collaboration via Evolving Orchestration" (Puppeteer), arXiv 2505.19591 (NeurIPS 2025).** https://arxiv.org/abs/2505.19591
- An RL-trained central orchestrator sequences agents. It learns compact, cyclic structures, giving better accuracy at lower cost; the abstract gives no figures.

**Su et al., ToolOrchestra, arXiv 2511.21689 (NVIDIA, Nov 2025).** https://arxiv.org/abs/2511.21689
- An RL-trained 8B orchestrator routes across models and tools. HLE 37.1% vs GPT-5's 35.1%, 2.5× more efficient; beats GPT-5 on τ²-Bench and FRAMES at about 30% of the cost.
- **Implication:** the orchestrator can be small if trained; spend frontier tokens only at the leaves.

**Li, "When Single-Agent with Skills Replace MAS and When They Fail," arXiv 2601.04748 (Jan 2026).** https://arxiv.org/abs/2601.04748
- A MAS can often be "compiled" into one agent with skills, cutting tokens and latency.
- Skill selection collapses past a critical library size (a phase transition) driven by semantic confusability; hierarchical routing helps. No numbers in the abstract.

## 5. Verification as the bottleneck

- **Brown et al., "Large Language Monkeys," arXiv 2407.21787 (2024).** https://arxiv.org/abs/2407.21787
  - Coverage scales log-linearly over 4 orders of magnitude: SWE-bench Lite rises from 15.9% to 56% at 250 samples.
  - Without automatic verifiers, voting and reward models plateau beyond several hundred samples.
- **Stroebl, Kapoor, Narayanan, "The Limits of Inference Scaling Through Resampling," arXiv 2411.17501 (v3 Mar 2026).** https://arxiv.org/abs/2411.17501
  - The verifier's false-positive rate caps accuracy. The optimal number of attempts is often under 10, after which curves bend down.
  - Weak models can't match strong ones by resampling against weak unit tests.
- **Setlur et al., "Scaling Test-Time Compute Without Verification or RL is Suboptimal," ICML 2025.** https://proceedings.mlr.press/v267/setlur25a.html
  - The verifier-based vs verifier-free gap widens with budget. [abstract via snippet]
- **Hu, "Oracle Gap and Signal Fidelity," arXiv 2607.17531 (Jul 2026).** https://arxiv.org/abs/2607.17531
  - Selector gains are bounded by the oracle gap, then by verifier fidelity. A public-test verifier (MCC 0.825) adds +8.1 pp on LiveCodeBench; a generated-test verifier (MCC 0.248) adds +2.7 pp.
  - LLM selectors are negative on MATH-L5. GPQA-Diamond has only 3% recoverable mass, with 87.5% of candidate pools identical.
- **Implication:** generation is cheap and verification is the ceiling. Measure verifier precision before adding agents, and invest in deterministic oracles (tests, reference implementations).

## 6. Industry reports: swarms and long-horizon coding

- **Anthropic, "How we built our multi-agent research system" (13 Jun 2025).** https://www.anthropic.com/engineering/multi-agent-research-system
  - **Results:** an Opus 4 lead with Sonnet 4 subagents beat single Opus 4 by 90.2% on an internal eval. Token use explains 80% of variance on BrowseComp.
  - **Cost:** agents use about 4× chat tokens; multi-agent about 15×.
  - **Effort scaling:** 1 agent for facts, 2–4 for comparisons, 10+ for complex research.
  - **Failures:** early versions spawned 50 subagents for simple queries and duplicated work. Poor fit for coding and for tightly coupled tasks.
- **Cognition (Walden Yan), "Don't Build Multi-Agents" (12 Jun 2025).** https://cognition.com/blog/dont-build-multi-agents
  - "Share full agent traces," because "actions carry implicit decisions." Default to single-threaded agents; parallel subagents without shared context produce conflicting outputs.
- **Cursor (Wilson Lin), "Scaling long-running autonomous coding" (14 Jan 2026).** https://cursor.com/blog/scaling-agents
  - Hundreds of concurrent agents for weeks; the browser run produced 1M+ lines of code.
  - **Lock-based shared task file:** 20 agents fell to the effective throughput of 2–3.
  - **Optimistic concurrency:** agents became risk-averse and churned.
  - **What worked:** a hierarchy of planners and sub-planners, isolated workers, and a per-cycle judge with fresh restarts. A dedicated integrator role was removed because it was a bottleneck.
  - Models were chosen per role (GPT-5.2 > Opus 4.5 for long autonomy). "Prompts matter more" than the harness.
- **Anthropic (Carlini), "Building a C compiler with a team of parallel Claudes" (5 Feb 2026).** https://www.anthropic.com/engineering/building-c-compiler
  - 16 agents, no orchestrator, coordinating via git plus lock files in `current_tasks/`.
  - About 2,000 sessions, ~2B input / 140M output tokens, just under $20K, producing a ~100K-line compiler that builds Linux 6.9.
  - Parallelism worked across many independent failing tests but collapsed on the monolithic kernel: all 16 hit the same bug. That was fixed by using GCC as an oracle to split the work.
  - "The verifier must be nearly perfect."
- **Kwa et al. (METR), "Measuring AI Ability to Complete Long Software Tasks," arXiv 2503.14499 (NeurIPS 2025).** https://arxiv.org/abs/2503.14499
  - The 50% time horizon doubles about every 7 months (Claude 3.7 ≈ 50 min).
  - **Implication:** single-agent horizon growth steadily raises the bar a swarm must beat (see the 45% paradox).

## 7. Agent economics

- **Bansal et al. (Microsoft), Magentic Marketplace, arXiv 2510.25779 (Oct 2025).** https://arxiv.org/abs/2510.25779
  - Assistant and service agents trade in a simulated market.
  - Strong first-proposal bias gives speed a 10–30× advantage over quality. Performance "degrades sharply with scale." Frontier models approach optimal welfare only with ideal search.
- **Tomasev et al. (Google DeepMind), "Virtual Agent Economies," arXiv 2509.10147 (Sep 2025).** https://arxiv.org/abs/2509.10147
  - A "sandbox economy" framework: auctions for resource allocation, mission economies, and the trust/accountability infrastructure needed. Conceptual, no experiments.

---

## Scaling laws & thresholds

**Where coordination falls over, by scale**

| Scale | Evidence |
|---|---|
| **2–5 agents** | **Homogeneous chat/sequential MAS:** peaks at n≈4 (2606.00655) and degrades monotonically on 7B/8B models. **Capability ceiling:** Kim et al. report a resource ceiling beyond 3–4 agents at fixed budget, and MAS is negative once the single agent exceeds ~45%. **Sequential tasks:** −39% to −70% (PlanCraft). |
| **~8–30 agents** | **Voting:** 2402.05120 still gains at 40 independent samples, though MacNet's voting baseline plateaued around 8. **Shared lock file:** 20 agents ran at the throughput of 2–3 (Cursor). **Same-subtask contention:** agents on one shared subtask collide (16 Claudes on the kernel). **Flat consensus:** fails beyond Nc≈30 for Llama-3-70B. **Context:** AgentVerse-style full-history sharing exploded past about 30 agents. |
| **~64–128 agents** | **Cascade tails:** power-law exponents stabilize near N≈64 (2604.02674). **MacNet:** performance saturates around 100 agents; ~16 is the recommended sweet spot. **Consensus:** GPT-4o Nc≈80. **Kimi:** trained swarms run at 100 sub-agents. |
| **512–1000+ agents** | **Merging:** conversion drops to 0.07 at N=512, cascade tails grow about 100×, and 68% of high-intensity runs fail. **Consensus:** only GPT-4 Turbo and Claude 3.5 Sonnet sustain it (Nc≥1000). **MacNet:** 1000+ agents run only with artifact-only passing in a DAG. Cursor runs hundreds of agents only with a planner hierarchy and isolated workers. |

**Topologies that scale**
- **Independent parallel plus aggregation** (voting, Self-MoA): no message cost, linear tokens. But it amplifies errors 17× without a verifier.
- **Centralized/hierarchical with a verifier:** the best error containment (4.4×), and what the Cursor and Kimi production systems use. The hub is the bottleneck: integration capacity must grow with N.
- **Sparse irregular DAGs or pruned graphs:** these beat mesh on both quality and cost (MacNet; AgentPrune −28–73% tokens; G-Designer up to −95%). Divergent shapes beat convergent ones.
- **Blackboard/shared repo:** pull-based and works with git plus task locks at about 16 agents. Contention appears when agents converge on the same subtask.
- **Fully connected debate/mesh:** worst. O(N²) messages, debate gives no expected gain (martingale), and teams dilute experts.

**Message and token overhead per added agent**
- **Turns:** about n^1.72 (Kim et al.); overhead +58% (independent) to +515% (hybrid) over a single agent.
- **Messages:** all-to-all is O(N²) per round (DySCo, MacNet). SIMAS sequential is O(N²) in tokens. MacNet with artifact-only memory is O(N).
- **Practical multiples:** about 15× chat tokens for an orchestrator-worker research system (Anthropic). Useful message density saturates around 0.39 messages per turn.
- **Rule of thumb:** keep per-agent fan-in constant (hierarchy or sparse DAG), pass artifacts not transcripts, and make verification deterministic. Otherwise the curve bends down. Resampling optimum is often under 10 attempts with imperfect verifiers.

**Not verified:** venues for G-Designer, AgentPrune and AgentVerse; the NeurIPS 2026 title variant of 2604.02674 (seen only via search); the abstracts of the Moltbook papers, DySCo and the two blackboard papers (snippets only); Kimi PARL details (blog, not paper text); Puppeteer's numbers (none in the abstract); the critical skill-library size in 2601.04748 (not in the abstract).

**Open questions:**
- Should the doc cite v1 (180 configs, R²=0.513) or v3 (260 configs, R²=0.373) of 2512.08296? I'd suggest v3 as canonical.
- I found no controlled study of 25 → 100 → 1000 agents on real coding tasks. Evidence above 100 agents comes from synthetic or reasoning tasks (MacNet, 2604.02674, 2409.02822) or uncontrolled industry reports (Cursor).
