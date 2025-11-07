#!/usr/bin/env python3
"""
Sorption Coefficient (Kd) Parameter Sweep

Test model reliability across range of sorption behaviors from
non-sorbing (conservative) to highly sorptive pollutants.
"""

import sys
from pathlib import Path
import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from run_parameter_sweep import ParameterSweep

def main():
    """
    Sweep sorption coefficient from non-sorbing to highly sorptive

    Range: 0 (non-sorbing) to 10 L/kg (highly sorptive)
    Test points selected to cover:
    - Conservative tracer (Kd = 0)
    - Low sorption (Kd = 0.1-0.5 L/kg) - nutrients, some metals
    - Moderate sorption (Kd = 1-2 L/kg) - many organic pollutants
    - High sorption (Kd = 5-10 L/kg) - PAHs, some pesticides
    """

    print("="*70)
    print("SORPTION COEFFICIENT (Kd) SWEEP")
    print("="*70)
    print("\nTesting range: 0 to 10 L/kg")
    print("\nPhysical interpretation:")
    print("  0 L/kg       = Non-sorbing (conservative tracer)")
    print("  0.1-0.5 L/kg = Low sorption (nutrients, some metals)")
    print("  1-2 L/kg     = Moderate sorption (many organics)")
    print("  5-10 L/kg    = High sorption (PAHs, pesticides)")
    print("\nEffect: Higher Kd → retardation → delayed breakthrough")
    print()

    # Test points (L/kg)
    kd_values = [
        0.0,    # Non-sorbing
        0.1,    # Very low sorption
        0.5,    # Low sorption
        1.0,    # Moderate-low
        2.0,    # Moderate
        5.0,    # High
        10.0,   # Very high
    ]

    sweep = ParameterSweep()

    print(f"Running {len(kd_values)} simulations...")
    print(f"Keeping other parameters constant:")
    print(f"  HalfBio = {sweep.baseline_params['HalfBio']:.2f} hours")
    print(f"  Kvol = {sweep.baseline_params['Kvol']:.2e} m/s")
    print()

    results = sweep.sweep_single_parameter(
        param_name='Kd1',
        param_values=kd_values,
        run_name='sorption_sweep'
    )

    # Summary
    print("\n" + "="*70)
    print("SWEEP SUMMARY")
    print("="*70)

    print(f"\n{'Kd (L/kg)':<12} {'Error (%)':<12} {'Removal (%)':<15} {'Retardation':<15} {'Status'}")
    print("-"*90)

    for r in results:
        kd = r.get('param_value', 'N/A')
        error = r.get('relative_error', np.nan)
        removal = r.get('removal_efficiency', np.nan)

        # Calculate retardation factor (R = 1 + ρ·fe·Kd/nf)
        # Using typical values: ρ=1.5 g/cm³, fe=1.0, nf=0.4
        rho = 1.5  # g/cm³
        fe = sweep.baseline_params.get('fe', 1.0)
        nf = 0.4
        if isinstance(kd, (int, float)):
            retardation = 1 + (rho * fe * kd) / nf
        else:
            retardation = np.nan

        # Check if result is acceptable
        if abs(error) < 2.0 and not np.isnan(error):
            status = "✓ PASS"
        elif abs(error) < 5.0:
            status = "⚠ MARGINAL"
        else:
            status = "✗ FAIL"

        print(f"{kd:<12.2f} {error:<12.4f} {removal:<15.2f} {retardation:<15.2f} {status}")

    # Identify problematic ranges
    problematic = [r for r in results if abs(r.get('relative_error', 0)) > 2.0]

    if problematic:
        print(f"\n⚠ WARNING: {len(problematic)} parameter values had errors > 2%")
        print("Problematic Kd values:")
        for r in problematic:
            print(f"  - {r['param_value']} L/kg (error: {r['relative_error']:.4f}%)")
    else:
        print(f"\n✓ All parameter values passed (< 2% error)")

    # Physical insights
    print("\n" + "="*70)
    print("PHYSICAL INSIGHTS")
    print("="*70)
    print("\nRetardation factor (R) interpretation:")
    print("  R = 1: No retardation (tracer moves with water)")
    print("  R = 2-5: Moderate retardation (common for organics)")
    print("  R > 5: Strong retardation (may remain in filter)")
    print("\nHigher retardation → more time for degradation → higher removal")
    print("="*70)

if __name__ == '__main__':
    main()
