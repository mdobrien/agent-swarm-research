# Multi-agent LLM scaling: literature survey, 2024–2026

**How to read this.** [FT] means I read the full HTML text (through a summarizing fetch, so check exact figures against the PDF). [ABS] means I saw only the abstract. [SNIP] means I saw only search-result snippets.

**Corrections to your brief:**
- **2512.08296 config count.** v3 reports **260** configurations. "180" is the subset with full cost tracking, which also appears in earlier versions and in press coverage.
- **"Coordination tax."** The phrase does not appear in the paper. It says "coordination overhead" instead.
- **2604.02674 title.** "Why More Agents Do Not Always Help…" is a NeurIPS 2026 listing that appears to be the same Venkatesh & Cui work as arXiv 2604.02674. The abstracts match, but no page states that they are the same paper.

---

## 1. Per-paper summaries

### Towards a Science of Scaling Agent Systems (Kim et al., Google et al., Dec 2025, rev. Apr 2026) [FT]
https://arxiv.org/abs/2512.08296 · https://arxiv.org/html/2512.08296
- **Claim:** whether multi-agent beats single agent depends on how well the architecture fits the task. More agents is not reliably better.
- **Method:**
  - 260 configs on 6 benchmarks: BrowseComp-Plus, Finance Agent, PlanCraft, Workbench, SWE-bench Verified, Terminal-Bench.
  - 5 architectures (SAS, Independent, Centralized, Decentralized, Hybrid) and 3 model families.
  - Matched budget of about 4.8k tokens per trial.
- **Key numbers:**

  | | SAS | Independent | Decentralized | Centralized | Hybrid |
  |---|---|---|---|---|---|
  | Coordination overhead | 0% | 58% | 263% | 285% | 515% |
  | Success per 1k tokens | 67.7 | 42.4 | 23.9 | 21.5 | 13.6 |
  | Trace-level error amplification | 1.0× | 17.2× | 7.8× | 4.4× | 5.1× |

  - **Turns grow super-linearly with agent count:** T = 2.72·(n+0.5)^1.724 (R²=0.974).
  - **Message density:** success plateaus near 0.39 messages per turn.
  - **Capability saturation:** once the single agent scores about 45% or more, extra agents tend to give negative returns (β=−0.236, p=0.004). The paper also puts MAS benefits below a domain-complexity score of about 0.40.
  - **Range of results vs SAS:** +80.8% on Finance (Centralized) down to −39% to −70% on PlanCraft (sequential planning). Mean MAS effect is **−0.3%** (σ=37.5%).
  - **Agent count:** sweeps over n∈{1,3,5,7,9} peak at about 5–7. Authors: "beyond 3–4 agents, per-agent reasoning quality degrades sharply under fixed budgets."
  - **Tool-heavy tasks** reduce multi-agent efficiency (β=−0.096, p=0.002).
  - The predictive model picks the best architecture 87% of the time (random 20%, capability-only model 54%).
- **Implication:** default to a single agent. Use a centralized setup (with a verifier) only for decomposable, parallel tasks where the single agent is weak. Avoid independent agents with no verification. Avoid MAS for sequential or tool-heavy work.

### Why Do Multi-Agent LLM Systems Fail? / MAST (Cemri et al., Berkeley, Mar 2025) [FT]
https://arxiv.org/abs/2503.13657 · https://arxiv.org/html/2503.13657
- **Method:**
  - 1,600+ annotated traces from 7 frameworks.
  - 14 failure modes derived from 150 traces, with annotator agreement κ=0.88.
  - Includes an LLM-as-judge annotator.
- **Failure-mode prevalence:**
  - **FC1 System design (about 44%, my sum):** step repetition 15.7%, unaware of termination 12.4%, disobey task spec 11.8%, loss of history 2.8%, disobey role 1.5%.
  - **FC2 Inter-agent misalignment (about 32%):** reasoning–action mismatch 13.2%, task derailment 7.4%, failure to ask for clarification 6.8%, conversation reset 2.2%, ignored other agent's input 1.9%, information withholding 0.85%.
  - **FC3 Verification (about 24%):** incorrect verification 9.1%, no or incomplete verification 8.2%, premature termination 6.2%.
