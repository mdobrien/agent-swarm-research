# Claude-side prompts (C1 → C2 → C3)

Paste one at a time into the Claude Code session on the EC2 dev box, from the repo root. Run them in order: C2 needs C1's oracle, and C3 needs C2's winning core. Spec: `prep-swarm-spec.md`.

---

## C1 — Oracle

```
Use the agent-chat-orchestrator skill. Spin up 5 agents for workstream C1 (Oracle) of prep-swarm-spec.md.

Read first: prep-swarm-spec.md (§1–§6, especially §4 C1 and §6 G1). Create an issue for this workstream in scratch/issues/ (prefix from ~/.claude/scripts/next-prefix if it exists, else today's date) and keep it updated.

Goal: a trusted, mechanical definition of "done" for porting scapy layers to Rust. Python scapy is the reference. Scope is dissect + build only, with no network.

Fixed interfaces (pin these in the plan):
- Pin one scapy version (latest release) in oracle/requirements.txt.
- Golden case file: oracle/golden/<layer>/<case_id>.json =
  {case_id, kind: "build"|"dissect", layer_stack, fields, hex, scapy_version, seed}
- Port-under-test protocol (language-neutral, so it doesn't depend on the future Rust core API). Any port ships a binary that supports:
  `<bin> build <case.json>` → hex on stdout
  `<bin> dissect <hex>` → JSON {layer_stack, fields} on stdout
- Checker CLI: `oracle/verify --bin <path> --layer <L> [--mode fast|full]` → per-case pass/fail, first diff, summary JSON {n_pass, n_fail, duration_s}. Exit code 0 only if all pass.

Workers (one file area each; no one edits another's area):
1. Build-case generator (oracle/gen_build.py): seeded random field values for Ether, IPv4, UDP and DNS. Deterministic: same seed gives byte-identical files.
2. Dissect-case generator (oracle/gen_dissect.py): packets from scapy's repo pcaps plus public Wireshark sample captures (record the URL and sha256 of each pcap). Field values normalized to JSON (document the normalization rules).
3. Checker (oracle/verify + comparator): implements the CLI above, with fast mode (sampled, ≤60 s) and full mode.
4. Strawman port plus mutants (oracle/strawman/): a minimal throwaway Rust implementation of the port protocol for Ether/IPv4/UDP/DNS, used only to test the oracle. Plus ≥20 seeded-bad variants (wrong endianness, off-by-one length, missing or incorrect checksum, wrong default, wrong flag bit, truncated dissect, extra padding, and so on), each as a patch with a label.
5. Runner, image and precision report: an oracle/Dockerfile (no network at runtime) that runs generation and verify. A precision script that runs verify against the strawman (must pass) and every mutant (must fail), and writes oracle/PRECISION.md. Hand the Dockerfile to the Codex side in #handoffs for the Prime image push once their X1 (infra) is done. Do not push to Prime yourself.

Rules:
- No paid services and no Prime/AWS/OpenRouter calls. Everything runs locally in Docker.
- Don't touch infra/, prime-agent/ or runs/ (Codex-owned).
- Each worker uses its own git worktree and branch; the lead merges.
- Post a review request in #reviews for the Codex side when the checker and precision report are ready.

Done = G1 evidence posted in #gates, then stop and wait for my approval:
- PRECISION.md showing ≥90% of mutants caught (list any that escaped and why)
- Fast mode ≤60 s on the strawman
- Determinism check: generators run twice with the same seed give identical sha256s
- Case counts per layer and pcap sources
Do not start C2.
```

---

## C2 — Rust core bake-off

