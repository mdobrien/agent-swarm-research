

---

## 1. OpenAI Navier–Stokes singularity (announced 2026-09-08)

**What it claims.** In the forced case (smooth forcing, finite energy), a fluid that starts smooth and at rest develops a finite-time singularity: a vortex that spirals inward and stretches out. OpenAI says this settles Fefferman's alternatives (C) and (D). Whether an unforced fluid blows up, alternatives (A) and (B), is still open. The output is a 166-page paper plus Lean code. Clay has not awarded the prize; its rules require publication, two years and general acceptance. OpenAI says it won't claim the prize.

**Scale (OpenAI's own figures)**
- **Euler warm-up:** about 100 agents ran about 50 hours and produced a disproof of regularity for the unforced Euler equations.
  - New Scientist's briefing account reportedly says about 1,000 agents. I couldn't confirm that.
- **Navier–Stokes:** about 10,000 agents ran at once.
  - Launched Sept 1; result on Sept 5, about 88 hours after the first agents started.
  - About 2.7M messages and about 130B output tokens.
- **All problems together:** about 4.9M messages and about 300B output tokens.
- **Lean formalization:** another 17 hours, done by GPT-6 Astra.
- **Model:** an unreleased internal model that started training Aug 28 and was still training during the run. OpenAI calls it "significantly more capable than GPT-6 Astra," built by "large-scale RL on top of a previously pretrained model."
- **Cost:** never disclosed.
  - Mark Chen: "emphatically in the millions of dollars." Bubeck: "roughly a 1,000x scale-up" over earlier runs of about $2k.
  - Outside estimates run from $2M to $22.5M. VentureBeat's own math: 130B output tokens at Astra list price is about $6.5M before input tokens. New Scientist reportedly says about $15M at customer rates.
- **For comparison:** Anthropic's Fermat's Last Theorem formalization used about 6B output tokens over 11 days, roughly 2% of OpenAI's total.

**Primitives (what was disclosed; details are thin)**
- **Agent:** the internal model plus a code-execution sandbox plus a *cached snapshot of the web* rather than the live internet.
- **Groups:** agents were split into groups and could message only inside their own group. This is the main way the run kept communication from exploding.
- **Problem-level allocation:** groups were first assigned to each open Millennium problem and related questions. Once Euler worked, groups were moved off the other problems onto Navier–Stokes, which grew to about 10,000.
- **Cross-group "gossip" layer:** Codex gathered intermediate findings from each group and fed the useful approaches back to other groups *as prompts*. The Euler result was given to the Navier–Stokes agents as a starting point. This is centralized summarization between groups, not direct messaging between them.
- **Model swaps mid-run:** agents were moved to newer checkpoints of the still-training model during the search.
- **Monitoring and isolation:** OpenAI says this applies to all frontier evaluations; no details.
- **A separate verification pass:** a different model (GPT-6 Astra) formalized the result in Lean afterwards.
- **Human steering:** OpenAI researchers ran and monitored the effort. Fortune reports a large team first prompted the model toward a *different* approach. Bubeck admitted the team had no Navier–Stokes experts.

**Verification, and how it broke**
- **Lean checks the Lean statement, not the paper.** Bastounis, Circelli and Hansen (arXiv 2610.08144, Oct 6) report that OpenAI's Lean proof "does not correspond to the NL [natural-language] proof." Examples:
  - An inverse estimate needs C^{m+5} in Lean where the paper says C^{m+4}, so the Lean result is one derivative weaker.
  - A pressure-flux bound has a different statement in Lean: extra dependence on a quantity A_R, and "for all t" instead of "almost every t."
  - That bound is also proved differently in Lean (Sobolev/L² instead of L^{3/2} Riesz bounds), and its sign conventions are reversed.
  - One auxiliary Lean bound appears not to be used by the final theorem at all.
  - The authors expect "substantial mistranslations" in the Euler formalization too.
- **Their general lessons:**
  - A proof that compiles shows only that the Lean statement has *some* valid proof.
  - The checker can't see the reasoning, so the AI can swap in a different argument.
  - Statements can quietly get weaker and still compile.
  - Translating the Lean back into prose would itself need a fidelity check.
- **Statement fidelity:** Quanta, Xenospectrum and VentureBeat all note that humans still have to confirm the Lean statement matches Fefferman's formulation. It's unclear whether the decay conditions are met. No refereed independent check existed as of mid/late September.

**Controversy and caveats**
- **Priority dispute with Buckmaster (NYU) and Alpöge (an Anthropic employee, acting in a personal capacity):**
  - They posted smooth-forcing blowup results for Euler, porous media (IPM) and Boussinesq on Sept 7, about 12 hours before OpenAI.
  - They also held an unpublished hypodissipative Navier–Stokes result because its Lean formalization wasn't finished.
  - They used Claude and Codex, including private Codex sessions containing unpublished drafts.
  - OpenAI says rumours that Anthropic had solved Millennium problems prompted it to start on all open problems on Sept 1.
  - Buckmaster emailed an OpenAI mathematician on Sept 3. On Sept 6, OpenAI offered him either an earlier Euler release or to write up OpenAI's proof; he declined both.
- **User data:** OpenAI first said no user data was searched (Mark Chen). It later said it "cannot rule out" that de-identified Codex data improved its models. A spokesperson then said no inputs after July 3 could have influenced the system.
- **Credit:** later versions of the paper added references to Córdoba and Martínez-Zoroa, whose layered-cascade program both teams built on. Fefferman called those two the "heroes."
- **Wider reaction:**
  - 28 Fields Medalists signed "A Severe Misalignment of AI in Mathematics" (Sept 11).
  - Tao: a black-box search has value "close to zero" without understandable insight. Models hide their dead ends, which is where insight lives. "Strip-mining of open problems … may destroy the ecosystem."
  - Scientific American (Oct 13) says the two groups' methods look only superficially similar.
- **Self-reported:** the compute and agent figures can't be reproduced, and the model isn't public.

**Lessons for swarm builders**
1. Hierarchical sharding plus a central aggregator that summarizes and re-prompts across groups scaled to about 10k agents. Direct messaging between groups was apparently not used.
2. Moving agents between problems as soon as a lead appears (problem-level allocation) is what produced the jump from 100 to 10,000.
3. Use a formal verifier, but audit the *statement* separately from compilation. Otherwise verification gives you false confidence.
4. Provenance matters: data hygiene and zero-retention settings, and logging human steering, are needed to defend credit.
5. Throwing away dead ends loses scientific value. Log them.

---

**A possible extra case study:** Anthropic's Claude formalization of Fermat's Last Theorem in Lean (about Sept 4, 2026).
- 11 days, about 13M lines of Lean, about 30k lemmas, about 6B output tokens across "several dozen" agents, a reported ~$300k.
- Coordination ran via the Prove2Me platform, and Kevin Buzzard reviewed it.
- It uses only the standard Lean axioms with no unfinished placeholders (`sorry`). Repo: github.com/anthropics/fermats-last-theorem.
- I only checked this lightly.

**Sources**
- OpenAI: https://openai.com/index/navier-stokes-solution/ (403 for me) and https://x.com/OpenAI/status/2097374646148481532
- https://venturebeat.com/technology/openai-solves-longstanding-math-problem-with-10-000-agent-swarm-but-cant-rule-out-benefitting-from-a-researchers-private-codex-data
- https://www.quantamagazine.org/ai-has-solved-one-of-maths-1-million-millennium-prize-problems-20260908/
- https://en.wikipedia.org/wiki/Navier%E2%80%93Stokes_priority_controversy
- https://xenospectrum.com/en/openai-navier-stokes-singularity-clay-dispute/
- https://www.unite.ai/openai-says-internal-ai-system-resolved-the-navier-stokes-problem/
- https://www.deeplearning.ai/the-batch/inside-the-dispute-over-a-landmark-agent-driven-mathematical-proof
- https://fortune.com/2026/09/08/openai-says-it-cracked-navier-stokes-math-grand-challenge-buckmaster-accusation-cheating-intimidation-tao-lament/
- https://arxiv.org/html/2610.08144v1
- https://x.com/markchen90/status/2097400166554993041
- https://thenextweb.com/news/anthropic-claude-fermat-last-theorem-lean-buzzard

**Unresolved questions**
1. What were items 3 and onward in your list?
2. The Euler warm-up agent count conflicts: about 100 (OpenAI blog) vs about 1,000 (New Scientist, via Xenospectrum). There's also an unexplained "11 hours" Euler-to-Navier–Stokes figure. I couldn't open the OpenAI post or New Scientist directly to settle these.
4. Should Anthropic's Fermat's Last Theorem run be a full case study?