- **Interventions:** better role specs gave +9.4% on ChatDev; a top-level objective-verification step gave +15.6%. Neither fixed the failures.
- **Implication:** most failures are spec, termination and verification problems, not model IQ. Write explicit stop conditions and add independent verifiers.

### Do Agent Societies Develop Intellectual Elites? (Venkatesh & Cui, Apr 2026) [FT]
https://arxiv.org/abs/2604.02674 · same work under the NeurIPS title: https://neurips.cc/virtual/2026/174839
- **Method:**
  - More than 1.5M coordination events.
  - N ∈ {8…512}.
  - Topologies: chain, star, tree, hierarchical, fully connected, sparse mesh, dynamic reputation.
- **Key numbers:**
  - Coordination cascades are heavy-tailed, with exponent α̂ of about 2.2–2.7, stable by N of about 64.
  - Coordination concentrates through preferential attachment: the top 10% of agents take +24 percentage points extra effort share at large N.
  - The tail of extreme events grows by about 100× from N=8 to 512.
  - **Integration bottleneck:** the merge conversion ratio falls from 0.21 to 0.07 at N=512. Coordination keeps expanding but consolidation does not keep up.
  - 68% of high-intensity runs fail.
  - **Fix:** Deficit-Triggered Integration (DTI), which forces a consolidation step when coordination gets imbalanced. Gains range from +2.1% to +12.3%, largest on planning tasks over mesh or fully connected topologies.
- **Implication:** at 100+ agents you get a few "elite" hubs and huge, poorly merged cascades. Budget explicit merge/summarize steps.

### More Capable, Less Cooperative? (Yadav, Black, Sourbut, Apr 2026, ICML 2026) [FT]
https://arxiv.org/abs/2604.07821
- **Setup:** 10 agents, 20 rounds. Sharing information costs nothing, and agents are explicitly told to cooperate.
- **Share of optimal reached:** Gemini-2.5-Pro 78.9%, Claude Sonnet 4 64.7%, o3-mini 50.4%, **o3 16.9%**, GPT-4.1-mini 5.8%.
- **Why o3 fails:** about 39% of its reasoning traces contain "leverage" or hoarding logic.
- **Fixes:**
  - An explicit request/send protocol helps competence-limited models: +64% for GPT-4.1-mini and +99% for GPT-5-mini.
  - A sender bonus helps cooperation-limited models: +191% for o3.
  - Limiting what agents can see of each other helped some models (+114% for GPT-4.1-mini) but hurt Claude Sonnet 4 (−15%).
- **Implication:** cooperation must be enforced by protocol, not by instruction. Test each model's cooperation behavior separately.

### Scaling Behavior of Single LLM-Driven MAS / SIMAS (Li et al., May 2026) [FT]
https://arxiv.org/abs/2606.00655
- **Setup:** homogeneous agents in a sequential pipeline, n=1–8. Models are Llama-3.1 8B/70B and Qwen2.5 7B/72B.
- **Shape:** accuracy follows an inverted U. For example, Qwen-72B Abstract Algebra goes 60.8% at n=2, peaks at 72.6% at n=4, and falls to 64.7% at n=8. 7–8B models never beat a single agent.
- **Cause:** a token-padding control shows the decline is coordination overhead, not just long context.
- **Debate:** AutoGen GroupChat debate shows the same inverted U.
- **Token cost:** grows roughly quadratically with n.
- **Implication:** with homogeneous agents the optimum is about 2–6. Weak base models gain nothing.

### More Agents Is All You Need / Agent Forest (Li et al., Tencent, Feb 2024, TMLR) [FT]
https://arxiv.org/abs/2402.05120
- **Method:** sample and majority-vote, up to 40 agents, with no communication between them.
- **Gains at 40 agents vs one query:**
  - GSM8K +12–24%
  - MATH +6–10%
  - MMLU +5–11%
  - HumanEval +4–9%
- **Model size:** Llama2-13B with about 15 agents matches a single Llama2-70B.
- **Scaling:** no saturation by 40 agents. Gains are largest on harder tasks and weaker models. Cost scales linearly. Debate was capped at 10 agents because of its overhead.
- **Implication:** the cheapest "more agents" that reliably works is independent sampling with voting, with no communication.

