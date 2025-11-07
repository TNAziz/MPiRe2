#!/usr/bin/env python3
"""
Test that volatilization mass is properly tracked in mass balance

Runs two tests:
1. Conservative tracer (Kvol=0, HalfBio=0) - baseline numerical error
2. Volatile-only tracer (Kvol=1e-7, HalfBio=0) - should have similar error
   If error is much larger in test 2, it means volatilization isn't tracked

Expected results after fix:
- Test 1: ~1.5% error (numerical baseline)
- Test 2: ~1.5% error (volatilization properly tracked)
"""

import sys
from pathlib import Path
import subprocess
import shutil
import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path

def backup_contam():
    """Backup original contaminant file"""
    contam_path = input_path('contam.txt')
    backup_path = input_path('contam.txt.voltest_backup')
    shutil.copy(contam_path, backup_path)
    print(f"✓ Backed up contam.txt")

def restore_contam():
    """Restore original contaminant file"""
    backup_path = input_path('contam.txt.voltest_backup')
    contam_path = input_path('contam.txt')
    if backup_path.exists():
        shutil.copy(backup_path, contam_path)
        print(f"✓ Restored original contam.txt")

def modify_contam(HalfBio, Kvol):
    """
    Modify contaminant parameters

    Args:
        HalfBio: Biodegradation half-life (hours), 0 = no degradation
        Kvol: Volatilization rate (m/s)
    """
    contam_path = input_path('contam.txt')

    # Read existing file
    with contam_path.open('r') as f:
        lines = [line.strip() for line in f.readlines()]

    # Modify parameters
    lines[0] = str(HalfBio)           # HalfBio
    lines[1] = '0.0'                  # Kd1 (no sorption)
    lines[2] = '0.0' if HalfBio == 0 else str(np.log(2) / HalfBio)  # alfak1
    lines[8] = str(Kvol)              # Kvol

    # Write modified file
    with contam_path.open('w') as f:
        for line in lines:
            f.write(line + '\n')

    print(f"  Modified: HalfBio={HalfBio}h, Kvol={Kvol:.2e} m/s")

def run_transport():
    """Run transport model and capture output"""
    cmd = ['python3', str(Path(__file__).parent.parent / 'transport.py')]
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"✗ Transport model failed:")
        print(result.stderr)
        return None

    return result.stdout

def parse_results(output):
    """Parse mass balance results from output"""
    results = {}

    lines = output.split('\n')
    for line in lines:
        if 'Total Mass In:' in line:
            results['mass_in'] = float(line.split(':')[1].strip().split()[0])
        elif 'Total Mass Out:' in line:
            results['mass_out'] = float(line.split(':')[1].strip().split()[0])
        elif 'Final Mass Stored:' in line:
            results['mass_stored'] = float(line.split(':')[1].strip().split()[0])
        elif 'Mass Removal (Total):' in line:
            results['mass_removed'] = float(line.split(':')[1].strip().split()[0])
        elif '- Biodegraded:' in line:
            results['biodegraded'] = float(line.split(':')[1].strip().split()[0])
        elif '- Volatilized:' in line:
            results['volatilized'] = float(line.split(':')[1].strip().split()[0])
        elif 'Mass Balance Error:' in line:
            results['error'] = float(line.split(':')[1].strip().split()[0])
        elif 'Relative Error:' in line:
            results['rel_error'] = float(line.split(':')[1].strip().split()[0])

    return results

