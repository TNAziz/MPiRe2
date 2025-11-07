"""
Detailed diagnostic for remaining mass balance error at high Kd.
Run transport model and examine all mass components.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from project_paths import input_path, output_path

# Test with Kd=10
print("=== High Kd Mass Balance Diagnostic ===\n")
print("Setting Kd = 10 L/kg...")

# Backup and modify contam.txt
backup_path = input_path('contam.txt.diagnostic_backup')
contam_path = input_path('contam.txt')

# Read current contam.txt
with contam_path.open('r') as f:
    lines = f.readlines()

# Backup
with backup_path.open('w') as f:
    f.writelines(lines)

# Modify line 2 (Kd1)
values = []
for line in lines:
    values.append(float(line.strip()))

values[1] = 10.0  # Set Kd1 = 10

# Write modified contam.txt
with contam_path.open('w') as f:
    for val in values:
        f.write(f"{val}\n")

print("Running transport model...\n")

# Run transport
result = subprocess.run(
    ['python3', 'transport.py'],
    cwd='/home/user/Updated',
    capture_output=True,
    text=True
)

print(result.stdout)

if "Mass Balance Error:" in result.stdout:
    # Parse the output
    lines = result.stdout.split('\n')

    mass_in = None
    mass_out = None
    mass_stored = None
    mass_reacted = None
    mass_biodegraded = None
    mass_volatilized = None
    mass_error = None
    rel_error = None

    for line in lines:
        if 'Total Mass In:' in line:
            mass_in = float(line.split(':')[1].strip().split()[0])
        elif 'Total Mass Out:' in line:
            mass_out = float(line.split(':')[1].strip().split()[0])
        elif 'Final Mass Stored:' in line:
            mass_stored = float(line.split(':')[1].strip().split()[0])
        elif 'Mass Removal (Total):' in line:
            mass_reacted = float(line.split(':')[1].strip().split()[0])
        elif '- Biodegraded:' in line:
            mass_biodegraded = float(line.split(':')[1].strip().split()[0])
        elif '- Volatilized:' in line:
            mass_volatilized = float(line.split(':')[1].strip().split()[0])
        elif 'Mass Balance Error:' in line:
            mass_error = float(line.split(':')[1].strip().split()[0])
        elif 'Relative Error:' in line:
            rel_error = float(line.split(':')[1].strip().split()[0])

    print(f"\n{'='*60}")
    print("DETAILED MASS BALANCE ANALYSIS")
    print(f"{'='*60}\n")

    print(f"Inputs:")
    print(f"  Mass In:        {mass_in:10.2f} mg\n")

    print(f"Outputs:")
    print(f"  Mass Out:       {mass_out:10.2f} mg")
    print(f"  Mass Stored:    {mass_stored:10.2f} mg")
    print(f"  Mass Reacted:   {mass_reacted:10.2f} mg")
    print(f"    - Biodegraded: {mass_biodegraded:10.2f} mg")
    print(f"    - Volatilized: {mass_volatilized:10.2f} mg")
    print(f"  --------------")
    print(f"  Total Accounted: {mass_out + mass_stored + mass_reacted:10.2f} mg\n")

    print(f"Mass Balance:")
    print(f"  Error:          {mass_error:10.2f} mg")
    print(f"  Relative Error: {rel_error:10.4f} %\n")

    # Calculate ratios
    pct_out = 100 * mass_out / mass_in
    pct_stored = 100 * mass_stored / mass_in
    pct_reacted = 100 * mass_reacted / mass_in

    print(f"Distribution:")
    print(f"  Out:     {pct_out:6.2f}%")
    print(f"  Stored:  {pct_stored:6.2f}%")
    print(f"  Reacted: {pct_reacted:6.2f}%")
    print(f"  Error:   {rel_error:6.2f}%\n")

    print(f"{'='*60}")
    print("OBSERVATIONS")
    print(f"{'='*60}\n")

    print(f"With Kd=10, high sorption occurs:")
    print(f"  - Large fraction of mass is stored on soil")
    print(f"  - Stored mass = {pct_stored:.2f}% of input")
    print(f"\nThe -{rel_error:.1f}% error suggests slight over-counting.")
    print(f"Possible causes:")
    print(f"  1. Initial sorbed mass not properly accounted for")
    print(f"  2. Kinetic sorption reaching near-equilibrium (numerical issue)")
    print(f"  3. Submerged zone still has hybrid sorption formulation")
    print(f"  4. Numerical accumulation error over many timesteps")

# Restore original contam.txt
with backup_path.open('r') as f:
    lines = f.readlines()
with contam_path.open('w') as f:
    f.writelines(lines)

backup_path.unlink()
print(f"\n✓ Restored original parameters")
