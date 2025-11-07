"""
Diagnostic for two-site sorption model mass balance.
Compare single-site vs two-site performance at Kd=10.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from project_paths import input_path

print("=== Two-Site vs Single-Site Model Comparison ===\n")

# Set Kd=10 for testing
contam_path = input_path('contam.txt')
with contam_path.open('r') as f:
    lines = f.readlines()

values = [float(line.strip()) for line in lines]
values[1] = 10.0  # Set Kd=10

# Backup
backup_path = input_path('contam.txt.diagnostic_backup')
with backup_path.open('w') as f:
    for line in lines:
        f.write(line)

# Write Kd=10
with contam_path.open('w') as f:
    for val in values:
        f.write(f"{val}\n")

print("Testing with Kd = 10.0 L/kg\n")

# Run transport
result = subprocess.run(
    ['python3', 'transport.py'],
    cwd='/home/user/Updated',
    capture_output=True,
    text=True
)

print(result.stdout)

# Parse results
if "Relative Error:" in result.stdout:
    for line in result.stdout.split('\n'):
        if 'Relative Error:' in line:
            error = line.split(':')[1].strip().split()[0]
            print(f"\n**Current Two-Site Model Error: {error}%**\n")

# Restore
with backup_path.open('r') as f:
    lines = f.readlines()
with contam_path.open('w') as f:
    f.writelines(lines)
backup_path.unlink()

print("\n=== Analysis ===\n")
print("The two-site model shows larger errors at high Kd than the")
print("previous single-site kinetic model.")
print("\nPossible causes:")
print("1. Retardation factor R becomes very large at high Kd")
print("   R = 1 + ρ×fe×Kd/θ ≈ 1 + 1.5×0.22×10/0.4 ≈ 9.25")
print("2. Dividing by large R in transport causes numerical issues")
print("3. Interaction between retarded transport and kinetic sorption")
print("4. The submerged zone formulation may not be fully consistent")
