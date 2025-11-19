#!/usr/bin/env python3
"""
Batch Mass Balance Analysis
============================

Automated version of pollutant parameter exploration.
Runs all analyses and generates comprehensive report.

Usage:
    python batch_mass_balance_analysis.py [--quick] [--no-interaction]

Options:
    --quick: Run with fewer parameter values for faster execution
    --no-interaction: Skip 2D interaction analysis (saves time)
"""

import sys
import argparse
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from explore_pollutant_mass_balance import (
    MassBalanceExplorer,
    explore_degradation_rate,
    explore_sorption_coefficient,
    explore_volatilization_rate,
    explore_degradation_sorption_interaction
)
import numpy as np


def quick_degradation_analysis(explorer):
    """Quick degradation sweep with fewer points"""
    print("\n" + "="*70)
    print("QUICK BIODEGRADATION ANALYSIS (5 points)")
    print("="*70)

    # Run hydraulics once before parameter sweep
    print("\nRunning hydraulics model (one-time setup)...")
    import subprocess
    from pathlib import Path
    base_dir = Path(__file__).parent
    subprocess.run(['python3', str(base_dir / 'hydraulics.py')],
                   capture_output=True, check=True)
    print("✓ Hydraulics complete\n")

    halflife_values = [0.0, 1.0, 10.0, 50.0, 100.0]
    results = explorer.sweep_single_parameter(
        param_name='HalfBio',
        param_values=halflife_values,
        run_name='quick_degradation_mass_balance'
    )
    explorer.plot_mass_balance_vs_parameter('HalfBio', halflife_values, results, log_scale=True)
    explorer.print_summary_statistics(results, 'HalfBio')
    return results


def quick_sorption_analysis(explorer):
    """Quick sorption sweep with fewer points"""
    print("\n" + "="*70)
    print("QUICK SORPTION ANALYSIS (5 points)")
    print("="*70)

    # Run hydraulics once before parameter sweep
    print("\nRunning hydraulics model (one-time setup)...")
    import subprocess
    from pathlib import Path
    base_dir = Path(__file__).parent
    subprocess.run(['python3', str(base_dir / 'hydraulics.py')],
                   capture_output=True, check=True)
    print("✓ Hydraulics complete\n")

    kd_values = [0.0, 1.0, 8.274, 20.0, 50.0]
    results = explorer.sweep_single_parameter(
        param_name='Kd1',
        param_values=kd_values,
        run_name='quick_sorption_mass_balance'
    )
    explorer.plot_mass_balance_vs_parameter('Kd1', kd_values, results, log_scale=True)
    explorer.print_summary_statistics(results, 'Kd1')
    return results


def quick_volatilization_analysis(explorer):
    """Quick volatilization sweep with fewer points"""
    print("\n" + "="*70)
    print("QUICK VOLATILIZATION ANALYSIS (5 points)")
    print("="*70)

    # Run hydraulics once before parameter sweep
    print("\nRunning hydraulics model (one-time setup)...")
    import subprocess
    from pathlib import Path
    base_dir = Path(__file__).parent
    subprocess.run(['python3', str(base_dir / 'hydraulics.py')],
                   capture_output=True, check=True)
    print("✓ Hydraulics complete\n")

    kvol_values = [0.0, 1e-10, 1e-8, 1e-6, 1e-4]
    results = explorer.sweep_single_parameter(
        param_name='Kvol',
        param_values=kvol_values,
        run_name='quick_volatilization_mass_balance'
    )
    explorer.plot_mass_balance_vs_parameter('Kvol', kvol_values, results, log_scale=True)
    explorer.print_summary_statistics(results, 'Kvol')
    return results


