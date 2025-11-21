#!/usr/bin/env python3
"""
Run comprehensive pollutant test matrix for bioretention model

Tests pollutants spanning different sorption behaviors (low, medium, high Kd)
and different media properties to understand model performance across scenarios.

Usage:
    python run_pollutant_test_matrix.py
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import subprocess
import os
import shutil
from pathlib import Path
from project_paths import input_path, output_path, ensure_directories

# Test matrix: Select representative pollutants spanning Kd ranges
TEST_CASES = [
    # Low Kd (mobile pollutants)
    {
        'name': 'NO3_low_mobile',
        'pollutant': 'NO3',
        'Kd1': 0.5,
        'Kd2': 0.5,
        'HalfBio': 0.0,  # Conservative (no biodegradation)
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Nitrate - Very mobile, minimal sorption'
    },
    {
        'name': 'Atrazine_low',
        'pollutant': 'Atrazine',
        'Kd1': 3.0,
        'Kd2': 3.0,
        'HalfBio': 60.0,  # Moderate biodegradation
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Atrazine - Mobile herbicide'
    },
    {
        'name': 'Caffeine_low',
        'pollutant': 'Caffeine',
        'Kd1': 2.0,
        'Kd2': 2.0,
        'HalfBio': 5.0,  # Fast biodegradation
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Caffeine - Emerging contaminant, biodegradable'
    },

    # Medium Kd (moderate sorption)
    {
        'name': 'Zinc_medium',
        'pollutant': 'Zinc',
        'Kd1': 50.0,
        'Kd2': 50.0,
        'HalfBio': 0.0,  # No biodegradation (metal)
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Zinc - Moderate sorption metal'
    },
    {
        'name': 'Copper_medium',
        'pollutant': 'Copper',
        'Kd1': 200.0,
        'Kd2': 200.0,
        'HalfBio': 0.0,  # No biodegradation (metal)
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Copper - Moderate-high sorption metal'
    },
    {
        'name': 'Cadmium_medium',
        'pollutant': 'Cadmium',
        'Kd1': 80.0,
        'Kd2': 80.0,
        'HalfBio': 0.0,  # No biodegradation (metal)
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Cadmium - Medium sorption metal'
    },

    # High Kd (strongly sorbed)
    {
        'name': 'Lead_high',
        'pollutant': 'Lead',
        'Kd1': 800.0,
        'Kd2': 800.0,
        'HalfBio': 0.0,  # No biodegradation (metal)
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Lead - High sorption metal'
    },
    {
        'name': 'Pyrene_high',
        'pollutant': 'Pyrene',
        'Kd1': 500.0,
        'Kd2': 500.0,
        'HalfBio': 100.0,  # Slow biodegradation
        'Kvol': 0.0,
        'alfak1': 0.0001,  # Slower sorption kinetics
        'description': 'Pyrene - PAH with high sorption'
    },
    {
        'name': 'BaP_very_high',
        'pollutant': 'Benzo[a]pyrene',
        'Kd1': 2000.0,
        'Kd2': 2000.0,
        'HalfBio': 200.0,  # Very slow biodegradation
        'Kvol': 0.0,
        'alfak1': 0.0001,  # Slower sorption kinetics
        'description': 'Benzo[a]pyrene - Very high sorption PAH'
    },
]


def calculate_retardation_factor(Kd, porosity=0.4, bulk_density=1.5, fe=0.9):
    """Calculate retardation factor R = 1 + (ρ·fe·Kd)/n"""
    return 1 + (bulk_density * fe * Kd) / porosity


def prepare_contam_file(test_case):
    """Create contam.txt for specific test case"""
    contam_file = input_path('contam.txt')

    # Read current contam.txt to preserve structure
    with open(contam_file, 'r') as f:
        lines = f.readlines()

    # Update values
    contam_data = [
        test_case['HalfBio'],    # Line 1: HalfBio
        test_case['Kd1'],        # Line 2: Kd1
        test_case['alfak1'],     # Line 3: alfak1
        0.0,                     # Line 4: cBack
        0.0,                     # Line 5: skBack
        test_case['Kd2'],        # Line 6: Kd2
        test_case['alfak1'],     # Line 7: alfak2 (same as alfak1)
        test_case['Kvol'],       # Line 8: Kvol
        0.0,                     # Line 9: (additional parameter)
    ]

    # Write updated contam.txt
    with open(contam_file, 'w') as f:
        for value in contam_data:
            f.write(f"{value}\n")

    print(f"  Updated contam.txt with Kd={test_case['Kd1']}, HalfBio={test_case['HalfBio']} days")


def prepare_input_files(test_case):
    """Prepare input files for specific test case"""
    print(f"\nPreparing inputs for: {test_case['name']}")
    print(f"  Description: {test_case['description']}")

    # Run preparation script
    cmd = [
        'python3', 'prepare_1year_simulation.py',
        '--pollutant', test_case['pollutant'],
        '--output-suffix', f"_{test_case['name']}"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"  ERROR preparing inputs: {result.stderr}")
        return False

    print(f"  ✓ Input files prepared")

    # Update contam.txt
    prepare_contam_file(test_case)

    return True


def link_input_files(test_case):
    """Link test-specific input files to standard names"""
    suffix = f"_{test_case['name']}"

    files_to_link = [
        ('hydrograph_resampled', 'hydrograph_resampled.txt'),
        ('Cin', 'Cin.txt'),
        ('PET', 'PET.txt'),
    ]

    for base_name, target_name in files_to_link:
        source = input_path(f'{base_name}{suffix}.txt')
        target = input_path(target_name)

        # Remove existing link/file
        if target.exists():
            target.unlink()

        # Create symlink (or copy on Windows)
        try:
            target.symlink_to(source.name)
        except OSError:
            # Fallback to copy on Windows
            shutil.copy(source, target)


def run_hydraulics():
    """Run hydraulic model"""
    print("\n" + "="*60)
    print("RUNNING HYDRAULIC MODEL")
    print("="*60)

    result = subprocess.run(['python3', 'hydraulics.py'], capture_output=True, text=True)

    if result.returncode != 0:
        print("ERROR running hydraulics:")
        print(result.stderr)
        return False

    print(result.stdout)
    print("✓ Hydraulics completed successfully")
    return True


def run_transport(test_case):
    """Run transport model for specific test case"""
    print("\n" + "="*60)
    print(f"RUNNING TRANSPORT MODEL: {test_case['name']}")
    print("="*60)
    print(f"Pollutant: {test_case['pollutant']}")
    print(f"Kd = {test_case['Kd1']} L/kg")

    R = calculate_retardation_factor(test_case['Kd1'])
    print(f"Retardation Factor: R = {R:.1f}")
    print(f"Sorption fraction: {100*(R-1)/R:.1f}%")

    result = subprocess.run(['python3', 'transport.py'], capture_output=True, text=True)

    if result.returncode != 0:
        print("ERROR running transport:")
        print(result.stderr)
        return False

    # Print last 50 lines (includes mass balance)
    output_lines = result.stdout.split('\n')
    print('\n'.join(output_lines[-50:]))

    return True


def save_results(test_case):
    """Save results with test case name"""
    suffix = f"_{test_case['name']}"

    output_files = [
        'outC.txt',
        'outM.txt',
        'outCpond.txt',
        'OUTPUTC2.txt',
        'mass_balance_summary.csv',
        'mass_balance_detailed.txt'
    ]

    for filename in output_files:
        source = output_path(filename)
        if source.exists():
            # Preserve extension for CSV files
            if filename.endswith('.csv'):
                dest = output_path(filename.replace('.csv', f'{suffix}.csv'))
            else:
                dest = output_path(filename.replace('.txt', f'{suffix}.txt'))
            shutil.copy(source, dest)
            print(f"  Saved: {dest.name}")


def main():
    """Run complete test matrix"""
    ensure_directories()

    print("="*60)
    print("POLLUTANT TEST MATRIX")
    print("="*60)
    print(f"Total test cases: {len(TEST_CASES)}")
    print("\nTest matrix:")
    print(f"  Low Kd (mobile):       {len([t for t in TEST_CASES if t['Kd1'] < 10])} cases")
    print(f"  Medium Kd (moderate):  {len([t for t in TEST_CASES if 10 <= t['Kd1'] < 300])} cases")
    print(f"  High Kd (sorbed):      {len([t for t in TEST_CASES if t['Kd1'] >= 300])} cases")

    response = input("\nProceed with test matrix? (y/n): ")
    if response.lower() != 'y':
        print("Aborted.")
        return

    # Prepare all input files first
    print("\n" + "="*60)
    print("PHASE 1: PREPARING INPUT FILES")
    print("="*60)

    for test_case in TEST_CASES:
        success = prepare_input_files(test_case)
        if not success:
            print(f"Failed to prepare inputs for {test_case['name']}")
            return

    # Run hydraulics once (shared by all test cases)
    print("\n" + "="*60)
    print("PHASE 2: RUNNING HYDRAULICS (once, shared by all)")
    print("="*60)

    # Use first test case for hydraulics
    link_input_files(TEST_CASES[0])

    if not run_hydraulics():
        print("Hydraulics failed. Stopping.")
        return

    # Run transport for each test case
    print("\n" + "="*60)
    print(f"PHASE 3: RUNNING TRANSPORT FOR {len(TEST_CASES)} TEST CASES")
    print("="*60)

    results_summary = []

    for i, test_case in enumerate(TEST_CASES, 1):
        print(f"\n[{i}/{len(TEST_CASES)}] Test case: {test_case['name']}")

        # Link input files
        link_input_files(test_case)

        # Update contam.txt
        prepare_contam_file(test_case)

        # Run transport
        success = run_transport(test_case)

        if success:
            # Save results
            print("\nSaving results...")
            save_results(test_case)
            results_summary.append((test_case['name'], 'SUCCESS'))
        else:
            print(f"\n✗ Transport failed for {test_case['name']}")
            results_summary.append((test_case['name'], 'FAILED'))

    # Print summary
    print("\n" + "="*60)
    print("TEST MATRIX COMPLETE")
    print("="*60)
    print("\nResults Summary:")
    for name, status in results_summary:
        symbol = "✓" if status == "SUCCESS" else "✗"
        print(f"  {symbol} {name:30s} {status}")

    print("\n" + "="*60)
    print("Next steps:")
    print("  1. Review results in outputs/ directory")
    print("  2. Run: python analyze_test_matrix_results.py")
    print("  3. Compare pollutant performance across Kd ranges")
    print("="*60)


if __name__ == '__main__':
    main()
