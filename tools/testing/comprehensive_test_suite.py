#!/usr/bin/env python3
"""
Comprehensive Test Suite for MPiRe2 Model Quality Assurance

Runs 10 tests covering all major model processes:
1. Hydraulic Only - Pure water balance
2. Conservative Tracer - Kd=0, no sorption
3. Light Sorption - Kd=0.5, kinetic model
4. High Sorption - Kd=800, equilibrium model
5. Biodegradation - halfbio=54 days
6. Volatilization - Kvol=0.02
7. Combined Processes - All fate processes
8. Regression Reference - Copper with known results
9. Extreme Parameters - Kd=13M, numerical stability
10. Pulse Response - (uses standard input for now)

Runtime: ~15-30 minutes for 1-year simulation at dt=100s
"""
import sys
from pathlib import Path
import time
import json
import shutil

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from project_paths import input_path, output_path, ensure_directories

# Test Suite Definition
TEST_SUITE = [
    # Test 1: Hydraulic Only (no transport needed)
    {
        'id': 1,
        'name': 'hydraulic_only',
        'description': 'Pure water balance test',
        'run_transport': False,
        'expected': {
            'overflow_fraction': (0.01, 0.05),  # 1-5%
        }
    },

    # Test 2: Conservative Tracer (Kd=0)
    {
        'id': 2,
        'name': 'conservative_tracer',
        'description': 'Advection-dispersion only, no sorption',
        'run_transport': True,
        'Kd': 0.0,
        'halfbio': 1e10,
        'Kvol': 0.0,
        'alfak': 0.001,  # Small value to avoid division by zero
        'expected': {
            'removal_efficiency': (0, 10),  # 0-10% (minimal removal)
            'mass_balance_error': (0, 1.0),  # <1%
        }
    },

    # Test 3: Light Sorption (Kd=0.5, kinetic)
    {
        'id': 3,
        'name': 'light_sorption',
        'description': 'Lightly sorptive - kinetic model (R<10)',
        'run_transport': True,
        'Kd': 0.5,
        'halfbio': 1e10,
        'Kvol': 0.0,
        'alfak': 0.001,
        'expected': {
            'removal_efficiency': (1, 15),  # 1-15%
            'mass_balance_error': (0, 0.1),
        }
    },

    # Test 4: High Sorption (Kd=800, equilibrium)
    {
        'id': 4,
        'name': 'high_sorption',
        'description': 'Highly sorptive - equilibrium model (R>10)',
        'run_transport': True,
        'Kd': 800.0,
        'halfbio': 1e10,
        'Kvol': 0.0,
        'alfak': 0.001,
        'expected': {
            'removal_efficiency': (80, 95),  # ~88% at dt=100s
            'mass_balance_error': (0, 0.1),
        }
    },

    # Test 5: Biodegradation
    {
        'id': 5,
        'name': 'biodegradation',
        'description': 'Biodegradable compound (halfbio=54 days)',
        'run_transport': True,
        'Kd': 6.7,
        'halfbio': 54.0,
        'Kvol': 0.0,
        'alfak': 0.001,
        'expected': {
            'removal_efficiency': (1, 15),  # Low at dt=100s (sorption-limited)
            'mass_balance_error': (0, 0.1),
        }
    },

    # Test 6: Volatilization
    {
        'id': 6,
        'name': 'volatilization',
        'description': 'Volatile compound (Kvol=0.02)',
        'run_transport': True,
        'Kd': 5.0,
        'halfbio': 1e10,
        'Kvol': 0.02,
        'alfak': 0.001,
        'expected': {
            'removal_efficiency': (0, 10),  # Low at dt=100s
            'mass_balance_error': (0, 0.5),
        }
    },

    # Test 7: Combined Processes
    {
        'id': 7,
        'name': 'combined_processes',
        'description': 'All fate processes active',
        'run_transport': True,
        'Kd': 1000.0,
        'halfbio': 100.0,
        'Kvol': 0.001,
        'alfak': 0.001,
        'expected': {
            'removal_efficiency': (85, 100),
            'mass_balance_error': (0, 0.5),
        }
    },

    # Test 8: Regression Reference (Copper)
    {
        'id': 8,
        'name': 'regression_copper',
        'description': 'Reference case - Copper (Kd=200)',
        'run_transport': True,
        'Kd': 200.0,
        'halfbio': 1e10,
        'Kvol': 0.0,
        'alfak': 1.16667e-06,
        'expected': {
            'removal_efficiency': (80, 95),  # ~86% at dt=100s
            'mass_balance_error': (0, 0.01),
        }
    },

    # Test 9: Extreme Parameters
    {
        'id': 9,
        'name': 'extreme_kd',
        'description': 'Extremely high Kd (13M) - numerical stability',
        'run_transport': True,
        'Kd': 13270000.0,
        'halfbio': 1e10,
        'Kvol': 0.0,
        'alfak': 0.001,
        'expected': {
            'removal_efficiency': (80, 95),  # ~88% at dt=100s (plateau)
            'mass_balance_error': (-0.01, 1.0),  # Allow tiny negative from rounding
        }
    },

    # Test 10: Moderate Kd (Zinc-like)
    {
        'id': 10,
        'name': 'moderate_sorption',
        'description': 'Moderate sorption (Kd=50)',
        'run_transport': True,
        'Kd': 50.0,
        'halfbio': 1e10,
        'Kvol': 0.0,
        'alfak': 0.001,
        'expected': {
            'removal_efficiency': (50, 95),
            'mass_balance_error': (0, 0.1),
        }
    },
]


