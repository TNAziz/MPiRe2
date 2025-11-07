#!/usr/bin/env python3
"""
Degradation Rate (Half-Life) Parameter Sweep

Test model reliability across range of biodegradation rates from
conservative (no degradation) to highly reactive pollutants.
"""

import sys
from pathlib import Path
import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from run_parameter_sweep import ParameterSweep

def main():
    """
    Sweep biodegradation half-life from conservative to highly reactive

    Range: 0 (conservative) to 100 hours
    Test points selected to cover:
    - Conservative tracer (HalfBio = 0 or ∞)
    - Persistent pollutants (HalfBio = 50-100 h)
    - Moderate degradation (HalfBio = 5-20 h)
    - Rapid degradation (HalfBio = 0.5-2 h)
    """

    print("="*70)
    print("DEGRADATION RATE (HALF-LIFE) SWEEP")
    print("="*70)
    print("\nTesting range: 0 to 100 hours")
    print("\nPhysical interpretation:")
    print("  0 h      = Conservative tracer (no degradation)")
    print("  0.5 h    = Highly reactive (rare in bioretention)")
    print("  2-5 h    = Rapid degradation (some organics)")
    print("  10-20 h  = Moderate degradation (typical pollutants)")
    print("  50-100 h = Persistent pollutants (metals, some organics)")
    print()

    # Test points (hours)
    halflife_values = [
        0.0,    # Conservative tracer
        0.5,    # Highly reactive
        1.0,    # Very rapid
        2.0,    # Rapid
        5.0,    # Moderate-fast
        10.0,   # Moderate
        20.0,   # Moderate-slow
        50.0,   # Persistent
        100.0,  # Very persistent
    ]

    sweep = ParameterSweep()

    print(f"Running {len(halflife_values)} simulations...")
    print(f"Keeping other parameters constant:")
    print(f"  Kd1 = {sweep.baseline_params['Kd1']:.6f} L/kg")
    print(f"  Kvol = {sweep.baseline_params['Kvol']:.2e} m/s")
    print()

    results = sweep.sweep_single_parameter(
        param_name='HalfBio',
        param_values=halflife_values,
        run_name='halflife_sweep'
    )

    # Summary
    print("\n" + "="*70)
    print("SWEEP SUMMARY")
    print("="*70)

    print(f"\n{'HalfBio (h)':<12} {'Error (%)':<12} {'Removal (%)':<15} {'Status'}")
    print("-"*70)

    for r in results:
        halflife = r.get('param_value', 'N/A')
        error = r.get('relative_error', np.nan)
        removal = r.get('removal_efficiency', np.nan)

        # Check if result is acceptable
        if abs(error) < 2.0 and not np.isnan(error):
            status = "✓ PASS"
        elif abs(error) < 5.0:
            status = "⚠ MARGINAL"
        else:
            status = "✗ FAIL"

        print(f"{halflife:<12.1f} {error:<12.4f} {removal:<15.2f} {status}")

    # Identify problematic ranges
    problematic = [r for r in results if abs(r.get('relative_error', 0)) > 2.0]

    if problematic:
        print(f"\n⚠ WARNING: {len(problematic)} parameter values had errors > 2%")
        print("Problematic half-life values:")
        for r in problematic:
            print(f"  - {r['param_value']} h (error: {r['relative_error']:.4f}%)")
    else:
        print(f"\n✓ All parameter values passed (< 2% error)")

    print("\n" + "="*70)

if __name__ == '__main__':
    main()
