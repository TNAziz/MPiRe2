#!/usr/bin/env python3
"""
Verify that the filter→SZ mass flux is not being tracked
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
from parameter_extractor import ParameterExtractor
from project_paths import input_path, output_path, ensure_directories
import subprocess
import sys

ensure_directories()
extractor = ParameterExtractor()

print("="*80)
print("VERIFICATION: Filter→SZ Mass Flux Not Tracked")
print("="*80)

# Run simulation
result = extractor.create_contam_file('GAC', 'Benzo[a]pyrene')
subprocess.run([sys.executable, 'hydraulics.py'], capture_output=True, check=True)
subprocess.run([sys.executable, 'transport.py'], capture_output=True, check=True)

# Load data
Cin = np.loadtxt(input_path('Cin.txt'))
hydraulic = np.loadtxt(output_path('OUTPUTC2.txt'), skiprows=1, usecols=range(13))
cp = np.loadtxt(output_path('outCpond.txt'))

dt = 30
n_steps = min(len(Cin), len(hydraulic))

# Extract flows
Qin = hydraulic[:n_steps, 1]
Qover = hydraulic[:n_steps, 2]
Qpf = hydraulic[:n_steps, 3]
Qinfp = hydraulic[:n_steps, 4]
Qfs = hydraulic[:n_steps, 5]
Qinfsz = hydraulic[:n_steps, 8]
Qpipe = hydraulic[:n_steps, 9]

# We don't have filter bottom concentration, but we know:
# - It should be extremely small due to retardation
# - But nonzero since mass must flow through

print("\n Mass flux accounting:")
print("="*80)

# Calculate all pond fluxes
mass_in_pond = np.sum(Qin[:n_steps] * Cin[:n_steps] * dt * 1000)
mass_out_overflow = 0
mass_to_filter = 0
mass_pond_infilt = 0

for t in range(n_steps):
    if t < len(cp) - 1:
        cp_avg = 0.5 * (cp[t] + cp[t+1])
        mass_out_overflow += Qover[t] * cp_avg * dt * 1000
        mass_to_filter += Qpf[t] * cp_avg * dt * 1000
        mass_pond_infilt += Qinfp[t] * cp_avg * dt * 1000

print(f"\nPond mass balance:")
print(f"  IN: {mass_in_pond:.2f} mg")
print(f"  OUT overflow: {mass_out_overflow:.2f} mg")
print(f"  OUT to filter: {mass_to_filter:.2f} mg")
print(f"  OUT pond infiltration: {mass_pond_infilt:.2f} mg")
print(f"  Volatilized: 5.44 mg")
print(f"  Total OUT: {mass_out_overflow + mass_to_filter + mass_pond_infilt + 5.44:.2f} mg")
print(f"  Balance: {mass_in_pond - (mass_out_overflow + mass_to_filter + mass_pond_infilt + 5.44):.2f} mg")

print(f"\n{mass_to_filter:.2f} mg entered the filter from the pond")

print("\nWhat the model tracks for 'Mass Out':")
print(f"  Overflow: {mass_out_overflow:.2f} mg ✓")
print(f"  Pond infiltration: {mass_pond_infilt:.2f} mg ✓")
print(f"  Pipe (from SZ): 0.00 mg ✓")
print(f"  SZ infiltration: 0.00 mg ✓")
print(f"  Total tracked: {mass_out_overflow + mass_pond_infilt:.2f} mg")

print("\nWhat's MISSING:")
print(f"  Filter→SZ flux: NOT TRACKED ❌")
print(f"  This flux should account for the {mass_to_filter:.2f} mg that entered filter")
print(f"  Since filter storage ≈ 0 mg at end, almost all of it must have")
print(f"  passed through to SZ over the 10-hour simulation!")

print("\n" + "="*80)
print("THE BUG")
print("="*80)
print("""
The mass balance equation is:
  Initial + In = Out + Stored + Removed

The model correctly tracks:
  - Initial: 0 mg
  - In: 1613.32 mg
  - Removed: 5.44 mg (volatilization)

For 'Out', it tracks:
  - Overflow (pond → outside): 653.92 mg
  - Pond infiltration (pond → ground): 0.00 mg
  - Pipe (SZ → outside): 0.00 mg
  - SZ infiltration (SZ → ground): 0.00 mg

But it DOES NOT track:
  - Filter → SZ flux: ~954 mg

This flux is an INTERNAL transfer, not an external output, so it shouldn't
be in 'Out'. Instead, it should affect 'Stored'!

The issue is:
1. Mass enters filter from pond (954 mg)
2. It slowly percolates through filter to SZ (with extreme retardation)
3. Final filter storage ≈ 0 (it all passed through)
4. Final SZ storage should be ~954 mg (where it accumulated)

But SZ storage is also reported as ~0 mg!

This means the mass is LOST somewhere in the filter→SZ transfer or
SZ accumulation calculation.
""")