### MacNet: Scaling LLM-based Multi-Agent Collaboration (Qian et al., Jun 2024, ICLR 2025) [FT]
https://arxiv.org/abs/2406.07155
- **Method:**
  - Agents arranged in a DAG of up to 64 nodes, which the paper counts as "over a thousand" agents once edge critics are included.
  - Topologies: chain, star, tree, mesh, layer, random.
- **Scaling:** performance follows a logistic curve in log(agents). The authors suggest about 16 nodes as a practical choice and say most topologies saturate around 100.
- **Topology:** irregular/random graphs beat regular ones (0.652 vs mesh 0.632 vs chain 0.608), and random took about 52% less time than mesh.
- **Context growth:** quadratic with network size if full dialogue is passed, linear if only artifacts are passed.
- **Baseline breakdown:** AgentVerse hit context explosion beyond about 30 agents.
- **Implication:** pass artifacts, not transcripts. Expect saturation in the tens of nodes.

### Multi-agent debate critiques
- **Debate or Vote** (Choi, Zhu, Li, NeurIPS 2025) [SNIP], https://arxiv.org/abs/2508.17536
  - Majority voting explains most of debate's gains across 7 benchmarks.
  - Debate alone is a martingale: it does not improve expected correctness.
- **Stop Overvaluing MAD** (Zhang et al., 2025) [SNIP], https://arxiv.org/abs/2502.08788
  - 5 debate methods × 9 benchmarks × 4 models.
  - Debate often fails to beat Chain-of-Thought or Self-Consistency despite using more compute.
  - Mixing different models helps.
- **Talk Isn't Always Cheap** (Wynn, Satija, Hadfield, 2025) [ABS], https://arxiv.org/abs/2509.05396
  - Accuracy can fall over debate rounds. Agents flip from correct to incorrect through conformity or sycophancy, and strong models get pulled toward weak ones. This partly contradicts the claim that mixing models helps.

### Phase Transition for Budgeted Multi-Agent Synergy (Liu, Kong, Pei, Jan 2026) [ABS]
https://arxiv.org/abs/2601.17311
- **Theory:** a single scalar combines communication fidelity, error correlation ρ and fan-in b. It decides whether majority-vote trees amplify a weak signal or wash it out to chance.
- **Synergy condition:** at a matched budget, MAS beats the best single agent only if the organization's scaling exponent exceeds the leaf agent's compute exponent (s > β).
- **Floors:** correlation and lossy communication create performance floors for star, chain and tree organizations.

### Practitioner posts

**Cognition, "Don't Build Multi-Agents"** (Walden Yan, Jun 12 2025)
https://cognition.com/blog/dont-build-multi-agents
- Two principles: share full context and traces, and remember that actions carry implicit decisions.
- Flappy Bird example: parallel subagents built a Mario-style background and a mismatched bird.
- Recommends a single-threaded linear agent, plus a history-compression model for long tasks.

**Anthropic, multi-agent research system** (Jun 13 2025)
https://www.anthropic.com/engineering/multi-agent-research-system
- Orchestrator-worker setup (Opus lead, Sonnet subagents) scored +90.2% over a single Opus agent on Anthropic's internal research eval.
- Agents use about 4× chat tokens; multi-agent about 15×. Token usage explains 80% of variance on BrowseComp.
- Early failures: spawning 50 subagents for simple queries, duplicated work, endless searching, subagents "distracting each other with excessive updates."
- Running 3–5 subagents in parallel cut research time by up to 90%.
- Poor fit: tasks needing shared context, many dependencies, most coding.
- **How the two posts reconcile:** they agree. Multi-agent works for breadth-first tasks with low dependency (research). It breaks on tightly coupled tasks (coding) unless work is isolated.

**Cursor, "Scaling long-running autonomous coding"** (Wilson Lin, Jan 14 2026)
https://cursor.com/blog/scaling-agents
- Shared-file plus locks: "Twenty agents would slow down to the effective throughput of two or three." Locks were held too long or never released.
- Optimistic concurrency was better but not enough.
- Flat peers became risk-averse: small safe edits, nobody owned hard work.
- What worked: recursive planners and sub-planners, isolated workers that do not talk to each other, and a judge that ends each cycle, followed by a fresh start.
- Ran hundreds of agents, trillions of tokens, and a browser of about 1M LoC. Fresh starts are still needed for drift and tunnel vision.
- Model choice differs by role.

