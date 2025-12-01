#!/usr/bin/env python3
"""
Parameter Sweep: Test MPiRe Model Across Contaminant Range

Tests model performance across a range of contaminant properties:
- Mobile (low Kd): Nitrate, Atrazine
- Moderate (medium Kd): Copper, Nickel, Zinc
- Immobile (high Kd): Lead, Pyrene, Benzo[a]pyrene

Usage:
    python3 tools/comparison/run_parameter_sweep.py --quick      # 3 test cases
    python3 tools/comparison/run_parameter_sweep.py --standard   # 9 test cases
    python3 tools/comparison/run_parameter_sweep.py --full       # 17 contaminants
"""

import sys
import os
import time
import numpy as np
import pandas as pd
from pathlib import Path
import argparse
import subprocess

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from project_paths import OUTPUT_DIR, DATA_DIR


# Contaminant test matrix
CONTAMINANTS = {
    'mobile': {
        'Nitrate': {'Kd': 0.5, 't_half': 1e10, 'Kvol': 0, 'alfak': 0, 'Dm': 1.9e-9},
        'Atrazine': {'Kd': 2.8, 't_half': 60, 'Kvol': 0, 'alfak': 0.00255, 'Dm': 6e-10},
    },
    'moderate': {
        'Copper': {'Kd': 200, 't_half': 1e10, 'Kvol': 0, 'alfak': 0.00255, 'Dm': 7.2e-10},
        'Nickel': {'Kd': 79.77, 't_half': 1e10, 'Kvol': 0, 'alfak': 0.00255, 'Dm': 6.7e-10},
        'Zinc': {'Kd': 230, 't_half': 1e10, 'Kvol': 0, 'alfak': 0.00255, 'Dm': 7.0e-10},
    },
    'immobile': {
        'Lead': {'Kd': 800, 't_half': 1e10, 'Kvol': 0, 'alfak': 0.00255, 'Dm': 9.45e-10},
        'Pyrene': {'Kd': 9300, 't_half': 393, 'Kvol': 0, 'alfak': 0.00255, 'Dm': 7.0e-10},
        'Benzo[a]pyrene': {'Kd': 19000, 't_half': 1230, 'Kvol': 0, 'alfak': 0.00255, 'Dm': 5.3e-10},
    }
}


