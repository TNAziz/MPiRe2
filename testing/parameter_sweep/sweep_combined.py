#!/usr/bin/env python3
"""
Combined Parameter Sweep - Test Realistic Pollutant Profiles

Test model with parameter combinations representing real pollutants:
1. Conservative tracer (no removal)
2. Nutrients (low removal)
3. Typical organics (moderate removal)
4. Persistent organics (moderate-high removal)
5. Highly reactive/sorptive (high removal)
"""

import sys
from pathlib import Path
import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from run_parameter_sweep import ParameterSweep

def main():
    """
    Test realistic pollutant parameter combinations
    """

    print("="*70)
    print("COMBINED PARAMETER SWEEP - REALISTIC POLLUTANT PROFILES")
    print("="*70)

    # Define pollutant profiles
    profiles = [
        {
            'name': 'Conservative Tracer',
            'description': 'No reactions, no sorption (baseline for mass balance)',
            'HalfBio': 0.0,      # hours (no degradation)
            'Kd1': 0.0,          # L/kg (no sorption)
            'Kvol': 0.0,         # m/s (no volatilization)
        },
        {
            'name': 'Dissolved Nutrients',
            'description': 'Minimal removal (nitrate-like behavior)',
            'HalfBio': 100.0,    # hours (very persistent)
            'Kd1': 0.1,          # L/kg (minimal sorption)
            'Kvol': 0.0,         # m/s (non-volatile)
        },
        {
            'name': 'Typical Organic (PAH)',
            'description': 'Moderate degradation and sorption',
            'HalfBio': 10.0,     # hours (moderate degradation)
            'Kd1': 2.0,          # L/kg (moderate sorption)
            'Kvol': 1e-10,       # m/s (low volatilization)
        },
        {
            'name': 'Persistent Organic (PCB)',
            'description': 'Low degradation, high sorption',
            'HalfBio': 100.0,    # hours (persistent)
            'Kd1': 8.0,          # L/kg (high sorption)
            'Kvol': 1e-11,       # m/s (negligible volatilization)
        },
        {
            'name': 'Volatile Organic (BTEX)',
            'description': 'Moderate degradation, low sorption, high volatilization',
            'HalfBio': 5.0,      # hours (biodegradable)
            'Kd1': 0.5,          # L/kg (low sorption)
            'Kvol': 1e-7,        # m/s (moderate volatilization)
        },
        {
            'name': 'Highly Reactive',
            'description': 'Rapid degradation, moderate sorption',
            'HalfBio': 1.0,      # hours (rapid degradation)
            'Kd1': 3.0,          # L/kg (moderate-high sorption)
            'Kvol': 1e-9,        # m/s (low volatilization)
        },
    ]

    sweep = ParameterSweep()

    print(f"\nTesting {len(profiles)} pollutant profiles:\n")
    for i, profile in enumerate(profiles, 1):
        print(f"{i}. {profile['name']}")
        print(f"   {profile['description']}")
        print(f"   HalfBio = {profile['HalfBio']} h, "
              f"Kd = {profile['Kd1']} L/kg, "
              f"Kvol = {profile['Kvol']:.2e} m/s")

    print("\n" + "="*70)
    print("RUNNING SIMULATIONS")
    print("="*70)

    sweep.backup_contam()

    results = []

    for i, profile in enumerate(profiles, 1):
        print(f"\n[{i}/{len(profiles)}] Testing: {profile['name']}")
        print("-"*70)

        # Set parameters
        test_params = sweep.baseline_params.copy()
        test_params['HalfBio'] = profile['HalfBio']
        test_params['Kd1'] = profile['Kd1']
        test_params['Kvol'] = profile['Kvol']

        # Update rate constant
        if profile['HalfBio'] > 0:
            test_params['alfak1'] = np.log(2) / profile['HalfBio']
        else:
            test_params['alfak1'] = 0.0

        sweep._write_contam_file(test_params)

        # Run model
        import time
        start_time = time.time()
        result = sweep.run_model(run_hydraulics=False, verbose=True)
        runtime = time.time() - start_time

        result['profile_name'] = profile['name']
        result['HalfBio'] = profile['HalfBio']
        result['Kd1'] = profile['Kd1']
        result['Kvol'] = profile['Kvol']
        result['runtime'] = runtime

        results.append(result)

    # Restore parameters
    sweep.restore_contam()

    # Save results
    sweep._save_sweep_results(results, 'combined_pollutant_profiles')

    # Summary table
    print("\n" + "="*70)
    print("RESULTS SUMMARY")
    print("="*70)

    print(f"\n{'Pollutant':<25} {'Error (%)':<12} {'Removal (%)':<15} {'Status'}")
    print("-"*70)

    for r in results:
        name = r.get('profile_name', 'Unknown')
        error = r.get('relative_error', np.nan)
        removal = r.get('total_removal', np.nan)

        # Status check
        if abs(error) < 2.0 and not np.isnan(error):
            status = "✓ PASS"
        elif abs(error) < 5.0:
            status = "⚠ MARGINAL"
        else:
            status = "✗ FAIL"

        print(f"{name:<25} {error:<12.4f} {removal:<15.2f} {status}")

    # Detailed comparison
    print("\n" + "="*70)
    print("DETAILED COMPARISON")
    print("="*70)

    for r in results:
        print(f"\n{r['profile_name']}")
        print(f"  Mass In:          {r.get('mass_in', 0):.2f} mg")
        print(f"  Mass Out:         {r.get('mass_out', 0):.2f} mg")
        print(f"  Mass Reacted:     {r.get('mass_reacted', 0):.2f} mg  "
              f"({r.get('removal_efficiency', 0):.1f}%)")
        print(f"  Mass Stored:      {r.get('mass_stored', 0):.2f} mg")
        print(f"  Balance Error:    {r.get('mass_balance_error', 0):.2f} mg  "
              f"({r.get('relative_error', 0):.4f}%)")

    # Final assessment
    print("\n" + "="*70)
    print("ASSESSMENT")
    print("="*70)

    passed = sum(1 for r in results if abs(r.get('relative_error', 100)) < 2.0)
    total = len(results)

    print(f"\nResults: {passed}/{total} pollutant profiles passed (< 2% error)")

    if passed == total:
        print("✓ Model is reliable across all tested pollutant types")
    elif passed >= total * 0.8:
        print("⚠ Model is generally reliable but some profiles need investigation")
    else:
        print("✗ Model shows significant errors for multiple pollutant types")

    # Identify problematic profiles
    problematic = [r for r in results if abs(r.get('relative_error', 0)) > 2.0]
    if problematic:
        print(f"\nProblematic profiles:")
        for r in problematic:
            print(f"  - {r['profile_name']} (error: {r['relative_error']:.4f}%)")
            print(f"    HalfBio={r['HalfBio']}h, Kd={r['Kd1']} L/kg, Kvol={r['Kvol']:.2e} m/s")

    print("="*70)

if __name__ == '__main__':
    main()