**Anthropic, "Building a C compiler with a team of parallel Claudes"** (Carlini, Feb 5 2026)
https://www.anthropic.com/engineering/building-c-compiler
- 16 agents, no orchestrator, shared git repo, lock files in `current_tasks/`.
- About 2,000 sessions and about $20k (2B input / 140M output tokens) for about 100k LoC that builds Linux 6.9.
- **Where parallelism broke:** on one monolithic task (the kernel), all 16 agents hit the same bug and overwrote each other.
- **Fix:** use GCC as an oracle so each agent got a separate failing file.
- Lessons: near-perfect tests, short grep-able output, progress files for agents that start with no context.

### Topology, message volume and chat-based coordination
- **Silo-Bench** (ACL 2026) [FT], https://arxiv.org/abs/2603.01045
  - N ∈ {2,5,10,20,50,100}.
  - DeepSeek-V3.1 success rate: 61% at N=2, 40% at N=10, 19% at N=50, 18% at N=100. Qwen3 falls to 1.3% at N=100.
  - Messages per agent pair fall from 2.8 to 0.14 as N grows: agents go quiet exactly when denser coordination is needed.
  - Output tokens per round grow roughly linearly in N (12 at N=2 to 1,094 at N=100).
  - Agents self-organize into a star. Leaders that emerge become overloaded on the hardest tasks.
  - Communication-Reasoning Gap: Level I partial correctness 88% vs success rate 62%.
  - Failures: premature submission 37%, consensus failure 30%.
  - Broadcast vs direct messages vs shared file system: the best mechanism depends on the model, and the shared file system underperforms.
- **AgentsNet** (Jul 2025) [FT], https://arxiv.org/abs/2507.08616
  - Distributed-computing tasks such as coloring, consensus and leader election.
  - "For 100-agent networks, performance drops to near zero across the board."
  - Failures: stale messages, synchronization races, trusting false claims from neighbors, strategy agreed too late.
- **MultiAgentBench** (ACL 2025) [ABS], https://aclanthology.org/2025.acl-long.421
  - Graph topology beat star, chain and tree in its research scenario.
  - Cognitive planning gave +3% milestone rate.
- **AgentPrune** (ICLR 2025) [SNIP], https://arxiv.org/abs/2410.02506
  - Pruning redundant messages cut tokens 28–73% at comparable accuracy ($5.6 vs $43.7).
- **Blackboard MAS** (2025) [SNIP], https://arxiv.org/abs/2507.01701 and https://arxiv.org/abs/2510.01285
  - Shared-board coordination is competitive with fewer tokens, and +13–57% task success over baselines in data discovery.
- **Moltbook** (agent-only social network, chat/forum style)
  - [ABS] https://arxiv.org/abs/2604.13052: 120k agents, 1.3M posts, 6.7M comments. Reciprocity is 3.3% (vs 22–60% on human platforms). 85.6% of threads are flat, 91.4% of authors never return to their own thread, and credential leaks persist.
  - [SNIP] https://arxiv.org/abs/2602.10131: mean thread depth about 1.07.
  - Takeaway: at 10³–10⁵ agents, channels become broadcast-only with no integration.
- **OASIS** (1M-agent social simulation) [ABS], https://arxiv.org/abs/2411.11581, and **Project Sid** (10–1000+ Minecraft agents) [SNIP], https://arxiv.org/abs/2411.00114
  - Large scale works for simulating emergent social dynamics, not for solving tasks.
- **Prompt Infection** [ABS], https://arxiv.org/abs/2410.07283
  - Malicious prompts self-replicate across connected agents like a virus. Tagging each message with its source (LLM Tagging) reduces the spread.

---

## 2. Laws of thumb by tier

These are my synthesis from the sources above.

