# [Feature]: Subscription swarm (10 agents, Mattermost) preps scapy→Rust; Prime Agent runs scale it
**Created**: 2026-10-19
**Status**: In Progress

## Related Issues
- **Plan**: `20261018-4-build-plan.md` - phased plan; Track A (Prime Agent) pivot
- **Workload**: `20261018-3-target-swe-workload.md` - scapy dissect/build → Rust placeholder
- **Sandboxes**: `20261018-2-sandbox-architecture-budget.md` - Prime Sandboxes, cost per tier
- **Reference**: `20261018-1-agent-swarm-reference-doc.md` - subscription terms (§6.5), Mattermost ceiling (§8)

## Goal
Drop custom harness dev. A ~10-agent Claude Code/Codex swarm on subscriptions, coordinated via Mattermost, does everything "to the left" (oracle, Rust core, infra, run configs). Then queue Prime Agent runs on EC2 + Prime Sandboxes to reproduce Prime-style scaling on the scapy port.

## Steps
- [x] Interview (3 rounds) → spec
- [x] Write spec: `prep-swarm-spec.md`
- [x] Scaling math: `scratch/scripts/scaling_math.py`
- [x] Update build-plan.md banner
- [ ] G1–G5 gates (tracked in spec §6)

## Progress Log
- 2026-10-19: issue created; interview done. Decisions: subs (1 Claude + 1 Codex session × 5 subagents), EC2 dev box, Mattermost full coordination, split by workstream, core via oracle bake-off, gates only, one total budget + per-tier estimates, GLM-5.3 (originally Prime Inference), stop at T3 (100).
- Scaling math: Prime Inference GLM-5.3 (~$1.40/$4.40, computeprices.com) → T1 $19–66, T2 $94–331, T3 $187–663 per run. Wafer /us ~4× cheaper. Mirror-Prime doesn't fit budget past T2.
- Full-port prior (Carlini anchor): core layers $977 Prime Inference / $252 Wafer / $47 DeepSeek; contrib $1,276 / $329 / $62; TLS+ASN.1 $292 / $75; send/sniff $184 / $47.
- scapy groups (LOC): core layers 71.6k, contrib 93.5k, TLS+ASN.1 21.4k, send/sniff/arch 13.5k, msrpce+windows 19.1k, core framework 15.2k.

- Update: run models = GLM-5.3 via OpenRouter US-pinned (Wafer /us fp4 default) unless Prime Inference is cheaper; spec §2/§3/§8/§10/§11 updated.
- User: no quantized GLM-5.3. From data/openrouter (2026-10-18): no bf16 endpoint listed; Z.ai's own is fp8. Cheapest US non-fp4: Sail Research fp8 $0.50/$1.505/$0.119 → T1×2+T2+T3 ladder $127/$188/$403 tokens at 1K/3K/10K out (vs Wafer fp4 $76/$133/$333). Next: Novita fp8, Io Net fp8. Prime Inference (on OpenRouter, quant unknown) $1.40/$4.40 → $319/$498/$1,126. User confirmed fp8 OK → target Sail Research fp8; backups Novita, Io Net. Spec + scaling_math.py updated: ladder $127/$188/$403 tokens + $31 sandboxes; core-layer port prior $376 (188–1,128).
- Reasoning = high (quality first); planning case 10K out/turn → ladder ~$435 (T1 $24, T2 $119, T3 $237 + sandboxes). Budget: no fixed total, ad hoc per tier; spec §7.1 adds productivity/cost curve (runs/curve.csv) regenerated each run and required at G4/G5.
- Claude-side prompts written: `prompts/claude-side.md` (C1 oracle → C2 core bake-off → C3 Field Guide + manifest). Oracle uses a language-neutral port protocol (`build`/`dissect` CLI) so it doesn't depend on the core API; C1 includes a throwaway strawman port + ≥20 mutants for precision testing.

## Resolution
