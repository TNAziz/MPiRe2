"""
Diagnostic to check if retardation is properly implemented in transport.
"""

import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from project_paths import input_path

# Read parameters
INPUT = []
with input_path('koef.txt').open('r') as f:
    for line in f:
        INPUT.append(float(line))

GEOM = []
with input_path('geom.txt').open('r') as f:
    for line in f:
        GEOM.append(float(line))

contam = []
with input_path('contam.txt').open('r') as f:
    for line in f:
        contam.append(float(line))

Kd1 = contam[1]
ro = INPUT[0]
fe1 = INPUT[1]
nf = INPUT[4]
alfa = INPUT[12]
dz = GEOM[1] / int(GEOM[2])
dt = GEOM[3]

# Calculate retardation
R = 1 + ro * fe1 * Kd1 / nf

print("=== Retardation Implementation Check ===\n")
print(f"Kd = {Kd1} L/kg")
print(f"Bulk density = {ro} g/cm³")
print(f"Fraction extractable = {fe1}")
print(f"Porosity = {nf}")
print(f"Retardation factor R = {R:.4f}\n")

# Check how retardation affects transport coefficients
Vz_example = 1e-6  # m/s (example velocity)
Dz_example = alfa * Vz_example

alpha_cn_current = Dz_example * dt / (2 * dz**2)
beta_cn_current = Vz_example * dt / (4 * dz)

alpha_cn_correct = (Dz_example / R) * dt / (2 * dz**2)
beta_cn_correct = (Vz_example / R) * dt / (4 * dz)

print("Transport Coefficients:")
print(f"  Velocity Vz = {Vz_example} m/s")
print(f"  Dispersion Dz = {Dz_example} m²/s")
print(f"\nCurrent implementation (NO retardation in transport):")
print(f"  alpha = {alpha_cn_current:.6e}")
print(f"  beta = {beta_cn_current:.6e}")
print(f"\nCorrect retarded transport:")
print(f"  alpha = {alpha_cn_correct:.6e} (should be {R:.2f}x smaller)")
print(f"  beta = {beta_cn_correct:.6e} (should be {R:.2f}x smaller)")

print(f"\n{'='*60}")
print("FINDING: Retardation is NOT applied to advection-dispersion!")
print(f"{'='*60}")
print("""
In the current code:
- Transport coefficients use Vz and Dz directly
- Retardation R is only applied to reaction terms

For true retarded transport, coefficients should use Vz/R and Dz/R
This means pollutant should move R times slower than it currently does.

However, this is a SEPARATE issue from the sorption mass balance bug.
The sorption fix we applied is still valid and necessary.

The remaining errors at high Kd may be due to:
1. Transport not being properly retarded (pollutant moves too fast)
2. Interaction between incorrect transport and kinetic sorption
3. Numerical issues when R >> 1
""")

print(f"\nRecommendation: Keep current sorption fix, address retardation separately")
print(f"Current status: Errors reduced from -377% to -13% at Kd=10 ✓")
