# [Feature]: Agent swarm synthesis reference doc
**Created**: 2026-10-18
**Status**: Complete

## Related Issues
- **Inputs**: `README.md` - requirements, AWS limits; `reports/01–08` - sourced research

## Goal
Write `agent-swarm-reference.md` (15–25 pp): case studies, literature, primitives, tier ladder, cost math, harness choice, Mattermost assessment, observability, first experiments.

## Steps
- [x] Read README, reports 01–08, skills, pricing JSON
- [x] Cross-check a/b pairs; note disagreements
- [x] Recompute prices/per-turn costs from data/openrouter (script: scratchpad prices.py, costs.py)
- [x] Write sections 1–12 (~14.5k words; scripts: scratchpad costs.py, tiers.py)
- [x] Number audit vs reports/data: independent auditor found 12 mismatches + 3 unsupported; all fixed (GPT-5.6 Sol a/b split, Register vs HN sourcing, Monkeys = coverage, ToolOrchestra split, US-DC list, GMICloud cheapest US-DC GLM-Flash, E1 cap $60, program total ~$100 base, wall-clock "Not reported" ×3)

## Progress Log
- Data corrections vs reports: OpenRouter JSON *does* carry Haiku >100K override (07 said not); GPT-6 Luna has >272K override ($0.20/$0.75); GLM-5.3-Flash cheapest US = OpenInference fp4 $0.048/$0.20 (08 missed); Relace/PrimeIntellect HQ null → excluded; GLM-5.3 wafer/us cache read ≈ input (no cache discount).
- mm docker-compose: MAXUSERSPERTEAM=500 → hard cap below tier 4.

## Resolution
Doc written: agent-swarm-reference.md (~15k words). Audit fixes applied.
