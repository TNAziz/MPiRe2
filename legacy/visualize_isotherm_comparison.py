#!/usr/bin/env python3
"""
Visualize the difference between linear and capacity-limited isotherms
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
import matplotlib.pyplot as plt

# Parameters
Kd = 13270337  # L/kg (GAC + Benzo[a]pyrene)
Smax_low = 50000  # mg/kg (5% by weight - conservative)
Smax_high = 200000  # mg/kg (20% by weight - optimistic)

# Range of dissolved concentrations
c = np.logspace(-6, 0, 1000)  # From 1e-6 to 1 mg/L

# Isotherms
sk_linear = Kd * c
sk_langmuir_low = (Smax_low * Kd * c) / (1 + Kd * c)
sk_langmuir_high = (Smax_high * Kd * c) / (1 + Kd * c)

# Create figure
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Full range (log-log)
ax = axes[0, 0]
ax.loglog(c, sk_linear, 'b-', linewidth=2, label='Linear (current model)')
ax.loglog(c, sk_langmuir_low, 'r--', linewidth=2, label=f'Langmuir (Smax={Smax_low:,} mg/kg)')
ax.loglog(c, sk_langmuir_high, 'g--', linewidth=2, label=f'Langmuir (Smax={Smax_high:,} mg/kg)')
ax.axhline(Smax_low, color='r', linestyle=':', alpha=0.5, label='Max capacity (low)')
ax.axhline(Smax_high, color='g', linestyle=':', alpha=0.5, label='Max capacity (high)')
ax.set_xlabel('Dissolved Concentration [mg/L]', fontsize=12)
ax.set_ylabel('Sorbed Concentration [mg/kg]', fontsize=12)
ax.set_title('Sorption Isotherms (Full Range)', fontsize=14, fontweight='bold')
ax.legend(fontsize=9)
ax.grid(True, alpha=0.3)

# Plot 2: Low concentration range (linear scale)
ax = axes[0, 1]
c_low = np.linspace(0, 1e-5, 1000)
sk_linear_low = Kd * c_low
sk_langmuir_low_region = (Smax_low * Kd * c_low) / (1 + Kd * c_low)
sk_langmuir_high_region = (Smax_high * Kd * c_low) / (1 + Kd * c_low)

ax.plot(c_low * 1e6, sk_linear_low, 'b-', linewidth=2, label='Linear')
ax.plot(c_low * 1e6, sk_langmuir_low_region, 'r--', linewidth=2, label='Langmuir (low Smax)')
ax.plot(c_low * 1e6, sk_langmuir_high_region, 'g--', linewidth=2, label='Langmuir (high Smax)')
ax.set_xlabel('Dissolved Concentration [μg/L]', fontsize=12)
ax.set_ylabel('Sorbed Concentration [mg/kg]', fontsize=12)
ax.set_title('Low Concentration (Models Match)', fontsize=14, fontweight='bold')
ax.legend(fontsize=9)
ax.grid(True, alpha=0.3)

# Plot 3: Percent of capacity
ax = axes[1, 0]
percent_capacity_low = 100 * sk_langmuir_low / Smax_low
percent_capacity_high = 100 * sk_langmuir_high / Smax_high

ax.semilogx(c, percent_capacity_low, 'r-', linewidth=2, label=f'Smax={Smax_low:,} mg/kg')
ax.semilogx(c, percent_capacity_high, 'g-', linewidth=2, label=f'Smax={Smax_high:,} mg/kg')
ax.axhline(50, color='orange', linestyle='--', linewidth=1.5, label='50% (design limit)')
ax.axhline(70, color='red', linestyle='--', linewidth=1.5, label='70% (replacement)')
ax.set_xlabel('Dissolved Concentration [mg/L]', fontsize=12)
ax.set_ylabel('Percent of Maximum Capacity [%]', fontsize=12)
ax.set_title('Capacity Utilization', fontsize=14, fontweight='bold')
ax.set_ylim([0, 105])
ax.legend(fontsize=9)
ax.grid(True, alpha=0.3)

# Plot 4: Error from using linear model
ax = axes[1, 1]
error_low = 100 * (sk_linear - sk_langmuir_low) / sk_langmuir_low
error_high = 100 * (sk_linear - sk_langmuir_high) / sk_langmuir_high

ax.semilogx(c, error_low, 'r-', linewidth=2, label=f'Smax={Smax_low:,} mg/kg')
ax.semilogx(c, error_high, 'g-', linewidth=2, label=f'Smax={Smax_high:,} mg/kg')
ax.axhline(10, color='orange', linestyle='--', alpha=0.5, label='10% error')
ax.axhline(50, color='red', linestyle='--', alpha=0.5, label='50% error')
ax.set_xlabel('Dissolved Concentration [mg/L]', fontsize=12)
ax.set_ylabel('Error from Linear Model [%]', fontsize=12)
ax.set_title('Linear Model Over-Prediction', fontsize=14, fontweight='bold')
ax.legend(fontsize=9)
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('data/outputs/isotherm_comparison.png', dpi=300, bbox_inches='tight')
print("Figure saved: data/outputs/isotherm_comparison.png")

# Print key concentration thresholds
print("\n" + "="*80)
print("KEY THRESHOLDS FOR GAC + Benzo[a]pyrene")
print("="*80)

print(f"\nWith Kd = {Kd:,.0f} L/kg:")

for Smax in [Smax_low, Smax_high]:
    print(f"\n  Smax = {Smax:,} mg/kg ({Smax/10000:.1f}% by weight):")

    # Find concentration at 50% capacity
    # Solve: 0.5*Smax = (Smax * Kd * c) / (1 + Kd * c)
    # 0.5 * (1 + Kd*c) = Kd*c
    # 0.5 = 0.5*Kd*c
    # c = 1/Kd
    c_50 = 1 / Kd
    print(f"    50% capacity at c ≈ {c_50:.2e} mg/L = {c_50*1e6:.3f} μg/L")

    # Find concentration at 70% capacity
    # 0.7*Smax = (Smax * Kd * c) / (1 + Kd * c)
    # 0.7 + 0.7*Kd*c = Kd*c
    # 0.7 = 0.3*Kd*c
    # c = 0.7/(0.3*Kd) = 7/(3*Kd)
    c_70 = 7 / (3 * Kd)
    print(f"    70% capacity at c ≈ {c_70:.2e} mg/L = {c_70*1e6:.3f} μg/L")

    # Find concentration at 90% capacity
    c_90 = 9 / Kd
    print(f"    90% capacity at c ≈ {c_90:.2e} mg/L = {c_90*1e6:.3f} μg/L")

print("\n" + "="*80)
print("INTERPRETATION")
print("="*80)

print(f"""
For typical bioretention operation:
  - Stormwater concentrations: 0.1 - 10 μg/L for PAHs
  - Filter dissolved concentrations: Much lower due to settling/filtration

With extremely high Kd ({Kd:,.0f} L/kg):
  - Dissolved concentrations in filter: ~10^-58 mg/L (essentially zero)
  - Even at 1 μg/L (10^-3 mg/L), well below capacity threshold
  - Linear isotherm is appropriate for SHORT-TERM simulations

However:
  - Over MANY YEARS of continuous loading
  - Cumulative mass could approach capacity
  - Would need Langmuir model to predict breakthrough
  - Service life estimation requires capacity consideration

Bottom line:
  ✅ Current model OK for individual storm events
  ⚠️  Need capacity model for multi-year service life predictions
""")

plt.show()
