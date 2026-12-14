# [Feature]: Sandbox architecture + budget for SWE swarm
**Created**: 2026-10-18
**Status**: In Progress

## Related Issues
- **Reference**: `20261018-1-agent-swarm-reference-doc.md` - tiers, token costs (§6.3), 224 vCPU limit, harness choice (§7)

## Goal
Budget sandboxes for SWE workloads per tier; pick self-host (EC2 Docker) vs hosted microVM (Prime, E2B, Daytona, Modal, Fly, Cloudflare, Vercel, Morph).

## Steps
- [x] Pull sandbox rates/quotas (new web research, 2026-10-18 — not in reports)
- [x] Cost per tier: `scratch/scripts/sandbox_costs.py`
- [ ] Measure at T0: CPU busy %, RAM/disk per SWE task, build-cache benefit
- [ ] Prototype `Sandbox` interface: local Docker + Prime backend
- [ ] Confirm Prime post-Dec-22 rate and sandbox region (US-only?)

## Progress Log
- Shape assumed: 2 vCPU / 4 GiB / 10 GiB, 25% CPU busy, one persistent sandbox per non-planner agent.
- Result ($/run): EC2 spot $0.3–8.7 (T1–T4), Prime promo $1.5–45, E2B/Daytona $2.7–80, Modal $3.8–115. Tokens base $5–17. Sandboxes ≈ or > tokens at T3–T4 on hosted.
- T4 needs ~1,940 reserved vCPU (~970 at 2× oversub) → exceeds 224 EC2 vCPU; fits Prime default quota (1,024 sandboxes / 4,096 vCPU).
- Ephemeral-per-build pattern cuts hosted cost ~3–4× (Prime T4 ≈ $13) but loses incremental build caches.
- Quotas: E2B Hobby 20 / Pro 100 ($150/mo); Fly Sprites 100 (Hero); Modal Starter 100; Vercel Pro 10k; Cloudflare 1,500 vCPU; Daytona pooled.

## Resolution
Decision (2026-10-18): Prime Sandboxes as the backend. Borrow sandbox orchestration from prime-agent (MIT) where useful. Keep a thin `Sandbox` interface so local Docker works for T0–T1.
