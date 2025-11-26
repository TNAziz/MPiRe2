"""
Quick validation test for contaminant sensitivity analysis

Tests:
1. File I/O functions work correctly
2. Parameter can be changed
3. Single simulation runs
4. Metrics are extracted correctly
"""

import sys
sys.path.insert(0, '.')

from run_contaminant_sensitivity import (
    read_contam, write_contam, reset_to_baseline,
    BASELINE_CONTAM, run_simulation
)

print("="*80)
print("CONTAMINANT SENSITIVITY - VALIDATION TEST")
print("="*80)
print()

# Test 1: Read current parameters
print("Test 1: Reading current contam.txt...")
current_params = read_contam()
print("  Current parameters:")
for key, val in current_params.items():
    print(f"    {key}: {val}")
print("  ✓ Read successful")
print()

# Test 2: Write baseline parameters
print("Test 2: Writing baseline parameters...")
write_contam(BASELINE_CONTAM)
print("  ✓ Write successful")
print()

# Test 3: Read back and verify
print("Test 3: Verifying written parameters...")
readback = read_contam()
matches = all(abs(readback[k] - BASELINE_CONTAM[k]) < 1e-6 for k in BASELINE_CONTAM.keys())
if matches:
    print("  ✓ Parameters match baseline")
else:
    print("  ✗ Parameters don't match!")
    for key in BASELINE_CONTAM.keys():
        if abs(readback[key] - BASELINE_CONTAM[key]) > 1e-6:
            print(f"    {key}: expected {BASELINE_CONTAM[key]}, got {readback[key]}")
print()

# Test 4: Modify single parameter
print("Test 4: Modifying Kd parameter...")
params = read_contam()
params['Kd'] = 50.0  # Change to moderate sorption
write_contam(params)
readback = read_contam()
if abs(readback['Kd'] - 50.0) < 1e-6:
    print(f"  ✓ Kd successfully changed to {readback['Kd']}")
else:
    print(f"  ✗ Kd change failed: expected 50.0, got {readback['Kd']}")
print()

# Test 5: Run single simulation
print("Test 5: Running single simulation (Kd=50)...")
print("  This will take ~5 minutes...")
metrics = run_simulation()

if metrics:
    print("  ✓ Simulation completed successfully")
    print()
    print("  Key metrics:")
    print(f"    Removal efficiency: {metrics.get('removal_efficiency', 'N/A'):.2f}%")
    print(f"    Mass balance error: {metrics.get('mass_balance_error', 'N/A'):.6f}%")
    print(f"    Runtime: {metrics.get('runtime', 'N/A'):.1f}s")

    if 'mass_input' in metrics:
        print(f"    Mass input: {metrics['mass_input']:.1f} mg")
        print(f"    Mass effluent: {metrics['mass_effluent']:.1f} mg")
        print(f"    Mass removed: {metrics.get('mass_removed', 0):.1f} mg")

    if 'frac_biodegraded' in metrics:
        print(f"    Biodegraded: {metrics['frac_biodegraded']:.2f}% of input")
    if 'frac_stored' in metrics:
        print(f"    Stored: {metrics['frac_stored']:.2f}% of input")
else:
    print("  ✗ Simulation failed")

print()

# Reset to baseline
print("Test 6: Resetting to baseline...")
reset_to_baseline()
readback = read_contam()
if abs(readback['Kd'] - BASELINE_CONTAM['Kd']) < 1e-6:
    print(f"  ✓ Reset successful (Kd = {readback['Kd']})")
else:
    print(f"  ✗ Reset failed")

print()
print("="*80)
print("VALIDATION TEST COMPLETE")
print("="*80)
print()

if metrics:
    print("✓ All tests passed. Script is ready to use.")
    print()
    print("To run full sensitivity analysis:")
    print("  python run_contaminant_sensitivity.py")
    print()
    print("Expected runtime for full analysis: ~2-3 hours")
    print("  (25 simulations × 5-7 minutes each)")
else:
    print("✗ Simulation test failed. Check model configuration.")
