"""Sandbox cost per tier for SWE workloads (derived; rates from web, 2026-10-18).

One sandbox per non-planner agent for the whole run (persistent pattern).
Base shape: 2 vCPU, 4 GiB RAM, 10 GiB disk; agent CPU busy 25% of wall-clock.
"""

VCPU, MEM_GIB, DISK_GIB, BUSY = 2, 4, 10, 0.25

# (agents, planners, hours) -- tiers and run lengths from agent-swarm-reference.md §5/§6.3
TIERS = {"T1": (5, 1, 4), "T2": (25, 4, 4), "T3": (100, 11, 2), "T4": (1000, 31, 0.5)}
TOKEN_BASE = {"T1": 5.23, "T2": 9.01, "T3": 11.77, "T4": 17.05}  # §6.3 base $/run


def reserved(cpu, mem, disk=0.0):
    """Billed on allocated resources for sandbox lifetime."""
    return VCPU * cpu + MEM_GIB * mem + DISK_GIB * disk


def active_cpu(cpu, mem, mem_gib=MEM_GIB):
    """CPU billed only while busy; memory billed while provisioned."""
    return VCPU * BUSY * cpu + mem_gib * mem


# $ per sandbox-hour
RATES = {
    # EC2 spot c7a ~$0.018/vCPU-h incl. 2 GiB/vCPU; 2x oversubscription since agents are 25% busy
    "EC2 spot, own Docker (2x oversub)": VCPU * 0.018 / 2,
    # EC2 on-demand c7a ~$0.051/vCPU-h [assumption, verify]
    "EC2 on-demand, own Docker (2x oversub)": VCPU * 0.051 / 2,
    "Prime (promo to Dec 22)": reserved(0.02, 0.0125, 0.0002),
    "Morph (MCU $0.05 = 1 vCPU+4 GB+16 GB)": VCPU * 0.05,
    "Fly Sprites (usage; ~2 GiB resident)": VCPU * BUSY * 0.0385 + 2 * 0.021875,
    "Cloudflare (standard-3: 8 GiB)": active_cpu(0.072, 0.009, mem_gib=8),
    "Vercel (active CPU)": active_cpu(0.128, 0.0212),
    "E2B / Daytona": reserved(0.0504, 0.0162),
    "Modal": reserved(0.071, 0.024),
}

sbx_hours = {t: (n - p) * h for t, (n, p, h) in TIERS.items()}
peak_vcpu = {t: (n - p) * VCPU for t, (n, p, h) in TIERS.items()}

print("sandbox-hours:", sbx_hours)
print("peak reserved vCPU:", peak_vcpu, "| with 2x oversub:", {t: v // 2 for t, v in peak_vcpu.items()})
print()
print(f"{'provider':42s} {'$/sbx-h':>8s} " + " ".join(f"{t:>7s}" for t in TIERS) + f" {'T1-T4':>7s}")
for name, rate in RATES.items():
    costs = [sbx_hours[t] * rate for t in TIERS]
    print(f"{name:42s} {rate:8.3f} " + " ".join(f"{c:7.2f}" for c in costs) + f" {sum(costs):7.2f}")
print(f"{'tokens (base, §6.3)':42s} {'':8s} " + " ".join(f"{TOKEN_BASE[t]:7.2f}" for t in TIERS)
      + f" {sum(TOKEN_BASE.values()):7.2f}")

# Ephemeral pattern: sandbox only alive while building/testing (+20% startup/sync overhead)
print("\nephemeral (reserved-billing providers pay ~BUSY*1.2 of persistent):")
for name in ("Prime (promo to Dec 22)", "E2B / Daytona"):
    print(f"  {name:40s} T4 ${sbx_hours['T4'] * RATES[name] * BUSY * 1.2:.2f}")
