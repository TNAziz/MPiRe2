#!/usr/bin/env python3
"""
Volatilization Rate (Kvol) Parameter Sweep

Test model reliability across range of volatilization rates from
non-volatile to highly volatile pollutants.
"""

import sys
from pathlib import Path
import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from run_parameter_sweep import ParameterSweep

def main():
    """
    Sweep volatilization rate from non-volatile to highly volatile

    Range: 0 (non-volatile) to 1e-6 m/s (highly volatile)
    Test points selected to cover:
    - Non-volatile (Kvol = 0)
    - Very low (Kvol = 1e-12) - negligible volatilization
    - Low (Kvol = 1e-10) - slight volatilization
    - Moderate (Kvol = 1e-8) - noticeable volatilization
    - High (Kvol = 1e-6) - significant volatilization
    """

    print("="*70)
    print("VOLATILIZATION RATE (Kvol) SWEEP")
    print("="*70)
    print("\nTesting range: 0 to 1e-6 m/s")
    print("\nPhysical interpretation:")
    print("  0 m/s        = Non-volatile")
    print("  1e-12 m/s    = Negligible volatilization (most metals)")
    print("  1e-10 m/s    = Low volatilization (low Henry's constant)")
    print("  1e-8 m/s     = Moderate volatilization (some VOCs)")
    print("  1e-6 m/s     = High volatilization (volatile organics)")
    print("\nEffect: Higher Kvol → more removal from pond via volatilization")
    print()

    # Test points (m/s)
    kvol_values = [
        0.0,    # Non-volatile
        1e-12,  # Negligible
        1e-10,  # Low
        1e-9,   # Low-moderate
        1e-8,   # Moderate
        1e-7,   # Moderate-high
        1e-6,   # High
    ]

    sweep = ParameterSweep()

    print(f"Running {len(kvol_values)} simulations...")
    print(f"Keeping other parameters constant:")
    print(f"  HalfBio = {sweep.baseline_params['HalfBio']:.2f} hours")
    print(f"  Kd1 = {sweep.baseline_params['Kd1']:.6f} L/kg")
    print()

    results = sweep.sweep_single_parameter(
        param_name='Kvol',
        param_values=kvol_values,
        run_name='volatilization_sweep'
    )

    # Summary
    print("\n" + "="*70)
    print("SWEEP SUMMARY")
    print("="*70)

    print(f"\n{'Kvol (m/s)':<15} {'Error (%)':<12} {'Removal (%)':<15} {'Vol. Impact':<15} {'Status'}")
    print("-"*100)

    baseline_removal = None
    for i, r in enumerate(results):
        kvol = r.get('param_value', 'N/A')
        error = r.get('relative_error', np.nan)
        removal = r.get('removal_efficiency', np.nan)

        # Track baseline (Kvol=0) for comparison
        if i == 0:
            baseline_removal = removal

        # Calculate volatilization impact
        if baseline_removal is not None and not np.isnan(removal):
            vol_impact = removal - baseline_removal
        else:
            vol_impact = 0.0

        # Check if result is acceptable
        if abs(error) < 2.0 and not np.isnan(error):
            status = "✓ PASS"
        elif abs(error) < 5.0:
            status = "⚠ MARGINAL"
        else:
            status = "✗ FAIL"

        # Format Kvol for display
        if kvol == 0:
            kvol_str = "0"
        else:
            kvol_str = f"{kvol:.2e}"

        print(f"{kvol_str:<15} {error:<12.4f} {removal:<15.2f} {vol_impact:<15.2f} {status}")

    # Identify problematic ranges
    problematic = [r for r in results if abs(r.get('relative_error', 0)) > 2.0]

    if problematic:
        print(f"\n⚠ WARNING: {len(problematic)} parameter values had errors > 2%")
        print("Problematic Kvol values:")
        for r in problematic:
            kvol = r['param_value']
            kvol_str = f"{kvol:.2e}" if kvol > 0 else "0"
            print(f"  - {kvol_str} m/s (error: {r['relative_error']:.4f}%)")
    else:
        print(f"\n✓ All parameter values passed (< 2% error)")

    # Physical insights
    print("\n" + "="*70)
    print("PHYSICAL INSIGHTS")
    print("="*70)
    print("\nVolatilization contribution to removal:")
    print("  Kvol > 1e-8: Significant contributor (> 5% additional removal)")
    print("  Kvol ~ 1e-10: Minor contributor (1-5% additional removal)")
    print("  Kvol < 1e-12: Negligible contribution (< 1%)")
    print("\nNote: Volatilization primarily occurs from pond (open water surface)")
    print("Filter and submerged zone have minimal volatilization")
    print("="*70)

if __name__ == '__main__':
    main()