def generate_summary_report(explorer, all_results):
    """Generate a summary report of all analyses"""
    report_file = explorer.figures_dir / 'ANALYSIS_SUMMARY.txt'

    with open(report_file, 'w') as f:
        f.write("="*70 + "\n")
        f.write("POLLUTANT PARAMETER MASS BALANCE ANALYSIS SUMMARY\n")
        f.write("="*70 + "\n\n")

        f.write(f"Analysis Date: {np.datetime64('now')}\n")
        f.write(f"Results Directory: {explorer.figures_dir}\n\n")

        f.write("="*70 + "\n")
        f.write("ANALYSES PERFORMED\n")
        f.write("="*70 + "\n\n")

        for analysis_name, results in all_results.items():
            f.write(f"\n{analysis_name}:\n")
            f.write(f"  Number of simulations: {len(results)}\n")

            errors = [r.get('relative_error', 0) for r in results]
            f.write(f"  Mean mass balance error: {np.mean(errors):.4f}%\n")
            f.write(f"  Max mass balance error:  {np.max([abs(e) for e in errors]):.4f}%\n")

            acceptable = sum(1 for e in errors if abs(e) < 2.0)
            f.write(f"  Acceptable results (<2%): {acceptable}/{len(results)} ({100*acceptable/len(results):.1f}%)\n")

        f.write("\n" + "="*70 + "\n")
        f.write("KEY FINDINGS\n")
        f.write("="*70 + "\n\n")

        # Overall assessment
        all_errors = []
        for results in all_results.values():
            all_errors.extend([r.get('relative_error', 0) for r in results])

        total_acceptable = sum(1 for e in all_errors if abs(e) < 2.0)
        total_tests = len(all_errors)

        f.write(f"Overall Results:\n")
        f.write(f"  Total simulations run: {total_tests}\n")
        f.write(f"  Acceptable results: {total_acceptable}/{total_tests} ({100*total_acceptable/total_tests:.1f}%)\n")
        f.write(f"  Mean absolute error: {np.mean([abs(e) for e in all_errors]):.4f}%\n")
        f.write(f"  Max absolute error: {np.max([abs(e) for e in all_errors]):.4f}%\n\n")

        if total_acceptable / total_tests >= 0.95:
            f.write("✓ Model shows excellent mass balance closure across parameter space\n")
        elif total_acceptable / total_tests >= 0.80:
            f.write("⚠ Model shows good mass balance closure with some parameter combinations\n")
            f.write("  needing further investigation\n")
        else:
            f.write("✗ Model shows mass balance issues across multiple parameter combinations\n")
            f.write("  Recommend detailed investigation\n")

        f.write("\n" + "="*70 + "\n")
        f.write("OUTPUT FILES\n")
        f.write("="*70 + "\n\n")

        f.write("Generated plots:\n")
        plots = list(explorer.figures_dir.glob("*.png"))
        for plot in sorted(plots):
            f.write(f"  - {plot.name}\n")

        f.write("\nGenerated data files:\n")
        csvs = list(explorer.results_dir.glob("*.csv"))
        for csv in sorted(csvs):
            f.write(f"  - {csv.name}\n")

        f.write("\n" + "="*70 + "\n")

    print(f"\n✓ Summary report saved to: {report_file}")
    return report_file


def main():
    """Main batch analysis workflow"""
    parser = argparse.ArgumentParser(
        description='Automated pollutant parameter mass balance analysis'
    )
    parser.add_argument('--quick', action='store_true',
                       help='Run quick analysis with fewer parameter values')
    parser.add_argument('--no-interaction', action='store_true',
                       help='Skip 2D interaction analysis')

    args = parser.parse_args()

    print("="*70)
    print("BATCH MASS BALANCE ANALYSIS")
    print("="*70)
    print(f"\nMode: {'QUICK' if args.quick else 'COMPREHENSIVE'}")
    print(f"Include 2D interaction: {'NO' if args.no_interaction else 'YES'}")
    print("="*70)

    explorer = MassBalanceExplorer()
    all_results = {}

    # Run analyses based on mode
    if args.quick:
        all_results['Biodegradation (quick)'] = quick_degradation_analysis(explorer)
        all_results['Sorption (quick)'] = quick_sorption_analysis(explorer)
        all_results['Volatilization (quick)'] = quick_volatilization_analysis(explorer)
    else:
        all_results['Biodegradation'] = explore_degradation_rate(explorer)
        all_results['Sorption'] = explore_sorption_coefficient(explorer)
        all_results['Volatilization'] = explore_volatilization_rate(explorer)

    # Run interaction analysis unless disabled
    if not args.no_interaction:
        all_results['Degradation-Sorption Interaction'] = explore_degradation_sorption_interaction(explorer)

    # Generate summary report
    generate_summary_report(explorer, all_results)

    print("\n" + "="*70)
    print("BATCH ANALYSIS COMPLETE")
    print("="*70)
    print(f"\nResults saved to:")
    print(f"  Figures:  {explorer.figures_dir}")
    print(f"  Data:     {explorer.results_dir}")
    print(f"  Summary:  {explorer.figures_dir / 'ANALYSIS_SUMMARY.txt'}")
    print("="*70)


if __name__ == '__main__':
    main()