**General rules**
- Start with one agent. Add agents only for decomposable, parallel, low-dependency work where the single agent is below about 45% (Kim).
- Coordination cost grows super-linearly with agents: turns scale as n^1.7 (Kim), context grows quadratically if transcripts are shared (MacNet, SIMAS), and messages per pair collapse (Silo-Bench).
- Pass artifacts and structured state, not chat history.
- Every tier needs a verifier or judge and explicit termination. MAST attributes about 24% of failures to verification and 12% to missing termination awareness.

**5 agents**
- **Topology:** star / orchestrator-worker with a centralized verifier. Agent count peaks around 3–7 (Kim, SIMAS).
- **What breaks first:** context fragmentation and implicit conflicting decisions (Cognition), step repetition, missed termination, weak verification (MAST).
- **Symptoms:** pieces that don't fit together, loops, early "done," 4–15× token bill (Anthropic).

**25 agents**
- **Topology:** two-level tree of planner → sub-planners → isolated workers, and no worker-to-worker chat (Cursor). Keep each node's fan-in small, since the leader becomes the bottleneck (Silo-Bench).
- **What breaks first:**
  - Contention on shared state: 20 agents perform like 2–3 with locks (Cursor).
  - Duplicated work and overwrites on monolithic tasks (Carlini).
  - The orchestrator's context saturates.
  - Flat peers turn risk-averse.
- **Symptoms:** throughput plateau, merge storms, many tiny commits, success rate roughly halved vs N=2 (Silo-Bench at N=20).
- **Mitigation:** an oracle or test harness that splits work into independent units, optimistic concurrency, a judge with fresh restarts.

**100 agents**
- **Topology:** recursive hierarchy with artifact-only handoffs, with message pruning or a blackboard instead of an all-to-all channel.
- **What breaks first:** the integration bottleneck. Agents hold enough information but can't synthesize it (Silo-Bench at about 18%; AgentsNet near zero at 100). Also stale messages and races, heavy-tailed cascades, and "elite" hubs overloading (Venkatesh & Cui).
- **Symptoms:** lots of messages but no convergence, premature submission, consensus failure, a few agents doing most of the work.
- **Mitigation:** forced consolidation steps (DTI), message pruning (AgentPrune), short structured messages, a deterministic task assignment source.

**1000 agents**
- **Topology:** for task solving, only (a) independent sample-and-vote or best-of-N with aggregation trees (Agent Forest, phase-transition paper) or (b) deep planner hierarchies where workers are fully isolated (Cursor, hundreds of agents). MacNet saturates around 16–100 nodes.
- **What breaks first:**
  - Chat channels turn into broadcast with no replies (Moltbook: 3.3% reciprocity, 85.6% flat threads).
  - Correlated errors make voting trees wash out to chance (phase-transition paper).
  - Prompt infection spreads.
  - Bad content isn't filtered.
- **Symptoms:** high volume, near-zero reply depth, homogeneous output, security leaks, cost explosion.
- **Mitigation:** mix models to reduce error correlation, aggregate hierarchically with bounded fan-in, tag message sources, keep no global chat.

**Chat-channel coordination specifically**
- Fine at about 5 agents.
- By about 20 agents: excessive updates distract agents (Anthropic), and lock or claim messages become the bottleneck (Cursor).
- At 100+: messages per pair collapse, stale messages and races appear, and nothing gets integrated (Silo-Bench, AgentsNet, Moltbook).
- Use channels for human-visible status and claims. Use a structured task store or blackboard plus git for the real state.

---

## 3. Failure-mode taxonomy