class ParameterSweep:
    """Run model across range of contaminant parameters"""

    def __init__(self, test_level='quick'):
        self.test_level = test_level
        self.results = []
        self.output_dir = OUTPUT_DIR / 'parameter_sweep'
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Select test cases based on level
        if test_level == 'quick':
            self.test_cases = {
                'Nitrate': CONTAMINANTS['mobile']['Nitrate'],
                'Copper': CONTAMINANTS['moderate']['Copper'],
                'Lead': CONTAMINANTS['immobile']['Lead']
            }
        elif test_level == 'standard':
            self.test_cases = {}
            for category in CONTAMINANTS.values():
                self.test_cases.update(category)
        elif test_level == 'full':
            # Full 17-contaminant matrix (to be implemented)
            print("⚠️  Full test matrix not yet implemented. Using standard instead.")
            self.test_cases = {}
            for category in CONTAMINANTS.values():
                self.test_cases.update(category)

    def write_contam_file(self, contaminant_name, params):
        """Write contaminant parameters to contam.txt"""
        contam_file = DATA_DIR / 'inputs' / 'contam.txt'

        # Format: t_half, Kd, alfak, cpBack, skBack, Kvol, Imax, Km, Dm
        lines = [
            f"{params['t_half']}\n",      # Half-life (days)
            f"{params['Kd']}\n",          # Partition coefficient (L/kg)
            f"{params['alfak']}\n",       # Kinetic sorption rate (1/s)
            f"0.0\n",                     # cpBack (mg/L)
            f"0.0\n",                     # skBack (mg/kg)
            f"{params['Kvol']}\n",        # Volatilization rate (1/s)
            f"0.0\n",                     # Imax (plant uptake)
            f"0.0\n",                     # Km
            f"{params['Dm']}\n"           # Molecular diffusivity (m2/s)
        ]

        with open(contam_file, 'w') as f:
            f.writelines(lines)

        print(f"  ✓ Wrote parameters for {contaminant_name} (Kd={params['Kd']} L/kg)")

    def run_model(self, contaminant_name):
        """Run hydraulics + transport for given contaminant"""
        print(f"\n{'='*80}")
        print(f"Running: {contaminant_name}")
        print(f"{'='*80}")

        # Run hydraulics
        start_time = time.time()
        result_hydro = subprocess.run(
            ['python3', 'core/hydraulics.py'],
            cwd=project_root,
            capture_output=True,
            text=True
        )

        if result_hydro.returncode != 0:
            print(f"❌ Hydraulics failed for {contaminant_name}")
            print(result_hydro.stderr)
            return None

        hydro_time = time.time() - start_time
        print(f"  ✓ Hydraulics: {hydro_time:.2f}s")

        # Run transport
        start_time = time.time()
        result_transport = subprocess.run(
            ['python3', 'core/transport.py'],
            cwd=project_root,
            capture_output=True,
            text=True
        )

        if result_transport.returncode != 0:
            print(f"❌ Transport failed for {contaminant_name}")
            print(result_transport.stderr)
            return None

        transport_time = time.time() - start_time
        print(f"  ✓ Transport: {transport_time:.2f}s")

        # Parse results
        try:
            mb_df = pd.read_csv(OUTPUT_DIR / 'mass_balance_summary.csv')

            # Calculate percentages
            total_in = mb_df['total_mass_in_mg'].values[0]
            overflow_mg = mb_df['mass_out_overflow_mg'].values[0]
            pipe_mg = mb_df['mass_out_pipe_mg'].values[0]
            overflow_pct = (overflow_mg / total_in) * 100 if total_in > 0 else 0
            pipe_pct = (pipe_mg / total_in) * 100 if total_in > 0 else 0

            results = {
                'contaminant': contaminant_name,
                'Kd': self.test_cases[contaminant_name]['Kd'],
                't_half': self.test_cases[contaminant_name]['t_half'],
                'removal_efficiency': mb_df['removal_efficiency_percent'].values[0],
                'mass_balance_error': mb_df['mass_balance_error_closure_percent'].values[0],
                'overflow_pct': overflow_pct,
                'pipe_pct': pipe_pct,
                'biodeg_mg': mb_df['mass_biodegraded_mg'].values[0],
                'volatilized_mg': mb_df['mass_volatilized_mg'].values[0],
                'runtime_s': hydro_time + transport_time
            }

            print(f"\n  Results:")
            print(f"    Removal:      {results['removal_efficiency']:.2f}%")
            print(f"    Mass Balance: {results['mass_balance_error']:.4f}%")
            print(f"    Overflow:     {results['overflow_pct']:.2f}%")

            return results

        except Exception as e:
            print(f"❌ Failed to parse results: {e}")
            return None

    def run_sweep(self):
        """Run all test cases"""
        print("\n" + "="*80)
        print(f"Parameter Sweep: {self.test_level.upper()} test matrix")
        print(f"Number of test cases: {len(self.test_cases)}")
        print("="*80)

        for i, (contaminant, params) in enumerate(self.test_cases.items(), 1):
            print(f"\n[{i}/{len(self.test_cases)}] Testing: {contaminant}")

            # Write contaminant parameters
            self.write_contam_file(contaminant, params)

            # Run model
            results = self.run_model(contaminant)

            if results:
                self.results.append(results)

        # Save results
        self.save_results()

    def save_results(self):
        """Save sweep results to CSV"""
        if not self.results:
            print("\n⚠️  No results to save")
            return

        results_df = pd.DataFrame(self.results)

        # Save CSV
        csv_file = self.output_dir / f'parameter_sweep_{self.test_level}.csv'
        results_df.to_csv(csv_file, index=False)
        print(f"\n✓ Results saved to: {csv_file}")

        # Generate summary
        summary_file = self.output_dir / f'parameter_sweep_{self.test_level}_summary.txt'
        with open(summary_file, 'w') as f:
            f.write("="*80 + "\n")
            f.write(f"Parameter Sweep Summary ({self.test_level.upper()})\n")
            f.write("="*80 + "\n\n")

            f.write(f"Test Cases: {len(self.results)}\n")
            f.write(f"Total Runtime: {results_df['runtime_s'].sum():.2f} seconds\n\n")

            f.write("Results by Kd:\n")
            f.write("-" * 80 + "\n")
            f.write(f"{'Contaminant':<20} {'Kd (L/kg)':<15} {'Removal (%)':<15} {'MB Error (%)':<15}\n")
            f.write("-" * 80 + "\n")

            for _, row in results_df.sort_values('Kd').iterrows():
                f.write(f"{row['contaminant']:<20} {row['Kd']:<15.1f} {row['removal_efficiency']:<15.2f} {row['mass_balance_error']:<15.4f}\n")

            f.write("\n" + "="*80 + "\n")
            f.write("Key Findings:\n")
            f.write("="*80 + "\n")

            # Mobile vs immobile comparison
            mobile = results_df[results_df['Kd'] < 10]
            immobile = results_df[results_df['Kd'] > 100]

            if len(mobile) > 0:
                f.write(f"\nMobile Pollutants (Kd < 10):\n")
                f.write(f"  Average Removal: {mobile['removal_efficiency'].mean():.2f}%\n")
                f.write(f"  Average Overflow: {mobile['overflow_pct'].mean():.2f}%\n")

            if len(immobile) > 0:
                f.write(f"\nImmobile Pollutants (Kd > 100):\n")
                f.write(f"  Average Removal: {immobile['removal_efficiency'].mean():.2f}%\n")
                f.write(f"  Average Overflow: {immobile['overflow_pct'].mean():.2f}%\n")

            f.write(f"\nMass Balance Performance:\n")
            f.write(f"  All cases: {results_df['mass_balance_error'].max():.4f}% max error\n")
            f.write(f"  Average error: {results_df['mass_balance_error'].mean():.6f}%\n")

        print(f"✓ Summary saved to: {summary_file}")

        # Print to console
        print("\n" + "="*80)
        print("PARAMETER SWEEP COMPLETE")
        print("="*80)
        print(f"\n{'Contaminant':<20} {'Kd (L/kg)':<15} {'Removal (%)':<15} {'Overflow (%)':<15}")
        print("-" * 80)
        for _, row in results_df.sort_values('Kd').iterrows():
            print(f"{row['contaminant']:<20} {row['Kd']:<15.1f} {row['removal_efficiency']:<15.2f} {row['overflow_pct']:<15.2f}")


def main():
    parser = argparse.ArgumentParser(description='Run parameter sweep across contaminant range')
    parser.add_argument('--quick', action='store_true',
                       help='Quick test (3 cases: Nitrate, Copper, Lead)')
    parser.add_argument('--standard', action='store_true',
                       help='Standard test (9 cases: all categories)')
    parser.add_argument('--full', action='store_true',
                       help='Full test (17 contaminants)')

    args = parser.parse_args()

    # Default to quick if no option specified
    if args.full:
        test_level = 'full'
    elif args.standard:
        test_level = 'standard'
    else:
        test_level = 'quick'

    sweep = ParameterSweep(test_level=test_level)
    sweep.run_sweep()


if __name__ == '__main__':
    main()
