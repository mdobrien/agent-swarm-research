# Agent Swarm Research

Research gathered 2026-10-18 for a reference doc on primitives, scaling tiers, and public lessons for 5 → 25 → 100 → 1000 agent swarms. The synthesis is [`agent-swarm-reference.md`](agent-swarm-reference.md); start there.

## Layout
- `reports/` — final report from each research subagent (markdown, sourced)
- `agent-swarm-reference.md` — the synthesis doc
- `agent-autonomy-pyramid.md` — hierarchy of what an agent needs to be trusted with more autonomy
- `build-plan.md`, `prep-swarm-spec.md`, `prompts/` — follow-on build plan and spec
- `scratch/` — working issues and cost scripts
- `data/openrouter/` — raw OpenRouter API pulls (models, endpoints, providers)

## Reports
| File | Topic |
|---|---|
| 01-navier-stokes | OpenAI Navier–Stokes run |
| 02/03-coding-swarms-a/b | Prime Intellect Rust rewrite, Cursor FastRender + swarm posts, Carlini C compiler, Bun port, Claude Code agent teams, Codex, Gas Town |
| 04-discovery-research-swarms | Navier–Stokes, Anthropic Riemann-zeta, AlphaEvolve, Anthropic research system, Kimi PARL, co-scientist, Kosmos, Sakana |
| 05/06-papers-scaling-failure-a/b | Scaling + failure-mode literature (Kim et al., MAST, Silo-Bench, AgentsNet, MacNet, Moltbook...) |
| 07/08-cost-pricing-a/b | OpenRouter US-provider prices, Anthropic/OpenAI subs + terms, rate limits, Bedrock, per-turn napkin math |

`a`/`b` pairs are two independent passes on the same topic; cross-check where they differ.

## Doc requirements (from interview)
- Purpose: learn from case studies, then a build roadmap
- Workloads: research/synthesis, large codebase builds (security work out of scope)
- Budget: $300–500 total; mix of Claude/OpenAI $100 subs and API
- Models: DeepSeek V4.1-Flash-1017, GLM-5.3, Haiku — US hosts only via OpenRouter
- Ladder: 5 → 25 → 100 → 1000, with gates per tier; 50–100 likely sweet spot
- Harness: compare all (Claude Code headless, custom thin loop, mix by role, Prime Agent)
- Human role: fire and forget
- Priority extra: observability — full tracing for post-mortems; loop = run task, review, learn, repeat
- Mattermost skill: evaluate its ceiling + what's known about when chat coordination falls over
- Format: reference doc, ~15–25 pages

## AWS limits assumed (us-east-1, 2026-10-18)
- EC2 on-demand standard 96 vCPU; spot 128 vCPU; GPU families 0
- Fargate 64 vCPU; Lambda concurrency 10
- Bedrock: Opus 5.5 30M TPM, Sonnet 5.5 6M TPM, Haiku 5.5 10M TPM (cross-region)

## Open questions
- "US-only": US datacenter required, or US-HQ provider enough?
- Some reported items are single-source/unverified (flagged [SEC]/[2nd] in reports)
