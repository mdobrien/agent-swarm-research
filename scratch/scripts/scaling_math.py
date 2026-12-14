"""Scaling math for Prime Agent runs on GLM-5.3 + full-port cost per scapy group (derived, 2026-10-19).

Turn model (agent-swarm-reference.md §6.2): 60 turns/h, 30K context, 90% cache hit, 1K output/turn.
GLM-5.3 defaults to max reasoning effort, so 3K and 10K output columns matter.
"""

# (input, output, cache_read) $/1M tokens
# GLM-5.3 endpoints from data/openrouter/z-ai_glm-5.3.json (2026-10-18). Target: fp8, US-HQ, no fp4.
PRICES = {
    "GLM-5.3 Sail Research fp8 (target)": (0.50, 1.505, 0.119),
    "GLM-5.3 Novita fp8 (backup)": (0.70, 2.20, 0.13),
    "GLM-5.3 Io Net fp8 (backup)": (0.49, 2.60, 0.19),
    "GLM-5.3 list (Prime/Together/...)": (1.40, 4.40, 0.26),
}
CTX, HIT, TURNS_PER_H = 30_000, 0.9, 60
OUTPUTS = (1_000, 3_000, 10_000)

# tier: (agents, hours per run) -- §6.3 run lengths; Prime sandbox $0.092/sbx-h (sandbox_costs.py)
TIERS = {"T1 (5)": (5, 4), "T2 (25)": (25, 4), "T3 (100)": (100, 2)}
SANDBOX_PER_H = 0.092


def turn_cost(price, out):
    inp, outp, cache = price
    return (CTX * HIT * cache + CTX * (1 - HIT) * inp + out * outp) / 1e6


print("== Per-run cost by tier (tokens; all agents on the model) ==")
for name, price in PRICES.items():
    print(f"\n{name}")
    print(f"  {'tier':10s} {'agent-h':>7s} " + " ".join(f"{'out ' + str(o // 1000) + 'K':>9s}" for o in OUTPUTS) + f" {'sandbox':>8s}")
    for tier, (n, h) in TIERS.items():
        agent_h = n * h
        costs = [agent_h * TURNS_PER_H * turn_cost(price, o) for o in OUTPUTS]
        print(f"  {tier:10s} {agent_h:7d} " + " ".join(f"{c:9.2f}" for c in costs) + f" {agent_h * SANDBOX_PER_H:8.2f}")

# Full-port prior: Carlini anchor = 2B input + 140M output tokens per ~100k Rust LOC (reports 02/03).
# => per kLOC: 20M input (90% cached) + 1.4M output. Assumes Rust LOC ~ Python LOC. Range 0.5x-3x.
IN_PER_KLOC, OUT_PER_KLOC = 20e6, 1.4e6
GROUPS = {  # Python LOC from secdev/scapy shallow clone 2026-10-18
    "Core layers (layers/*.py, 62 files)": 71_622,
    "Contrib (186 files)": 93_512,
    "TLS + ASN.1 + crypto (layers/tls 35 files + asn1)": 17_908 + 3_507,
    "send/sniff/automata + arch": 5_220 + 8_254,
    "Extra layer pkgs (msrpce + windows, 24 files)": 17_118 + 1_952,
}


def kloc_cost(price):
    inp, outp, cache = price
    return (IN_PER_KLOC * HIT * cache + IN_PER_KLOC * (1 - HIT) * inp + OUT_PER_KLOC * outp) / 1e6


print("\n== Full-port prior by group ($, center [0.5x-3x]) ==")
names = list(PRICES)
print(f"  {'group':52s} {'kLOC':>6s} " + " ".join(f"{n.split(' (')[0][:22]:>24s}" for n in names))
for group, loc in GROUPS.items():
    cells = []
    for n in names:
        c = loc / 1000 * kloc_cost(PRICES[n])
        cells.append(f"{c:7.0f} [{c * 0.5:5.0f}-{c * 3:5.0f}]")
    print(f"  {group:52s} {loc / 1000:6.1f} " + " ".join(f"{x:>24s}" for x in cells))
print("\n$/kLOC:", {n: round(kloc_cost(p), 2) for n, p in PRICES.items()})