def main():
    print("="*70)
    print("VOLATILIZATION TRACKING VALIDATION TEST")
    print("="*70)
    print("\nThis test verifies that volatilization mass is properly tracked")
    print("in the mass balance equation.\n")

    backup_contam()

    results = []

    # Test 1: Conservative tracer
    print("\n" + "="*70)
    print("TEST 1: CONSERVATIVE TRACER (Baseline)")
    print("="*70)
    print("Parameters: HalfBio=0h, Kvol=0 m/s")
    print("Expected: ~1.5% error (numerical baseline)")
    print()

    modify_contam(HalfBio=0.0, Kvol=0.0)
    output1 = run_transport()

    if output1:
        results1 = parse_results(output1)
        results.append(('Conservative', results1))
        print(f"\nResults:")
        print(f"  Mass In:         {results1.get('mass_in', 0):.2f} mg")
        print(f"  Mass Out:        {results1.get('mass_out', 0):.2f} mg")
        print(f"  Mass Stored:     {results1.get('mass_stored', 0):.2f} mg")
        print(f"  Mass Removed:    {results1.get('mass_removed', 0):.2f} mg")
        print(f"    - Biodegraded: {results1.get('biodegraded', 0):.2f} mg")
        print(f"    - Volatilized: {results1.get('volatilized', 0):.2f} mg")
        print(f"  Balance Error:   {results1.get('error', 0):.2f} mg ({results1.get('rel_error', 0):.4f}%)")

        if abs(results1.get('rel_error', 100)) < 2.0:
            print(f"  ✓ PASS: Error < 2%")
        else:
            print(f"  ✗ FAIL: Error >= 2%")

    # Test 2: Volatile-only tracer
    print("\n" + "="*70)
    print("TEST 2: VOLATILE-ONLY TRACER")
    print("="*70)
    print("Parameters: HalfBio=0h, Kvol=1e-7 m/s")
    print("Expected: ~1.5% error (if volatilization properly tracked)")
    print("If error >> 1.5%, volatilization is NOT being tracked")
    print()

    modify_contam(HalfBio=0.0, Kvol=1e-7)
    output2 = run_transport()

    if output2:
        results2 = parse_results(output2)
        results.append(('Volatile', results2))
        print(f"\nResults:")
        print(f"  Mass In:         {results2.get('mass_in', 0):.2f} mg")
        print(f"  Mass Out:        {results2.get('mass_out', 0):.2f} mg")
        print(f"  Mass Stored:     {results2.get('mass_stored', 0):.2f} mg")
        print(f"  Mass Removed:    {results2.get('mass_removed', 0):.2f} mg")
        print(f"    - Biodegraded: {results2.get('biodegraded', 0):.2f} mg")
        print(f"    - Volatilized: {results2.get('volatilized', 0):.2f} mg")
        print(f"  Balance Error:   {results2.get('error', 0):.2f} mg ({results2.get('rel_error', 0):.4f}%)")

        if abs(results2.get('rel_error', 100)) < 2.0:
            print(f"  ✓ PASS: Error < 2%")
        else:
            print(f"  ✗ FAIL: Error >= 2%")

    # Restore original parameters
    restore_contam()

    # Summary comparison
    print("\n" + "="*70)
    print("COMPARISON SUMMARY")
    print("="*70)

    if len(results) == 2:
        conservative_error = results[0][1].get('rel_error', 0)
        volatile_error = results[1][1].get('rel_error', 0)
        error_difference = abs(volatile_error - conservative_error)

        print(f"\n{'Test':<20} {'Error (%)':<15} {'Volatilized (mg)':<20} {'Status'}")
        print("-"*70)
        print(f"{'Conservative':<20} {conservative_error:<15.4f} {results[0][1].get('volatilized', 0):<20.2f} {'✓' if abs(conservative_error) < 2 else '✗'}")
        print(f"{'Volatile (Kvol=1e-7)':<20} {volatile_error:<15.4f} {results[1][1].get('volatilized', 0):<20.2f} {'✓' if abs(volatile_error) < 2 else '✗'}")

        print(f"\nError difference: {error_difference:.4f} percentage points")

        # Assessment
        print("\n" + "="*70)
        print("ASSESSMENT")
        print("="*70)

        if results[1][1].get('volatilized', 0) > 0:
            print(f"✓ Volatilization IS being tracked ({results[1][1].get('volatilized', 0):.2f} mg removed)")
        else:
            print(f"⚠ Volatilization NOT tracked (should be > 0 for Kvol=1e-7)")

        if error_difference < 1.0:
            print(f"✓ Error difference is small ({error_difference:.4f}%)")
            print(f"  This confirms volatilization is properly accounted for in mass balance")
        else:
            print(f"✗ Error difference is large ({error_difference:.4f}%)")
            print(f"  This suggests volatilization may not be fully tracked")

        if abs(conservative_error) < 2.0 and abs(volatile_error) < 2.0:
            print(f"\n✓✓ BOTH TESTS PASS")
            print(f"   Mass balance tracking is correct for both scenarios")
        elif abs(conservative_error) < 2.0 and abs(volatile_error) >= 2.0:
            print(f"\n✗✗ VOLATILE TEST FAILS")
            print(f"   Volatilization may not be properly tracked")
        else:
            print(f"\n⚠⚠ BASELINE ISSUE")
            print(f"   Conservative tracer has high error - check model")

    print("="*70)

if __name__ == '__main__':
    main()
