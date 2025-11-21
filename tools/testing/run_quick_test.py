#!/usr/bin/env python3
"""
Quick 3-case test to validate mass balance output framework

Tests one representative from each Kd category:
- NO3 (low Kd, mobile)
- Copper (medium Kd, moderate sorption)
- Lead (high Kd, strong sorption)

Runtime: ~30-40 minutes
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import subprocess
import shutil
from pathlib import Path
from project_paths import input_path, output_path, ensure_directories

# Quick test cases - one from each category
QUICK_TEST_CASES = [
    # Low Kd (mobile)
    {
        'name': 'NO3_low_mobile',
        'pollutant': 'NO3',
        'Kd1': 0.5,
        'Kd2': 0.5,
        'HalfBio': 0.0,
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Nitrate - Very mobile, minimal sorption'
    },

    # Medium Kd (moderate sorption)
    {
        'name': 'Copper_medium',
        'pollutant': 'Copper',
        'Kd1': 200.0,
        'Kd2': 200.0,
        'HalfBio': 0.0,
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Copper - Moderate-high sorption metal'
    },

    # High Kd (strong sorption)
    {
        'name': 'Lead_high',
        'pollutant': 'Lead',
        'Kd1': 800.0,
        'Kd2': 800.0,
        'HalfBio': 0.0,
        'Kvol': 0.0,
        'alfak1': 0.001,
        'description': 'Lead - High sorption metal'
    },
]


def calculate_retardation_factor(Kd, porosity=0.4, bulk_density=1.5, fe=0.9):
    """Calculate retardation factor R = 1 + (ρ·fe·Kd)/n"""
    return 1 + (bulk_density * fe * Kd) / porosity


def prepare_contam_file(test_case):
    """Create contam.txt for specific test case"""
    contam_file = input_path('contam.txt')

    contam_data = [
        test_case['HalfBio'],
        test_case['Kd1'],
        test_case['alfak1'],
        0.0,  # cBack
        0.0,  # skBack
        test_case['Kd2'],
        test_case['alfak1'],
        test_case['Kvol'],
        0.0,
    ]

    with open(contam_file, 'w') as f:
        for value in contam_data:
            f.write(f"{value}\n")

    print(f"  Updated contam.txt: Kd={test_case['Kd1']}, HalfBio={test_case['HalfBio']} days")


def prepare_input_files(test_case):
    """Prepare input files for specific test case"""
    print(f"\n{'='*80}")
    print(f"Preparing: {test_case['name']}")
    print(f"{'='*80}")
    print(f"Pollutant: {test_case['pollutant']}")
    print(f"Description: {test_case['description']}")
    print(f"Kd = {test_case['Kd1']} L/kg")

    R = calculate_retardation_factor(test_case['Kd1'])
    print(f"Retardation Factor: R = {R:.1f}")
    print(f"Sorption fraction: {100*(R-1)/R:.1f}%")

    # Run preparation script
    cmd = [
        'python3', 'prepare_1year_simulation.py',
        '--pollutant', test_case['pollutant'],
        '--output-suffix', f"_{test_case['name']}",
        '--yes'  # Auto-confirm prompts
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"ERROR preparing inputs: {result.stderr}")
        return False

    print("✓ Input files prepared")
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

        if target.exists():
            target.unlink()

        try:
            target.symlink_to(source.name)
        except OSError:
            shutil.copy(source, target)


def run_hydraulics():
    """Run hydraulic model"""
    print("\n" + "="*80)
    print("RUNNING HYDRAULIC MODEL")
    print("="*80)

    result = subprocess.run(['python3', 'hydraulics.py'], capture_output=True, text=True)

    if result.returncode != 0:
        print("ERROR running hydraulics:")
        print(result.stderr)
        return False

    print("✓ Hydraulics completed")
    return True


def run_transport(test_case):
    """Run transport model"""
    print("\n" + "="*80)
    print(f"RUNNING TRANSPORT: {test_case['name']}")
    print("="*80)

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

    print("\nSaving results...")
    for filename in output_files:
        source = output_path(filename)
        if source.exists():
            if filename.endswith('.csv'):
                dest = output_path(filename.replace('.csv', f'{suffix}.csv'))
            else:
                dest = output_path(filename.replace('.txt', f'{suffix}.txt'))
            shutil.copy(source, dest)
            print(f"  ✓ {dest.name}")


def main():
    """Run quick 3-case test"""
    import sys

    ensure_directories()

    print("="*80)
    print("QUICK 3-CASE TEST")
    print("="*80)
    print(f"\nTest cases:")
    for i, tc in enumerate(QUICK_TEST_CASES, 1):
        print(f"  {i}. {tc['name']:<20} Kd={tc['Kd1']:>6.1f} L/kg  ({tc['description']})")

    print(f"\nThis will:")
    print(f"  - Prepare input files for 3 pollutants")
    print(f"  - Run hydraulics once (shared)")
    print(f"  - Run transport 3 times")
    print(f"  - Generate mass balance outputs")
    print(f"  - Estimated time: 30-40 minutes")

    # Check for --yes flag
    if '--yes' in sys.argv or '-y' in sys.argv:
        print("\nAuto-confirmed with --yes flag")
    else:
        response = input("\nProceed? (y/n): ")
        if response.lower() != 'y':
            print("Aborted.")
            return

    # Phase 1: Prepare inputs
    print("\n" + "="*80)
    print("PHASE 1: PREPARING INPUT FILES")
    print("="*80)

    for test_case in QUICK_TEST_CASES:
        success = prepare_input_files(test_case)
        if not success:
            print(f"Failed to prepare {test_case['name']}")
            return

    # Phase 2: Run hydraulics (once)
    print("\n" + "="*80)
    print("PHASE 2: RUNNING HYDRAULICS")
    print("="*80)

    link_input_files(QUICK_TEST_CASES[0])
    if not run_hydraulics():
        print("Hydraulics failed.")
        return

    # Save hydraulics output
    print("\nSaving hydraulic results...")
    hydraulics_output = output_path('OUTPUTC2.txt')
    if hydraulics_output.exists():
        dest = output_path('OUTPUTC2_quick_test.txt')
        shutil.copy(hydraulics_output, dest)
        print(f"  ✓ {dest.name}")

    # Phase 3: Run transport for each case
    print("\n" + "="*80)
    print("PHASE 3: RUNNING TRANSPORT (3 cases)")
    print("="*80)

    results_summary = []

    for i, test_case in enumerate(QUICK_TEST_CASES, 1):
        print(f"\n[{i}/3] {test_case['name']}")

        link_input_files(test_case)
        prepare_contam_file(test_case)

        success = run_transport(test_case)

        if success:
            save_results(test_case)
            results_summary.append((test_case['name'], 'SUCCESS'))
        else:
            print(f"\n✗ Transport failed")
            results_summary.append((test_case['name'], 'FAILED'))

    # Summary
    print("\n" + "="*80)
    print("QUICK TEST COMPLETE")
    print("="*80)
    print("\nResults:")
    for name, status in results_summary:
        symbol = "✓" if status == "SUCCESS" else "✗"
        print(f"  {symbol} {name}")

    print("\n" + "="*80)
    print("Next steps:")
    print("  python analyze_test_matrix_results.py")
    print("="*80)


if __name__ == '__main__':
    main()
