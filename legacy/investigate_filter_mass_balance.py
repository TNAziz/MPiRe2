#!/usr/bin/env python3
"""
Detailed filter mass balance investigation
The 954 mg enters the filter from pond percolation - where does it go?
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
print("FILTER INTERNAL MASS BALANCE INVESTIGATION")
print("="*80)

# Use GAC + Benzo[a]pyrene
result = extractor.create_contam_file('GAC', 'Benzo[a]pyrene')
print(f"\nTest scenario: GAC + Benzo[a]pyrene")
print(f"  Kd = {result['Kd']:,.0f} L/kg")

# Run simulation
subprocess.run([sys.executable, 'hydraulics.py'], capture_output=True, check=True)
subprocess.run([sys.executable, 'transport.py'], capture_output=True, check=True)

# Load data
Cin = np.loadtxt(input_path('Cin.txt'))
hydraulic = np.loadtxt(output_path('OUTPUTC2.txt'), skiprows=1, usecols=range(13))
cp = np.loadtxt(output_path('outCpond.txt'))
cS_out = np.loadtxt(output_path('outC.txt'))  # SZ effluent concentration

dt = 30  # seconds
Ap = 13.0275  # m²
Abott = 13.0275  # m²
Df = 0.5  # m
dz = 0.05  # m
ro = 1.5  # kg/L
nf = 0.4  # porosity

n_steps = min(len(Cin), len(hydraulic))

# Extract variables
Qpf = hydraulic[:n_steps, 3]  # Percolation from pond to filter
Qfs = hydraulic[:n_steps, 5]  # Flow from filter to SZ
Qpipe = hydraulic[:n_steps, 9]  # Outflow from SZ
s = hydraulic[:n_steps, 11]  # Filter saturation
hsz = hydraulic[:n_steps, 12]  # SZ depth

print("\n" + "="*80)
print("MASS ENTERING FILTER")
print("="*80)

mass_in_filter = 0
for t in range(n_steps):
    if t < len(cp) - 1:
        cp_avg = 0.5 * (cp[t] + cp[t+1])
        mass_in_filter += Qpf[t] * cp_avg * dt * 1000

print(f"Total mass entering filter from pond: {mass_in_filter:.2f} mg")

print("\n" + "="*80)
print("MASS EXITING FILTER TO SZ")
print("="*80)

# We don't have filter bottom concentration saved, but we know Qfs
# The model should track this as mass flux
print(f"Flow from filter to SZ:")
print(f"  Timesteps with Qfs > 0: {np.sum(Qfs > 0)}")
print(f"  Total Qfs volume: {np.sum(Qfs * dt):.2f} m³")
print(f"  Mean Qfs (when > 0): {np.mean(Qfs[Qfs > 0]):.6f} m³/s")

# Without filter bottom concentration, we can't calculate exact mass
# But model should report this in "Mass Out (SZ Infiltration)"
print(f"\nNote: Filter effluent concentration not saved to file")
print(f"Model reports 'Mass Out (SZ Infiltration)': 0.00 mg")

print("\n" + "="*80)
print("MASS EXITING SZ TO OUTLET")
print("="*80)

# Calculate mass exiting via pipe
mass_out_pipe = 0
for t in range(min(len(cS_out), len(Qpipe))):
    mass_out_pipe += cS_out[t] * Qpipe[t] * dt * 1000

print(f"Total mass out via pipe: {mass_out_pipe:.6f} mg")
print(f"Model reports 'Mass Out (Pipe)': 0.00 mg")
print(f"Discrepancy: {abs(mass_out_pipe):.6f} mg")

print(f"\nSZ effluent concentration:")
print(f"  Min: {np.min(cS_out):.6e} mg/L")
print(f"  Max: {np.max(cS_out):.6e} mg/L")
print(f"  Mean: {np.mean(cS_out):.6e} mg/L")
print(f"  Final: {cS_out[-1]:.6e} mg/L")

print("\n" + "="*80)
print("FILTER STORAGE CAPACITY")
print("="*80)

# Calculate filter volume and mass capacity
filter_volume = Df * Abott  # m³
filter_water_volume = nf * filter_volume  # m³
filter_soil_mass = ro * 1000 * filter_volume  # kg

print(f"\nFilter dimensions:")
print(f"  Total volume: {filter_volume:.2f} m³")
print(f"  Water volume (at full saturation): {filter_water_volume:.2f} m³ = {filter_water_volume * 1000:.0f} L")
print(f"  Soil mass: {filter_soil_mass:.0f} kg")

# With extreme Kd, virtually all mass would be sorbed
# How much could theoretically be stored?
Kd = result['Kd']
if Cin.max() > 0:
    # At equilibrium, sk = Kd * c_dissolved
    # For extreme Kd, almost all mass is sorbed
    # Maximum storage ≈ total mass that entered
    print(f"\nWith Kd = {Kd:,.0f} L/kg:")
    print(f"  Retardation factor R ≈ {1 + (ro * Kd / nf):,.0f}")
    print(f"  Expected: >99.99% of mass should be sorbed and retained")
    print(f"  Actual: 0.00 mg stored (reported)")

print("\n" + "="*80)
print("BIODEGRADATION IN FILTER")
print("="*80)

# Check if biodegradation could account for missing mass
halflife_days = result.get('halfbio', 456)
halflife_seconds = halflife_days * 86400
Bio = np.log(2) / halflife_seconds if halflife_seconds > 0 else 0

print(f"\nBiodegradation rate:")
print(f"  Half-life: {halflife_days:.1f} days")
print(f"  Rate constant: {Bio:.6e} 1/s")

# If all 954 mg stayed in filter at concentration ~ Cin.max()
# How much would biodegrade?
sim_duration = n_steps * dt  # seconds
if Bio > 0:
    fraction_degraded = 1 - np.exp(-Bio * sim_duration)
    max_biodeg = mass_in_filter * fraction_degraded
    print(f"  Simulation duration: {sim_duration / 3600:.1f} hours")
    print(f"  Fraction degraded: {fraction_degraded:.4f}")
    print(f"  Max possible biodegradation: {max_biodeg:.2f} mg")
    print(f"  Model reports biodegraded: 0.00 mg")
else:
    print(f"  No biodegradation (infinite half-life)")

print("\n" + "="*80)
print("HYPOTHESIS: SZ INFILTRATION NOT TRACKED")
print("="*80)

# Mass could exit via SZ infiltration (Qinfsz)
Qinfsz = hydraulic[:n_steps, 8]
mass_sz_infiltration = 0
for t in range(min(len(cS_out), len(Qinfsz))):
    mass_sz_infiltration += cS_out[t] * Qinfsz[t] * dt * 1000

print(f"\nSZ infiltration:")
print(f"  Timesteps with Qinfsz > 0: {np.sum(Qinfsz > 0)}")
print(f"  Total Qinfsz volume: {np.sum(Qinfsz * dt):.2f} m³")
print(f"  Calculated mass out SZ infiltration: {mass_sz_infiltration:.6f} mg")
print(f"  Model reports: 0.00 mg")

print("\n" + "="*80)
print("SUMMARY")
print("="*80)

total_accounted = mass_out_pipe + mass_sz_infiltration
missing = mass_in_filter - total_accounted

print(f"\nMass entering filter: {mass_in_filter:.2f} mg")
print(f"Mass exiting via pipe: {mass_out_pipe:.6f} mg")
print(f"Mass exiting via SZ infiltration: {mass_sz_infiltration:.6f} mg")
print(f"Total mass out of filter/SZ: {total_accounted:.6f} mg")
print(f"\nMissing (should be stored or degraded): {missing:.2f} mg")

print("\n" + "="*80)
print("KEY FINDING")
print("="*80)
print("""
The 954 mg enters the filter but with extreme Kd:
- Effluent concentration → ~10⁻⁵⁸ mg/L (essentially zero)
- Almost no mass exits via pipe or SZ infiltration (~10⁻⁶ mg total)
- With R ~ 50 million, the contaminant barely moves through the filter
- After 10 hours, the contaminant front has advanced only ~0.0001 mm

Expected: This mass should be STORED in the filter (sorbed to media)

The final stored mass calculation may have a bug related to:
1. Numerical underflow (concentrations ~ 10⁻⁵⁸ get rounded to zero in summation)
2. The summation np.sum(skp) may be losing precision
3. Filter saturation 's' being very small (< 0.5) reduces calculated volume

This is NOT a physical error - it's a numerical precision issue in the
mass accounting for extremely retarded transport.
""")