def prepare_contam_file(test):
    """Create contam.txt for specific test"""
    if not test.get('run_transport', True):
        return

    Kd = test.get('Kd', 0.0)
    halfbio = test.get('halfbio', 1e10)
    Kvol = test.get('Kvol', 0.0)
    alfak = test.get('alfak', 0.001)

    contam_data = [
        halfbio,  # HalfBio (days)
        Kd,       # Kd1 (L/kg)
        alfak,    # alfak1
        0.0,      # cBack
        0.0,      # skBack
        Kd,       # Kd2
        alfak,    # alfak2
        Kvol,     # Kvol
        0.0,      # extra
    ]

    contam_file = input_path('contam.txt')
    with open(contam_file, 'w') as f:
        for value in contam_data:
            f.write(f"{value}\n")


def run_hydraulics():
    """Run hydraulic model"""
    import subprocess
    import os

    # Change to core directory
    core_dir = _root / 'core'

    result = subprocess.run(
        [sys.executable, 'hydraulics.py'],
        capture_output=True, text=True,
        cwd=str(core_dir)
    )

    return result.returncode == 0, result.stdout, result.stderr


def run_transport():
    """Run transport model"""
    import subprocess

    core_dir = _root / 'core'

    result = subprocess.run(
        [sys.executable, 'transport.py'],
        capture_output=True, text=True,
        cwd=str(core_dir)
    )

    return result.returncode == 0, result.stdout, result.stderr


def parse_mass_balance_results():
    """Parse mass balance results from CSV"""
    csv_file = output_path('mass_balance_summary.csv')

    if not csv_file.exists():
        return None

    results = {}
    with open(csv_file, 'r') as f:
        lines = f.readlines()
        if len(lines) >= 2:
            # CSV format: header line, then values line
            headers = lines[0].strip().split(',')
            values = lines[1].strip().split(',')
            for key, val in zip(headers, values):
                try:
                    results[key.strip()] = float(val.strip())
                except ValueError:
                    results[key.strip()] = val.strip()

    return results


def check_expected(results, expected):
    """Check if results meet expected criteria"""
    passed = True
    messages = []

    if results is None:
        return False, ["No results to check"]

    for metric, (min_val, max_val) in expected.items():
        # Map metric names to CSV keys
        key_map = {
            'removal_efficiency': 'removal_efficiency_percent',
            'mass_balance_error': 'mass_balance_error_closure_percent',
            'overflow_fraction': 'overflow_fraction',
        }

        csv_key = key_map.get(metric, metric)

        if csv_key in results:
            value = results[csv_key]
            if min_val <= value <= max_val:
                messages.append(f"  [PASS] {metric}: {value:.4f} (expected {min_val}-{max_val})")
            else:
                messages.append(f"  [FAIL] {metric}: {value:.4f} (expected {min_val}-{max_val})")
                passed = False
        else:
            messages.append(f"  [WARN] {metric}: not found in results")

    return passed, messages


