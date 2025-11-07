"""
Analyze submerged zone two-site formulation for consistency with filter.
"""

import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from project_paths import input_path

print("=== Submerged Zone Two-Site Formulation Analysis ===\n")

# Read parameters
INPUT = []
with input_path('koef.txt').open('r') as f:
    for line in f:
        INPUT.append(float(line))

contam = []
with input_path('contam.txt').open('r') as f:
    for line in f:
        contam.append(float(line))

Kd = 10.0  # Test at high Kd
fe = INPUT[1]
ro = INPUT[0]
nsz = INPUT[5]
alfak = contam[2]

print(f"Parameters (Kd = {Kd} L/kg):")
print(f"  fe = {fe:.4f} (equilibrium fraction)")
print(f"  (1-fe) = {1-fe:.4f} (kinetic fraction)")
print(f"  ro = {ro} g/cm³")
print(f"  nsz = {nsz}")
print(f"  alfak = {alfak:.2e} s⁻¹\n")

print("=" * 70)
print("FILTER TWO-SITE FORMULATION:")
print("=" * 70)
print()
print("Equilibrium fraction (fe):")
print("  - Handled via retardation: R = 1 + ρ×fe×Kd/θ")
print("  - Appears in transport coefficients: Vz/R, Dz/R")
print("  - Mass implicitly in water concentration")
print()
print("Kinetic fraction (1-fe):")
print("  - Explicitly tracked as S_k")
print("  - dS_k/dt = alfak × ((1-fe)×Kd×C - S_k)")
print("  - Source term in transport equation")
print()

print("=" * 70)
print("SUBMERGED ZONE TWO-SITE FORMULATION:")
print("=" * 70)
print()
print("Current implementation:")
print("  AA = cS[t]×(hsz[t]×nsz×Abott + hsz[t]×ρ×fe×Kd×Abott)")
print("  DD = hsz[t+1]×nsz×Abott + ρ×fe×Kd×Abott×hsz[t+1] + ...")
print("  CC = ρ×Abott×0.5×(hsz[t]+hsz[t+1])×alfak×((1-fe)×Kd×cS[t] - sKS[t])×dt")
print()

print("Analysis:")
print("  - Equilibrium fraction (fe×Kd) appears EXPLICITLY in AA and DD")
print("  - Kinetic fraction ((1-fe)×Kd) appears EXPLICITLY in CC")
print("  - This is DIFFERENT from filter where equilibrium is implicit!")
print()

print("=" * 70)
print("POTENTIAL ISSUE:")
print("=" * 70)
print()
print("The submerged zone treats equilibrium sorption explicitly in")
print("the mass balance (via ro×fe×Kd terms), while the filter treats")
print("it implicitly via retardation.")
print()
print("This creates an inconsistency at the interface between filter")
print("and submerged zone, which could cause mass balance errors.")
print()

# Calculate the magnitude of the effect
C_example = 1.0  # mg/L
hsz_example = 0.1  # m (typical submerged zone depth)
Abott_example = 6.51375  # m²

# Equilibrium sorbed mass in submerged zone
S_eq = fe * Kd * C_example
mass_eq_sz = S_eq * (ro * 1000.0) * (hsz_example * Abott_example)

# Kinetic sorbed mass (if at equilibrium)
S_k_eq = (1 - fe) * Kd * C_example
mass_k_sz = S_k_eq * (ro * 1000.0) * (hsz_example * Abott_example)

# Total sorbed
mass_total_sorbed = mass_eq_sz + mass_k_sz

# Dissolved mass
mass_dissolved = C_example * (nsz * hsz_example * Abott_example) * 1000.0

print(f"Example calculation (C = {C_example} mg/L, hsz = {hsz_example} m):")
print(f"  Dissolved mass: {mass_dissolved:.2f} mg")
print(f"  Equilibrium sorbed: {mass_eq_sz:.2f} mg")
print(f"  Kinetic sorbed: {mass_k_sz:.2f} mg")
print(f"  Total sorbed: {mass_total_sorbed:.2f} mg")
print(f"  Sorbed/Dissolved ratio: {mass_total_sorbed/mass_dissolved:.2f}")
print()

print("=" * 70)
print("RECOMMENDATION:")
print("=" * 70)
print()
print("Option 1: Make submerged zone consistent with filter")
print("  - Remove explicit ro×fe×Kd terms from AA and DD")
print("  - Add retardation to submerged zone like filter")
print("  - Keep only kinetic sorption explicit")
print()
print("Option 2: Keep current hybrid formulation")
print("  - Document that submerged zone uses different approach")
print("  - Accept ~11% error at very high Kd as limitation")
print()
print("Option 1 is more theoretically consistent but requires")
print("reformulating the semi-implicit submerged zone solver.")
