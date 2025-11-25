#!/usr/bin/env python3
"""
Diagnose the extreme Kd mass balance issue

Specifically investigate GAC + Benzo[a]pyrene (worst case)
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



from parameter_extractor import ParameterExtractor
import subprocess
import sys
import numpy as np
from project_paths import output_path

# Extract parameters for worst case
extractor = ParameterExtractor()
result = extractor.create_contam_file('GAC', 'Benzo[a]pyrene')

print("="*80)
print("EXTREME Kd DIAGNOSTIC - GAC + Benzo[a]pyrene")
print("="*80)
print(f"\nParameters:")
print(f"  Kd = {result['Kd']:,.0f} L/kg")
print(f"  fe1 = {result['fe1']}")
print(f"  fe2 = {result['fe2']}")
print(f"  Retardation ~ {1 + 1.5*result['Kd']/0.4:,.0f}")

# Run model
print("\nRunning hydraulics...")
subprocess.run([sys.executable, 'hydraulics.py'],
               capture_output=True, check=True)

print("Running transport...")
result_transport = subprocess.run([sys.executable, 'transport.py'],
                                 capture_output=True, text=True, check=True)

# Parse output
print("\n" + "="*80)
print("MODEL OUTPUT:")
print("="*80)
for line in result_transport.stdout.split('\n'):
    if 'Mass Balance' in line or 'Mass' in line and ':' in line or 'Error' in line:
        print(line)

# Analyze concentration profiles
print("\n" + "="*80)
print("CONCENTRATION PROFILE ANALYSIS:")
print("="*80)

try:
    conc = np.loadtxt(output_path('outC.txt'))
    print(f"Effluent concentration:")
    print(f"  Min: {np.min(conc):.6e} mg/L")
    print(f"  Max: {np.max(conc):.6e} mg/L")
    print(f"  Mean: {np.mean(conc):.6e} mg/L")
    print(f"  Final: {conc[-1]:.6e} mg/L")

    # Check Cin
    from project_paths import input_path
    cin = np.loadtxt(input_path('Cin.txt'))
    print(f"\nInput concentration:")
    print(f"  Max: {np.max(cin):.6e} mg/L")
    print(f"  Total mass in: {np.sum(cin) * 0.001 * 30:.2f} mg (approx)")

except Exception as e:
    print(f"Could not analyze concentrations: {e}")

print("\n" + "="*80)
print("DIAGNOSIS:")
print("="*80)
print("""
The issue appears to be:

1. With extreme Kd (13 million L/kg), the sorbed concentration is calculated as:
   sk = (1 - fe) * Kd * C_dissolved

2. If fe = 1.0 (all sites available), then (1-fe) = 0, giving sk = 0
   This would mean NO sorption, which contradicts the purpose of Kd!

3. There may be a parameter definition issue with 'fe' or the equilibrium
   sorption implementation needs review.

4. The stored mass calculation sums sorbed concentrations across all cells:
   mass_stored = sum(sk) * ro * volume

5. With extreme Kd, this sum might be incorrectly accounting for mass.

RECOMMENDATION:
- Check if 'fe' parameter is correctly defined (should it be 0 for equilibrium?)
- Verify equilibrium sorption mass balance formula
- Add validation that stored mass cannot exceed input mass
""")
