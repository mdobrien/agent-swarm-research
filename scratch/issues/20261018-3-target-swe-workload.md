# [Feature]: Pick target SWE workload for the swarm
**Created**: 2026-10-18
**Status**: In Progress

## Related Issues
- **Reference**: `20261018-1-agent-swarm-reference-doc.md` - verifier-first gates, tier ladder
- **Sandboxes**: `20261018-2-sandbox-architecture-budget.md` - Prime Sandboxes chosen

## Goal
Choose a SWE workload that (a) has a machine oracle, (b) partitions into many independent units, (c) is HN-worthy.

## Steps
- [x] Size scapy (secdev/scapy, shallow clone 2026-10-18)
- [x] Decide: scapy dissect/build → Rust (placeholder; swap later if needed)
- [ ] Build differential oracle (Python scapy in sandbox → JSON/bytes golden files)
- [ ] T0: one layer by one agent; measure verifier precision

## Progress Log
- scapy: ~270k Python LOC. Core (packet/fields/base_classes/volatile) 8.8k; layers/ 62 files 72k; contrib/ 186 files 94k. Tests: 224 .uts files, 104k lines; 41 pcaps.
- License: GPL-2.0-only (311 files) → a Rust port is a derivative work; must ship GPL-2.0.
- Proposed scope: dissect + build only (pure bytes ↔ fields). Exclude send/sniff, automata, interactive REPL, TLS crypto until later.

## Resolution
Decision (2026-10-18): Scapy dissect/build → Rust locked in as **placeholder** workload. Alternatives if swapped: Pygments → Rust, sqlglot → Rust.
