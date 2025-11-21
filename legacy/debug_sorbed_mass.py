#!/usr/bin/env python3
"""Debug sorbed mass calculation for extreme Kd"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
from project_paths import output_path
from parameter_extractor import ParameterExtractor
import subprocess
import sys

# Run the model
extractor = ParameterExtractor()
result = extractor.create_contam_file('GAC', 'Benzo[a]pyrene')

print(f"Kd = {result['Kd']:,.0f} L/kg")
print(f"fe = {result['fe1']}")

subprocess.run([sys.executable, 'hydraulics.py'], capture_output=True, check=True)
result_transport = subprocess.run([sys.executable, 'transport.py'],
                                 capture_output=True, text=True, check=True)

# Extract key numbers from transport output
for line in result_transport.stdout.split('\n'):
    if 'Final Mass Stored:' in line or 'filter_soil' in line.lower():
        print(line)

# Try to understand the sorbed concentration
print("\nAnalyzing concentration and sorption:")
print("="*80)

# Typical values
ro = 1.5  # kg/L from transport.py line 102
nf = 0.4  # porosity
Kd = result['Kd']
fe = result['fe1']

# Expected retardation
R_effective = 1 + (ro * (1-fe) * Kd) / nf
print(f"Effective retardation factor: R = {R_effective:,.0f}")

# If influent concentration is 0.051 mg/L
C_in = 0.051
C_dissolved_expected = C_in / R_effective
sk_expected = (1-fe) * Kd * C_dissolved_expected

print(f"\nFor influent C = {C_in} mg/L:")
print(f"  Expected dissolved C: {C_dissolved_expected:.6e} mg/L")
print(f"  Expected sorbed sk: {sk_expected:.6e} mg/kg")
print(f"  Ratio sorbed/dissolved: {sk_expected/C_dissolved_expected if C_dissolved_expected > 0 else 0:.6e}")

# Calculate expected stored mass
Df = 0.5  # m (from geom.txt line 2)
Abott = 13.0275  # m² (from geom.txt line 1)
n = 10  # number of cells
dz = Df / n

# If each cell has concentration ~C_dissolved_expected
total_sorbed_mass_per_cell = sk_expected * ro * dz * Abott * 1000  # mg/kg * kg/L * m * m² * L/m³
print(f"\nExpected sorbed mass per cell: {total_sorbed_mass_per_cell:.6e} mg")
print(f"Total for {n} cells: {n * total_sorbed_mass_per_cell:.6e} mg")

print("\n" + "="*80)
print("CONCLUSION:")
print("="*80)
print(f"""
With extreme Kd = {Kd:,.0f} L/kg and R = {R_effective:,.0f}:

1. Dissolved concentrations are reduced by factor of {R_effective:,.0f}
2. Almost all mass goes into sorbed phase
3. Effluent concentration ≈ 0 (correct behavior for extreme sorption)
4. But stored mass calculation may have numerical issues

The mass is there, but might be:
- Lost to numerical roundoff (concentrations ~ 10⁻²² mg/L)
- Not being correctly summed in final mass balance
- Issue with how sorbed mass is accumulated over time

Need to check:
- Are sk values actually being calculated correctly?
- Is the final summation (line 519 in transport.py) working?
- Are intermediate sorbed concentrations being tracked?
""")