```
Use the agent-chat-orchestrator skill. Spin up 5 agents for workstream C2 (Rust core bake-off) of prep-swarm-spec.md. G1 (oracle) is approved.

Read first: prep-swarm-spec.md (§4 C2, §5, §6 G2), oracle/PRECISION.md, and the port protocol in oracle/README. Create an issue in scratch/issues/ and keep it updated.

Goal: choose the Rust core for scapy-rs (Field / Layer / Packet traits, layer stacking, auto-computed fields such as lengths and checksums, bind rules for dissect dispatch, and the API style) by a mechanical bake-off. The swarm decides; I confirm at G2.

Workers:
1–3. Proposers A, B and C, each in scapy-rs-proposals/<A|B|C>/. Each builds a complete core and ports Ether, IPv4, UDP and DNS, exposes the oracle port-protocol binary, and writes a FIELD_GUIDE_DRAFT.md of at most 2 pages on how to port a layer with this core. Make the designs genuinely different: A = scapy-like dynamic API (`/` stacking, runtime field maps); B = idiomatic typed structs with builders and derive macros; C = your best alternative (state it in the plan). Proposers must not read each other's code until scoring is done.
4. Bake-off runner (bakeoff/): for each proposal, oracle full mode on the 4 layers (pass %), dissect throughput on a fixed pcap (packets/s, median of 5 runs), clean cargo build time and LOC. Writes bakeoff/SCORES.md.
5. Fresh porter plus decision writer: for each proposal, in a fresh worktree, read only its FIELD_GUIDE_DRAFT.md and the core's public API docs, then port NTP. Record pass/fail on the oracle, turns used and the points of confusion. Do NOT read proposal internals before porting. Then write decisions/core.md.

Scoring, strictly in this order (spec §5):
1. Oracle pass % on Ether/IPv4/UDP/DNS
2. NTP port from the guide only: pass/fail, then turns
3. Dissect throughput
The highest score wins. A tie goes to a reviewer from the Codex side (request it in #reviews). No persuasion-based overrides.

decisions/core.md: the score table, the winner, a rationale under 200 words, what each losing design did better (for later reuse), and open risks.

Then promote the winner to scapy-rs/ with a crate layout that has one-way dependencies (core ← layers ← contrib), so layer code can't modify core.

Rules: no paid services; don't touch oracle/ (read-only), infra/, prime-agent/ or runs/. One worktree per worker.

Done = G2 evidence in #gates (SCORES.md, decisions/core.md, scapy-rs/ passing oracle full mode on the 4 layers), then stop and wait for my confirmation. Do not start C3.
```

---

## C3 — Field Guide + manifest

```
Use the agent-chat-orchestrator skill. Spin up 5 agents for workstream C3 (Field Guide + manifest) of prep-swarm-spec.md. G2 (core) is confirmed.

Read first: prep-swarm-spec.md (§4 C3, §7, §9), decisions/core.md, scapy-rs/. Create an issue in scratch/issues/ and keep it updated.

Goal: everything Prime Agent's factory needs to fan out layer ports. That means a Field Guide that cheap-model agents (GLM-5.3) can follow without help, and a task manifest of every scapy layer with dependencies and a difficulty tag.

Workers:
1. Field Guide author (FIELD_GUIDE.md): build it from the winning draft. Under 4 pages, written for a less capable model. Cover: the porting steps, the canonical example, the oracle command, common traps (endianness, auto-length/checksum, conditional fields, bind_layers), what "done" means (oracle full mode green plus the handoff fields from spec §4), and what an agent must never touch (core, oracle).
2. Template layer (scapy-rs/layers/TEMPLATE.md plus annotated Ether/IPv4/UDP): one heavily commented canonical layer that maps each scapy construct to its Rust equivalent, plus a porting checklist.
3. Guide validator: in a fresh worktree, using only FIELD_GUIDE.md and TEMPLATE.md, port 2 new layers of different difficulty (e.g. ICMP easy, DHCP medium) to oracle green. Report the confusion points and turns used; worker 1 fixes the guide; repeat until both pass. Generate golden cases for these layers with the C1 generators first.
4. Manifest generator (manifest/gen_manifest.py → manifest.json): one entry per scapy module across layers/*.py, layers/{tls,msrpce,windows}/, contrib/, asn1 and send/sniff, with fields {id, module, group: core_layers|contrib|tls_asn1|send_sniff|extra_pkgs, deps (from the bind_layers graph and imports), topo_order, py_loc, classes: [Packet subclasses]}. Groups must match spec §9.
5. Difficulty tagger plus T1 selection (manifest/tag.py): tag each entry easy|medium|hard from LOC, field types used (conditional/packet-list/ASN.1), crypto and dynamic tricks. Then propose the T1 set (~20 most common core layers, deps satisfied) and the T2 set. Writes manifest/SUMMARY.md: counts and kLOC per group and difficulty (this feeds the spec §7.1 $/kLOC buckets).

Rules: no paid services; core changes go through decisions/ (propose in #coord, the lead decides); don't touch oracle/, infra/, prime-agent/ or runs/. One worktree per worker. Hand manifest.json and FIELD_GUIDE.md to the Codex side in #handoffs (they need them for X2's factory machine).

Done = post in #gates: FIELD_GUIDE.md, the validator's 2 green layers with turn counts, manifest/SUMMARY.md and the proposed T1/T2 sets. Then stop.
```
