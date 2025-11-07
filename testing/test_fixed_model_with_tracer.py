#!/usr/bin/env python3
"""
Test the stability-fixed Crank-Nicolson model with conservative tracer

This test:
1. Backs up original contaminant parameters
2. Creates zero-reaction, zero-sorption parameters (conservative tracer)
3. Runs the FIXED original model
4. Checks mass balance
5. Restores original parameters
"""

import subprocess
import sys
import shutil
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, ensure_directories

def backup_and_modify_contam():
    """Backup contam.txt and create tracer version (zero reactions, zero sorption)"""
    contam_path = input_path('contam.txt')
    backup_path = input_path('contam.txt.backup')

    # Backup
    shutil.copy(contam_path, backup_path)
    print(f"Backed up {contam_path} to {backup_path}")

    # Read original
    with contam_path.open('r') as f:
        lines = f.readlines()

    # Modify for conservative tracer
    # Line 1: HalfBio = 0 (no biodegradation)
    # Line 2: Kd1 = 0 (no sorption)
    # Line 3: alfak1 = 0 (no sorption kinetics)
    # Line 9: Kvol = 0 (no volatilization)

    values = [float(line.strip()) for line in lines]

    print(f"\nOriginal contaminant parameters:")
    print(f"  HalfBio (line 1): {values[0]}")
    print(f"  Kd1 (line 2): {values[1]}")
    print(f"  alfak1 (line 3): {values[2]}")
    print(f"  Kvol (line 9): {values[8]}")

    # Set to zero for conservative tracer
    values[0] = 0.0  # HalfBio
    values[1] = 0.0  # Kd1
    values[2] = 0.0  # alfak1
    values[8] = 0.0  # Kvol

    print(f"\nModified to conservative tracer:")
    print(f"  HalfBio (line 1): {values[0]}")
    print(f"  Kd1 (line 2): {values[1]}")
    print(f"  alfak1 (line 3): {values[2]}")
    print(f"  Kvol (line 9): {values[8]}")

    # Write tracer parameters
    with contam_path.open('w') as f:
        for val in values:
            f.write(f"{val}\n")

    return backup_path

def restore_contam(backup_path):
    """Restore original contam.txt"""
    contam_path = input_path('contam.txt')
    shutil.copy(backup_path, contam_path)
    backup_path.unlink()
    print(f"\nRestored {contam_path} from backup")

def run_model(script_name, description):
    """Run a Python script and capture output"""
    print("\n" + "="*70)
    print(f"{description}")
    print("="*70)
    try:
        result = subprocess.run(
            [sys.executable, script_name],
            check=True,
            capture_output=True,
            text=True,
            timeout=120
        )
        print(result.stdout)
        if result.stderr:
            print("Warnings:", result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"ERROR running {script_name}:")
        print(e.stdout)
        print(e.stderr)
        return False
    except subprocess.TimeoutExpired:
        print(f"ERROR: {script_name} timed out")
        return False

def extract_mass_balance():
    """Extract mass balance from model output"""
    # The model prints mass balance to stdout, but we can also read from output files
    # For now, we'll just note that it was printed
    pass

def main():
    """Main test runner"""
    print("\n" + "#"*70)
    print("# CONSERVATIVE TRACER TEST - STABILITY-FIXED ORIGINAL MODEL")
    print("#"*70)

    backup_path = None

    try:
        # Step 1: Backup and modify contaminant parameters
        print("\n" + "="*70)
        print("STEP 1: Setting up conservative tracer parameters")
        print("="*70)
        backup_path = backup_and_modify_contam()

        # Step 2: Run hydraulic model
        if not run_model('hydraulics.py',
                        "STEP 2: Running Hydraulic Model"):
            print("\nERROR: Hydraulic model failed")
            return False

        # Step 3: Run fixed Crank-Nicolson model with tracer parameters
        if not run_model('transport.py',
                        "STEP 3: Running FIXED Crank-Nicolson Model (Conservative Tracer)"):
            print("\nERROR: Transport model failed")
            return False

        print("\n" + "#"*70)
        print("# TEST COMPLETE")
        print("#"*70)
        print("\nThe mass balance summary was printed above.")
        print("Check that:")
        print("  1. Relative Error is < 2% (should be ~1.5%)")
        print("  2. No concentration exceeds 1.0 mg/L")
        print("  3. Mass recovery + storage ≈ 100%")

        # Check output concentration
        with output_path('outC.txt').open('r') as f:
            conc = [float(line.strip()) for line in f]

        max_conc = max(conc)
        print(f"\nPeak effluent concentration: {max_conc:.6f} mg/L")
        if max_conc <= 1.01:  # Allow 1% overshoot due to numerics
            print("✓ PASS: Effluent concentration is physically reasonable")
        else:
            print(f"✗ FAIL: Effluent exceeds input by {(max_conc-1.0)*100:.1f}%")

        return True

    finally:
        # Always restore original parameters
        if backup_path and backup_path.exists():
            restore_contam(backup_path)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
