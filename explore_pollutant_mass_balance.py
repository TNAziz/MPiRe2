#!/usr/bin/env python3
"""
Pollutant Parameter Effects on Mass Balance
============================================

Comprehensive exploration of how pollutant parameters affect mass balance closure:
- Biodegradation rate (half-life)
- Sorption coefficient (Kd)
- Volatilization rate (Kvol)

This script generates detailed plots showing:
1. Mass balance error vs each parameter
2. Breakdown of removal pathways
3. Sensitivity analysis
4. Parameter interaction effects

Author: Generated for mass balance exploration
Date: 2025-11-18
"""

import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / 'testing' / 'parameter_sweep'))

from testing.parameter_sweep.run_parameter_sweep import ParameterSweep

class MassBalanceExplorer(ParameterSweep):
    """
    Extended parameter sweep class with mass balance visualization
    """

    def __init__(self):
        super().__init__()
        self.figures_dir = Path(__file__).parent / 'mass_balance_analysis'
        self.figures_dir.mkdir(exist_ok=True, parents=True)

    def plot_mass_balance_vs_parameter(self, param_name, param_values, results, log_scale=False):
        """
        Create comprehensive 4-panel plot showing mass balance components vs parameter

        Args:
            param_name: Name of parameter being varied
            param_values: List of parameter values tested
            results: List of result dictionaries
            log_scale: Use log scale for x-axis (for parameters spanning orders of magnitude)
        """
        # Filter out failed runs
        valid_results = [r for r in results if 'error' not in r]

        if not valid_results:
            print(f"\n⚠ WARNING: No valid results to plot for {param_name}")
            return None

        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle(f'Mass Balance Analysis vs {param_name}', fontsize=14, fontweight='bold')

        # Extract data from valid results only
        param_vals = [r.get('param_value', 0) for r in valid_results]
        errors = [r.get('relative_error', 0) for r in valid_results]
        mass_in = [r.get('mass_in', 0) for r in valid_results]
        mass_out = [r.get('mass_out', 0) for r in valid_results]
        mass_stored = [r.get('mass_stored', 0) for r in valid_results]
        mass_biodegraded = [r.get('mass_biodegraded', 0) for r in valid_results]
        mass_volatilized = [r.get('mass_volatilized', 0) for r in valid_results]

        # Calculate percentages
        biodeg_pct = [100 * b / m if m > 0 else 0 for b, m in zip(mass_biodegraded, mass_in)]
        vol_pct = [100 * v / m if m > 0 else 0 for v, m in zip(mass_volatilized, mass_in)]
        stored_pct = [100 * s / m if m > 0 else 0 for s, m in zip(mass_stored, mass_in)]
        out_pct = [100 * o / m if m > 0 else 0 for o, m in zip(mass_out, mass_in)]

        # Panel 1: Mass Balance Error
        ax1 = axes[0, 0]
        ax1.plot(param_vals, errors, 'o-', color='red', linewidth=2, markersize=8)
        ax1.axhline(y=0, color='green', linestyle='--', linewidth=1, alpha=0.7, label='Perfect balance')
        ax1.axhline(y=2, color='orange', linestyle='--', linewidth=1, alpha=0.7, label='±2% threshold')
        ax1.axhline(y=-2, color='orange', linestyle='--', linewidth=1, alpha=0.7)
        ax1.fill_between(param_vals, -2, 2, color='green', alpha=0.1)
        ax1.set_ylabel('Mass Balance Error (%)', fontweight='bold')
        ax1.set_title('Mass Balance Closure', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.legend(loc='best')
        if log_scale:
            ax1.set_xscale('log')

        # Panel 2: Removal Pathways (Stacked Area)
        ax2 = axes[0, 1]
        ax2.fill_between(param_vals, 0, biodeg_pct, label='Biodegraded', color='brown', alpha=0.7)
        ax2.fill_between(param_vals, biodeg_pct,
                        [b+v for b,v in zip(biodeg_pct, vol_pct)],
                        label='Volatilized', color='lightblue', alpha=0.7)
        ax2.fill_between(param_vals,
                        [b+v for b,v in zip(biodeg_pct, vol_pct)],
                        [b+v+s for b,v,s in zip(biodeg_pct, vol_pct, stored_pct)],
                        label='Stored (sorbed)', color='orange', alpha=0.7)
        ax2.fill_between(param_vals,
                        [b+v+s for b,v,s in zip(biodeg_pct, vol_pct, stored_pct)],
                        [b+v+s+o for b,v,s,o in zip(biodeg_pct, vol_pct, stored_pct, out_pct)],
                        label='Effluent', color='blue', alpha=0.7)
        ax2.set_ylabel('Mass Fraction (%)', fontweight='bold')
        ax2.set_title('Fate of Pollutant Mass', fontweight='bold')
        ax2.legend(loc='best')
        ax2.set_ylim([0, 105])
        ax2.grid(True, alpha=0.3)
        if log_scale:
            ax2.set_xscale('log')

        # Panel 3: Total Removal Efficiency
        ax3 = axes[1, 0]
        total_removal = [b + v + s for b, v, s in zip(biodeg_pct, vol_pct, stored_pct)]
        ax3.plot(param_vals, total_removal, 'o-', color='green', linewidth=2, markersize=8)
        ax3.set_xlabel(self._get_parameter_label(param_name), fontweight='bold')
        ax3.set_ylabel('Total Removal (%)', fontweight='bold')
        ax3.set_title('Overall Treatment Efficiency', fontweight='bold')
        ax3.grid(True, alpha=0.3)
        ax3.set_ylim([0, 105])
        if log_scale:
            ax3.set_xscale('log')

        # Panel 4: Individual Removal Mechanisms
        ax4 = axes[1, 1]
        ax4.plot(param_vals, biodeg_pct, 'o-', label='Biodegradation',
                color='brown', linewidth=2, markersize=6)
        ax4.plot(param_vals, vol_pct, 's-', label='Volatilization',
                color='lightblue', linewidth=2, markersize=6)
        ax4.plot(param_vals, stored_pct, '^-', label='Sorption (stored)',
                color='orange', linewidth=2, markersize=6)
        ax4.set_xlabel(self._get_parameter_label(param_name), fontweight='bold')
        ax4.set_ylabel('Removal by Mechanism (%)', fontweight='bold')
        ax4.set_title('Individual Removal Pathways', fontweight='bold')
        ax4.legend(loc='best')
        ax4.grid(True, alpha=0.3)
        if log_scale:
            ax4.set_xscale('log')

        plt.tight_layout()

        # Save figure
        filename = f'mass_balance_vs_{param_name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
        filepath = self.figures_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        print(f"\n✓ Saved plot: {filepath}")

        return fig

    def _get_parameter_label(self, param_name):
        """Get formatted parameter label with units"""
        labels = {
            'HalfBio': 'Biodegradation Half-Life (hours)',
            'Kd1': 'Sorption Coefficient Kd (L/kg)',
            'Kvol': 'Volatilization Rate Kvol (m/s)',
        }
        return labels.get(param_name, param_name)

    def plot_parameter_interaction(self, param1_name, param2_name, results):
        """
        Create 2D heatmap showing mass balance error across two parameters

        Args:
            param1_name: First parameter name
            param2_name: Second parameter name
            results: List of 2D sweep results
        """
        # Extract unique parameter values
        param1_vals = sorted(list(set([r['param1_value'] for r in results])))
        param2_vals = sorted(list(set([r['param2_value'] for r in results])))

        # Create 2D grid of errors
        error_grid = np.zeros((len(param2_vals), len(param1_vals)))
        removal_grid = np.zeros((len(param2_vals), len(param1_vals)))

        for r in results:
            i = param1_vals.index(r['param1_value'])
            j = param2_vals.index(r['param2_value'])
            error_grid[j, i] = r.get('relative_error', 0)

            # Calculate total removal
            mass_in = r.get('mass_in', 1)
            mass_reacted = r.get('mass_reacted', 0)
            mass_stored = r.get('mass_stored', 0)
            removal_grid[j, i] = 100 * (mass_reacted + mass_stored) / mass_in if mass_in > 0 else 0

        # Create figure with two subplots
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        fig.suptitle(f'{param1_name} vs {param2_name} Interaction Effects',
                    fontsize=14, fontweight='bold')

        # Plot 1: Mass Balance Error
        im1 = ax1.contourf(param1_vals, param2_vals, error_grid,
                          levels=20, cmap='RdYlGn_r', vmin=-5, vmax=5)
        ax1.contour(param1_vals, param2_vals, error_grid,
                   levels=[-2, 0, 2], colors='black', linewidths=1.5, linestyles=['--', '-', '--'])
        plt.colorbar(im1, ax=ax1, label='Mass Balance Error (%)')
        ax1.set_xlabel(self._get_parameter_label(param1_name), fontweight='bold')
        ax1.set_ylabel(self._get_parameter_label(param2_name), fontweight='bold')
        ax1.set_title('Mass Balance Error', fontweight='bold')

        # Plot 2: Total Removal Efficiency
        im2 = ax2.contourf(param1_vals, param2_vals, removal_grid,
                          levels=20, cmap='RdYlGn', vmin=0, vmax=100)
        ax2.contour(param1_vals, param2_vals, removal_grid,
                   levels=[25, 50, 75], colors='black', linewidths=1.5)
        plt.colorbar(im2, ax=ax2, label='Total Removal (%)')
        ax2.set_xlabel(self._get_parameter_label(param1_name), fontweight='bold')
        ax2.set_ylabel(self._get_parameter_label(param2_name), fontweight='bold')
        ax2.set_title('Treatment Efficiency', fontweight='bold')

        plt.tight_layout()

        # Save figure
        filename = f'interaction_{param1_name}_vs_{param2_name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
        filepath = self.figures_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        print(f"✓ Saved interaction plot: {filepath}")

        return fig

    def print_summary_statistics(self, results, param_name):
        """Print summary statistics for parameter sweep"""
        print("\n" + "="*70)
        print(f"SUMMARY STATISTICS - {param_name}")
        print("="*70)

        # Filter out failed runs
        valid_results = [r for r in results if 'error' not in r]
        failed_count = len(results) - len(valid_results)

        if failed_count > 0:
            print(f"\n⚠ WARNING: {failed_count}/{len(results)} simulations failed")
            for r in results:
                if 'error' in r:
                    print(f"  - {param_name}={r.get('param_value', 'N/A')}: {r.get('error', 'Unknown error')}")

        if not valid_results:
            print("\n✗ All simulations failed. Cannot compute statistics.")
            return

        errors = [r.get('relative_error', 0) for r in valid_results]
        removals = [r.get('removal_efficiency', 0) for r in valid_results]

        print(f"\nMass Balance Error Statistics (n={len(valid_results)}):")
        print(f"  Mean:     {np.mean(errors):8.4f}%")
        print(f"  Std Dev:  {np.std(errors):8.4f}%")
        print(f"  Min:      {np.min(errors):8.4f}%")
        print(f"  Max:      {np.max(errors):8.4f}%")
        print(f"  Range:    {np.max(errors) - np.min(errors):8.4f}%")

        print(f"\nRemoval Efficiency Statistics:")
        print(f"  Mean:     {np.mean(removals):8.2f}%")
        print(f"  Std Dev:  {np.std(removals):8.2f}%")
        print(f"  Min:      {np.min(removals):8.2f}%")
        print(f"  Max:      {np.max(removals):8.2f}%")

        # Count acceptable results
        acceptable = sum(1 for e in errors if abs(e) < 2.0)
        print(f"\nAcceptable results (|error| < 2%): {acceptable}/{len(valid_results)} ({100*acceptable/len(valid_results):.1f}%)")

        # Identify most problematic parameter value
        abs_errors = [abs(e) for e in errors]
        if abs_errors:
            max_error_idx = np.argmax(abs_errors)
            print(f"\nMost problematic {param_name}: {valid_results[max_error_idx]['param_value']}")
            print(f"  Error: {valid_results[max_error_idx]['relative_error']:.4f}%")


def explore_degradation_rate(explorer):
    """Explore effect of biodegradation half-life on mass balance"""
    print("\n" + "="*70)
    print("EXPLORING BIODEGRADATION HALF-LIFE EFFECTS")
    print("="*70)

    # Run hydraulics once before parameter sweep
    print("\nRunning hydraulics model (one-time setup)...")
    import subprocess
    from pathlib import Path
    base_dir = Path(__file__).parent
    subprocess.run(['python3', str(base_dir / 'hydraulics.py')],
                   capture_output=True, check=True)
    print("✓ Hydraulics complete\n")

    # Wide range from conservative tracer to highly reactive
    halflife_values = np.array([
        0.0,     # Conservative tracer
        0.1,     # Extremely reactive
        0.5,     # Highly reactive
        1.0,     # Very fast
        2.0,     # Fast
        5.0,     # Moderate-fast
        10.0,    # Moderate
        20.0,    # Moderate-slow
        50.0,    # Slow/persistent
        100.0,   # Very persistent
        500.0,   # Nearly conservative
    ])

    print(f"\nTesting {len(halflife_values)} half-life values")
    print(f"Range: {halflife_values.min()} to {halflife_values.max()} hours\n")

    results = explorer.sweep_single_parameter(
        param_name='HalfBio',
        param_values=halflife_values.tolist(),
        run_name='degradation_mass_balance'
    )

    explorer.plot_mass_balance_vs_parameter('HalfBio', halflife_values, results, log_scale=True)
    explorer.print_summary_statistics(results, 'HalfBio')

    return results


def explore_sorption_coefficient(explorer):
    """Explore effect of sorption coefficient on mass balance"""
    print("\n" + "="*70)
    print("EXPLORING SORPTION COEFFICIENT EFFECTS")
    print("="*70)

    # Run hydraulics once before parameter sweep
    print("\nRunning hydraulics model (one-time setup)...")
    import subprocess
    from pathlib import Path
    base_dir = Path(__file__).parent
    subprocess.run(['python3', str(base_dir / 'hydraulics.py')],
                   capture_output=True, check=True)
    print("✓ Hydraulics complete\n")

    # Range from non-sorbing to highly sorptive
    kd_values = np.array([
        0.0,     # Non-sorbing
        0.1,     # Very weak sorption
        0.5,     # Weak sorption
        1.0,     # Low sorption
        2.0,     # Moderate-low
        5.0,     # Moderate
        8.274,   # Baseline value
        10.0,    # Moderate-high
        20.0,    # High sorption
        50.0,    # Very high sorption
        100.0,   # Extremely high sorption
    ])

    print(f"\nTesting {len(kd_values)} Kd values")
    print(f"Range: {kd_values.min()} to {kd_values.max()} L/kg\n")

    results = explorer.sweep_single_parameter(
        param_name='Kd1',
        param_values=kd_values.tolist(),
        run_name='sorption_mass_balance'
    )

    explorer.plot_mass_balance_vs_parameter('Kd1', kd_values, results, log_scale=True)
    explorer.print_summary_statistics(results, 'Kd1')

    return results


def explore_volatilization_rate(explorer):
    """Explore effect of volatilization rate on mass balance"""
    print("\n" + "="*70)
    print("EXPLORING VOLATILIZATION RATE EFFECTS")
    print("="*70)

    # Run hydraulics once before parameter sweep
    print("\nRunning hydraulics model (one-time setup)...")
    import subprocess
    from pathlib import Path
    base_dir = Path(__file__).parent
    subprocess.run(['python3', str(base_dir / 'hydraulics.py')],
                   capture_output=True, check=True)
    print("✓ Hydraulics complete\n")

    # Range from non-volatile to highly volatile
    kvol_values = np.array([
        0.0,      # Non-volatile
        1e-11,    # Negligible
        1e-10,    # Very low (baseline)
        1e-9,     # Low
        1e-8,     # Moderate-low
        1e-7,     # Moderate (e.g., benzene)
        1e-6,     # High (e.g., toluene)
        1e-5,     # Very high
        1e-4,     # Extremely high
    ])

    print(f"\nTesting {len(kvol_values)} Kvol values")
    print(f"Range: {kvol_values.min():.2e} to {kvol_values.max():.2e} m/s\n")

    results = explorer.sweep_single_parameter(
        param_name='Kvol',
        param_values=kvol_values.tolist(),
        run_name='volatilization_mass_balance'
    )

    explorer.plot_mass_balance_vs_parameter('Kvol', kvol_values, results, log_scale=True)
    explorer.print_summary_statistics(results, 'Kvol')

    return results


def explore_degradation_sorption_interaction(explorer):
    """Explore interaction between degradation and sorption"""
    print("\n" + "="*70)
    print("EXPLORING DEGRADATION-SORPTION INTERACTION")
    print("="*70)

    # Run hydraulics once before parameter sweep
    print("\nRunning hydraulics model (one-time setup)...")
    import subprocess
    from pathlib import Path
    base_dir = Path(__file__).parent
    subprocess.run(['python3', str(base_dir / 'hydraulics.py')],
                   capture_output=True, check=True)
    print("✓ Hydraulics complete\n")

    halflife_values = [0.0, 1.0, 5.0, 20.0, 100.0]
    kd_values = [0.0, 0.5, 2.0, 10.0, 50.0]

    print(f"\nTesting {len(halflife_values)} × {len(kd_values)} = {len(halflife_values)*len(kd_values)} combinations")
    print(f"HalfBio: {halflife_values}")
    print(f"Kd: {kd_values}\n")

    results = explorer.sweep_two_parameters(
        param1_name='HalfBio',
        param1_values=halflife_values,
        param2_name='Kd1',
        param2_values=kd_values,
        run_name='degradation_sorption_interaction'
    )

    explorer.plot_parameter_interaction('HalfBio', 'Kd1', results)

    return results


def main():
    """Main exploration workflow"""
    print("="*70)
    print("POLLUTANT PARAMETER EFFECTS ON MASS BALANCE")
    print("="*70)
    print("\nThis analysis explores how pollutant properties affect:")
    print("  1. Mass balance closure accuracy")
    print("  2. Removal efficiency and pathways")
    print("  3. Stability of the numerical solution")
    print()
    print("Parameters being explored:")
    print("  - Biodegradation half-life (HalfBio)")
    print("  - Sorption coefficient (Kd)")
    print("  - Volatilization rate (Kvol)")
    print("="*70)

    explorer = MassBalanceExplorer()

    print(f"\nResults will be saved to: {explorer.figures_dir}")
    print(f"CSV data will be saved to: {explorer.results_dir}")
    print()

    # Menu for user selection
    print("\nSelect analysis to run:")
    print("  1. Biodegradation half-life sweep")
    print("  2. Sorption coefficient sweep")
    print("  3. Volatilization rate sweep")
    print("  4. Degradation-sorption interaction (2D)")
    print("  5. Run all analyses (comprehensive)")
    print("  0. Exit")

    choice = input("\nEnter choice (0-5): ").strip()

    if choice == '1':
        explore_degradation_rate(explorer)
    elif choice == '2':
        explore_sorption_coefficient(explorer)
    elif choice == '3':
        explore_volatilization_rate(explorer)
    elif choice == '4':
        explore_degradation_sorption_interaction(explorer)
    elif choice == '5':
        print("\n" + "="*70)
        print("RUNNING COMPREHENSIVE ANALYSIS")
        print("="*70)
        print("\nThis will take several minutes...")

        explore_degradation_rate(explorer)
        explore_sorption_coefficient(explorer)
        explore_volatilization_rate(explorer)
        explore_degradation_sorption_interaction(explorer)

        print("\n" + "="*70)
        print("COMPREHENSIVE ANALYSIS COMPLETE")
        print("="*70)
        print(f"\nAll results saved to:")
        print(f"  Figures: {explorer.figures_dir}")
        print(f"  Data:    {explorer.results_dir}")
    elif choice == '0':
        print("\nExiting...")
        return
    else:
        print("\nInvalid choice. Exiting...")
        return

    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70)
    print("\nCheck the generated plots and CSV files for detailed results.")

    # Show plots if running interactively
    show_plots = input("\nDisplay plots now? (y/n): ").strip().lower()
    if show_plots == 'y':
        plt.show()


if __name__ == '__main__':
    main()