def run_test(test, hydraulics_done=False):
    """Run a single test"""
    test_id = test['id']
    name = test['name']
    description = test['description']

    print(f"\n{'='*70}")
    print(f"[{test_id}/10] {name}")
    print(f"{'='*70}")
    print(f"Description: {description}")

    start_time = time.time()

    # Prepare contaminant parameters
    if test.get('run_transport', True):
        print(f"Parameters: Kd={test.get('Kd', 0)}, halfbio={test.get('halfbio', 1e10)}, Kvol={test.get('Kvol', 0)}")
        prepare_contam_file(test)

    # Run hydraulics if not already done
    if not hydraulics_done:
        print("\nRunning hydraulics...")
        success, stdout, stderr = run_hydraulics()
        if not success:
            print(f"  [FAIL] Hydraulics failed: {stderr[:200]}")
            return {'name': name, 'status': 'FAIL', 'error': 'Hydraulics failed'}
        print("  Hydraulics completed")

    # Run transport if needed
    if test.get('run_transport', True):
        print("Running transport...")
        success, stdout, stderr = run_transport()
        if not success:
            print(f"  [FAIL] Transport failed: {stderr[:500]}")
            return {'name': name, 'status': 'FAIL', 'error': 'Transport failed'}
        print("  Transport completed")

    # Parse results
    results = parse_mass_balance_results()

    # Check expected values
    expected = test.get('expected', {})
    passed, messages = check_expected(results, expected)

    for msg in messages:
        print(msg)

    elapsed = time.time() - start_time

    # Save results with test name
    if results:
        results_file = output_path(f'test_{name}_results.json')
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)

    status = 'PASS' if passed else 'FAIL'
    print(f"\nStatus: {status} ({elapsed:.1f}s)")

    return {
        'name': name,
        'status': status,
        'elapsed': elapsed,
        'results': results
    }


def main():
    """Run comprehensive test suite"""
    print("="*70)
    print("COMPREHENSIVE MODEL TEST SUITE")
    print("MPiRe2 Bioretention Cell Model")
    print("="*70)

    ensure_directories()

    # Check current configuration
    geom_file = input_path('geom.txt')
    with open(geom_file, 'r') as f:
        geom_lines = f.readlines()

    dt = float(geom_lines[3].strip())
    area = float(geom_lines[0].strip())

    print(f"\nConfiguration:")
    print(f"  Cell area: {area} m²")
    print(f"  Time step: {dt} seconds")
    print(f"  Number of tests: {len(TEST_SUITE)}")

    # Count input data rows
    hydro_file = input_path('hydrograph_resampled.txt')
    with open(hydro_file, 'r') as f:
        num_rows = sum(1 for _ in f)

    sim_days = num_rows * dt / 86400
    print(f"  Simulation duration: {sim_days:.1f} days ({sim_days/365:.2f} years)")
    print(f"  Data rows: {num_rows:,}")

    # Auto-confirm for batch runs
    if '--yes' not in sys.argv and '-y' not in sys.argv:
        response = input("\nProceed with tests? (y/n): ")
        if response.lower() != 'y':
            print("Aborted.")
            return

    # Run tests
    suite_start = time.time()
    test_results = []

    # Run hydraulics once (shared across tests)
    print("\n" + "="*70)
    print("PHASE 1: HYDRAULICS (shared)")
    print("="*70)

    success, stdout, stderr = run_hydraulics()
    if not success:
        print(f"FATAL: Hydraulics failed!")
        print(stderr)
        return
    print("Hydraulics completed successfully")

    # Run each test
    print("\n" + "="*70)
    print("PHASE 2: TRANSPORT TESTS")
    print("="*70)

    for test in TEST_SUITE:
        result = run_test(test, hydraulics_done=True)
        test_results.append(result)

    # Summary
    suite_elapsed = time.time() - suite_start

    print("\n" + "="*70)
    print("TEST SUITE SUMMARY")
    print("="*70)

    passed = sum(1 for r in test_results if r['status'] == 'PASS')
    failed = sum(1 for r in test_results if r['status'] == 'FAIL')

    print(f"\nTotal tests: {len(test_results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Runtime: {suite_elapsed/60:.1f} minutes")

    print("\nResults by test:")
    for r in test_results:
        symbol = "[PASS]" if r['status'] == 'PASS' else "[FAIL]"
        elapsed = r.get('elapsed', 0)
        print(f"  {symbol} {r['name']:<25} ({elapsed:.1f}s)")

    # Save summary
    summary = {
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'configuration': {
            'cell_area_m2': area,
            'dt_seconds': dt,
            'simulation_days': sim_days,
        },
        'summary': {
            'total': len(test_results),
            'passed': passed,
            'failed': failed,
            'runtime_minutes': suite_elapsed / 60,
        },
        'tests': test_results
    }

    summary_file = output_path('test_suite_results.json')
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"\nResults saved to: {summary_file}")

    if failed == 0:
        print("\n" + "="*70)
        print("ALL TESTS PASSED")
        print("="*70)
        sys.exit(0)
    else:
        print("\n" + "="*70)
        print(f"WARNING: {failed} TESTS FAILED")
        print("="*70)
        sys.exit(1)


if __name__ == '__main__':
    main()