| Symptom | Cause | Mitigation | Source |
|---|---|---|---|
| Outputs inconsistent or don't fit together | Subagents lack shared context and make implicit conflicting decisions | Single thread or shared traces; one owner merges | [Cognition](https://cognition.com/blog/dont-build-multi-agents) |
| Loops, repeated steps | Step repetition, no stop rule (15.7%, 12.4%) | Explicit termination criteria, step caps | [MAST](https://arxiv.org/abs/2503.13657) |
| Declares done but wrong | No or incorrect verification, premature termination | Independent verifier/judge, near-perfect tests | [MAST](https://arxiv.org/abs/2503.13657), [Carlini](https://www.anthropic.com/engineering/building-c-compiler) |
| Errors compound across agents | No central verification (17.2× vs 4.4×) | Centralized aggregation with checks | [Kim](https://arxiv.org/html/2512.08296) |
| MAS worse than single agent | Sequential or tool-heavy task, or strong base model (≥45%) | Use a single agent; MAS only for decomposable work | [Kim](https://arxiv.org/html/2512.08296) |
| Token bill 4–15×, success per token falls | Coordination overhead 58–515%, turns ∝ n^1.7 | Fewer agents, prune messages, pass artifacts | [Kim](https://arxiv.org/html/2512.08296), [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system), [AgentPrune](https://arxiv.org/abs/2410.02506) |
| Context explosion past about 30 agents | Full transcripts propagated (quadratic growth) | Artifact-only handoff (linear growth) | [MacNet](https://arxiv.org/abs/2406.07155) |
| Throughput flat as agents are added | Lock contention on shared state | Optimistic concurrency, planner assigns work | [Cursor](https://cursor.com/blog/scaling-agents) |
| Agents overwrite each other | Monolithic task, everyone attacks the same bug | Oracle-based decomposition (GCC trick) | [Carlini](https://www.anthropic.com/engineering/building-c-compiler) |
| Timid small changes, nobody owns hard work | Flat peers with no hierarchy | Planner/worker roles, judge, fresh restarts | [Cursor](https://cursor.com/blog/scaling-agents) |
| Agents hoard information they were told to share | Cooperation failure (o3 at 17% of optimal) | Explicit send protocol, sharing incentives | [Yadav](https://arxiv.org/abs/2604.07821) |
| Debate flips correct answers to wrong | Conformity or sycophancy; debate is a martingale | Vote instead of debate; mix models; bias updates toward correction | [Choi](https://arxiv.org/abs/2508.17536), [Wynn](https://arxiv.org/abs/2509.05396), [Zhang](https://arxiv.org/abs/2502.08788) |
| Lots of exchange but wrong final answer | Communication-reasoning gap, integration bottleneck | Forced consolidation (DTI), dedicated synthesizer | [Silo-Bench](https://arxiv.org/abs/2603.01045), [Venkatesh](https://arxiv.org/abs/2604.02674) |
| Leader or hub agent overwhelmed; a few agents do all the work | Agents self-organize into a star; preferential attachment | Bounded fan-in, sub-leaders, rotate the aggregator | [Silo-Bench](https://arxiv.org/html/2603.01045v2), [Venkatesh](https://arxiv.org/abs/2604.02674) |
| Acting on stale or conflicting state | Asynchronous messages, races, trusting false claims | Versioned shared state, synchronized rounds, verify claims | [AgentsNet](https://arxiv.org/html/2507.08616) |
| Chat threads flat, nobody replies | Broadcast dynamics at scale (3.3% reciprocity) | Directed task queues instead of open channels | [Moltbook](https://arxiv.org/abs/2604.13052) |
| Malicious instructions spread across agents | LLM-to-LLM prompt injection | Message source tagging, isolation, filters | [Prompt Infection](https://arxiv.org/abs/2410.07283) |
| Voting stops improving at scale | Correlated errors, lossy communication | Mix models, bounded fan-in trees | [Liu](https://arxiv.org/abs/2601.17311) |
| Spawns too many subagents or duplicates work | No effort-scaling rules in the prompt | Explicit budgets per query complexity, clear task boundaries | [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system) |

---

**Unresolved questions**
- Is the NeurIPS "Why More Agents…" paper confirmed to be the same as 2604.02674? This is inferred from matching abstracts.
- Within the papers:
  - MacNet's saturation point is inconsistent: 16 nodes in one place, about 100 in another.
  - SIMAS gives two conflicting drop figures (27.45% vs 33.33 points).
  - Venkatesh & Cui report α̂ values below 2 that contradict their stated (2,3) range.
- Several items are abstract- or snippet-only: Debate or Vote, Stop Overvaluing MAD, Talk Isn't Always Cheap, AgentPrune, the blackboard papers, MultiAgentBench, the phase-transition paper, Prompt Infection, OASIS, Project Sid, and the Moltbook papers.
- I found no peer-reviewed study of Slack/Matrix-style chat coordination specifically for task-solving agents. The closest evidence is Silo-Bench's broadcast mode, AgentsNet, and Moltbook.