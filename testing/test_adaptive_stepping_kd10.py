"""
Test adaptive time stepping at Kd=10 to see if it's triggered and if it helps.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from project_paths import input_path

print("=== Testing Adaptive Time Stepping at Kd=10 ===\n")

# Backup and modify contam.txt
contam_path = input_path('contam.txt')
backup_path = input_path('contam.txt.test_backup')

with contam_path.open('r') as f:
    lines = f.readlines()

with backup_path.open('w') as f:
    f.writelines(lines)

# Set Kd=10
values = [float(line.strip()) for line in lines]
values[1] = 10.0

with contam_path.open('w') as f:
    for val in values:
        f.write(f"{val}\n")

print("Running transport model with Kd = 10.0 L/kg\n")
print("-" * 70)

# Run transport
result = subprocess.run(
    ['python3', 'transport.py'],
    cwd='/home/user/Updated',
    capture_output=True,
    text=True
)

print(result.stdout)

# Restore
with backup_path.open('r') as f:
    lines = f.readlines()
with contam_path.open('w') as f:
    f.writelines(lines)

print("\n" + "=" * 70)
print("Analysis:")
print("=" * 70)
if "Adaptive time stepping" in result.stdout:
    print("✓ Adaptive time stepping was TRIGGERED")
    # Extract the info
    for line in result.stdout.split('\n'):
        if "Adaptive time stepping" in line:
            print(f"  {line}")
else:
    print("✗ Adaptive time stepping was NOT triggered")
    print("  (R_max might be below threshold of 3.0)")

# Extract error
if "Relative Error:" in result.stdout:
    for line in result.stdout.split('\n'):
        if 'Relative Error:' in line:
            error = line.split(':')[1].strip()
            print(f"\nMass Balance Error: {error}")

print("\nExpected: R_max ≈ 9.27 at Kd=10, should use ~4 sub-steps")
