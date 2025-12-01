"""
Automated Test Runner for Parameter Sensitivity Analysis

Executes MPiRe model with different parameter combinations from test matrices
and collects performance metrics for analysis.

Author: MPiRe Team
Date: 2025-12-01
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
import warnings
from typing import Dict, List
import json
from datetime import datetime
import subprocess

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from project_paths import OUTPUT_DIR, DATA_DIR


class SensitivityTestRunner:
    """
    Executes sensitivity analysis by running model with parameter variations.
    """

    def __init__(self,
                 test_matrix_file: str,
                 output_dir: str = None):
        """
        Initialize test runner.

        Args:
            test_matrix_file: Path to CSV with test parameter combinations
            output_dir: Directory for results (default: create timestamped dir)
        """
        self.test_matrix = pd.read_csv(test_matrix_file)
        self.test_matrix_file = test_matrix_file

        if output_dir is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_dir = f'./sensitivity_results_{timestamp}'

        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.results = []

    def write_contam_file(self, Kd, alfak, halfbio, Kvol, Dm=7.2e-10):
        """Write contaminant parameters to contam.txt"""
        contam_file = DATA_DIR / 'inputs' / 'contam.txt'

        lines = [
            f"{halfbio}\n",    # Half-life (days)
            f"{Kd}\n",         # Partition coefficient (L/kg)
            f"{alfak}\n",      # Kinetic sorption rate (1/s)
            f"0.0\n",          # cpBack (mg/L)
            f"0.0\n",          # skBack (mg/kg)
            f"{Kvol}\n",       # Volatilization rate (1/day)
            f"0.0\n",          # Imax (plant uptake)
            f"0.0\n",          # Km
            f"{Dm}\n"          # Molecular diffusivity (m2/s)
        ]

        with open(contam_file, 'w') as f:
            f.writelines(lines)

    def run_single_test(self,
                       test_params: Dict,
                       test_id: int) -> Dict:
        """
        Run model with single parameter combination.

        Args:
            test_params: Dictionary with parameter values
            test_id: Unique test identifier

        Returns:
            Dictionary with results
        """
        try:
            # Extract parameters
            contaminant = test_params.get('contaminant', 'Test')
            media = test_params.get('media', 'Base')
            Kd = test_params.get('Kd', 200.0)
            alfak = test_params.get('alfak', 0.0)
            halfbio = test_params.get('halfbio', 1000.0)
            Kvol = test_params.get('Kvol', 0.0)

            # Write parameters to contam.txt
            self.write_contam_file(Kd, alfak, halfbio, Kvol)

            # Run hydraulics (needed for transport)
            result_hydro = subprocess.run(
                ['python3', 'core/hydraulics.py'],
                cwd=project_root,
                capture_output=True,
                text=True,
                timeout=60
            )

            if result_hydro.returncode != 0:
                return {
                    'test_id': test_id,
                    'contaminant': contaminant,
                    'media': media,
                    'Kd': Kd,
                    'alfak': alfak,
                    'halfbio': halfbio,
                    'Kvol': Kvol,
                    'mass_balance_error_pct': np.nan,
                    'removal_efficiency_pct': np.nan,
                    'mass_stored_mg': np.nan,
                    'mass_overflow_mg': np.nan,
                    'mass_input_mg': np.nan,
                    'status': 'failed',
                    'error': f'Hydraulics failed: {result_hydro.stderr[:200]}'
                }

            # Run transport
            result_transport = subprocess.run(
                ['python3', 'core/transport.py'],
                cwd=project_root,
                capture_output=True,
                text=True,
                timeout=120
            )

            if result_transport.returncode != 0:
                return {
                    'test_id': test_id,
                    'contaminant': contaminant,
                    'media': media,
                    'Kd': Kd,
                    'alfak': alfak,
                    'halfbio': halfbio,
                    'Kvol': Kvol,
                    'mass_balance_error_pct': np.nan,
                    'removal_efficiency_pct': np.nan,
                    'mass_stored_mg': np.nan,
                    'mass_overflow_mg': np.nan,
                    'mass_input_mg': np.nan,
                    'status': 'failed',
                    'error': f'Transport failed: {result_transport.stderr[:200]}'
                }

            # Count warnings in output
            num_warnings = result_transport.stdout.count('RuntimeWarning')

            # Read results from mass_balance_summary.csv
            mb_file = OUTPUT_DIR / 'mass_balance_summary.csv'
            if not mb_file.exists():
                raise FileNotFoundError(f"Mass balance file not found: {mb_file}")

            mb_df = pd.read_csv(mb_file)

            # Extract metrics
            total_in = mb_df['total_mass_in_mg'].values[0]
            mass_stored = mb_df['mass_stored_mg'].values[0]
            mass_overflow = mb_df['mass_out_overflow_mg'].values[0]
            mass_pipe = mb_df['mass_out_pipe_mg'].values[0]
            mass_balance_error = abs(mb_df['mass_balance_error_pct'].values[0])

            # Calculate removal efficiency
            cumulative_effluent = mass_overflow + mass_pipe
            removal_efficiency = ((total_in - cumulative_effluent) / total_in * 100) if total_in > 0 else 0

            return {
                'test_id': test_id,
                'contaminant': contaminant,
                'media': media,
                'Kd': Kd,
                'alfak': alfak,
                'halfbio': halfbio,
                'Kvol': Kvol,
                'mass_balance_error_pct': mass_balance_error,
                'removal_efficiency_pct': removal_efficiency,
                'mass_stored_mg': mass_stored,
                'mass_overflow_mg': mass_overflow,
                'mass_input_mg': total_in,
                'num_warnings': num_warnings,
                'status': 'success'
            }

        except Exception as e:
            return {
                'test_id': test_id,
                'contaminant': test_params.get('contaminant', 'Unknown'),
                'media': test_params.get('media', 'Unknown'),
                'Kd': test_params.get('Kd', np.nan),
                'alfak': test_params.get('alfak', np.nan),
                'halfbio': test_params.get('halfbio', np.nan),
                'Kvol': test_params.get('Kvol', np.nan),
                'mass_balance_error_pct': np.nan,
                'removal_efficiency_pct': np.nan,
                'mass_stored_mg': np.nan,
                'mass_overflow_mg': np.nan,
                'mass_input_mg': np.nan,
                'status': 'failed',
                'error': str(e)
            }

    def run_all_tests(self, verbose: bool = True) -> pd.DataFrame:
        """
        Run all tests in test matrix.

        Args:
            verbose: Print progress updates

        Returns:
            DataFrame with all results
        """
        n_tests = len(self.test_matrix)

        if verbose:
            print("=" * 80)
            print("RUNNING SENSITIVITY ANALYSIS")
            print("=" * 80)
            print(f"\nTest matrix: {self.test_matrix_file}")
            print(f"Number of tests: {n_tests}")
            print(f"Output directory: {self.output_dir}\n")

        for idx, row in self.test_matrix.iterrows():
            if verbose and idx % 10 == 0:
                print(f"Progress: {idx}/{n_tests} ({idx/n_tests*100:.1f}%)")

            result = self.run_single_test(row.to_dict(), test_id=idx)
            self.results.append(result)

        if verbose:
            print(f"Progress: {n_tests}/{n_tests} (100.0%)")
            print("\n✅ All tests completed!")

        results_df = pd.DataFrame(self.results)
        return results_df

    def save_results(self, results_df: pd.DataFrame):
        """
        Save results to CSV and generate summary.

        Args:
            results_df: DataFrame with test results
        """
        # Save detailed results
        results_file = self.output_dir / 'detailed_results.csv'
        results_df.to_csv(results_file, index=False)
        print(f"\n✅ Detailed results saved: {results_file}")

        # Generate summary statistics
        summary = {
            'test_matrix_file': str(self.test_matrix_file),
            'n_tests': len(results_df),
            'n_success': len(results_df[results_df['status'] == 'success']),
            'n_failed': len(results_df[results_df['status'] == 'failed']),
            'mass_balance_error': {
                'mean': float(results_df['mass_balance_error_pct'].mean()),
                'std': float(results_df['mass_balance_error_pct'].std()),
                'min': float(results_df['mass_balance_error_pct'].min()),
                'max': float(results_df['mass_balance_error_pct'].max())
            },
            'removal_efficiency': {
                'mean': float(results_df['removal_efficiency_pct'].mean()),
                'std': float(results_df['removal_efficiency_pct'].std()),
                'min': float(results_df['removal_efficiency_pct'].min()),
                'max': float(results_df['removal_efficiency_pct'].max())
            },
            'timestamp': datetime.now().isoformat()
        }

        # Save summary
        summary_file = self.output_dir / 'summary.json'
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        print(f"✅ Summary saved: {summary_file}")

    def print_summary(self, results_df: pd.DataFrame):
        """
        Print summary of results.

        Args:
            results_df: DataFrame with test results
        """
        print("\n" + "=" * 80)
        print("SENSITIVITY ANALYSIS SUMMARY")
        print("=" * 80)

        successful = results_df[results_df['status'] == 'success']
        failed = results_df[results_df['status'] == 'failed']

        print(f"\nTests completed: {len(results_df)}")
        print(f"  Successful: {len(successful)}")
        print(f"  Failed: {len(failed)}")

        if len(successful) > 0:
            print(f"\nMass Balance Error:")
            print(f"  Mean: {successful['mass_balance_error_pct'].mean():.6f}%")
            print(f"  Std:  {successful['mass_balance_error_pct'].std():.6f}%")
            print(f"  Min:  {successful['mass_balance_error_pct'].min():.6f}%")
            print(f"  Max:  {successful['mass_balance_error_pct'].max():.6f}%")

            print(f"\nRemoval Efficiency:")
            print(f"  Mean: {successful['removal_efficiency_pct'].mean():.2f}%")
            print(f"  Std:  {successful['removal_efficiency_pct'].std():.2f}%")
            print(f"  Min:  {successful['removal_efficiency_pct'].min():.2f}%")
            print(f"  Max:  {successful['removal_efficiency_pct'].max():.2f}%")

            print(f"\nWarnings:")
            print(f"  Total: {successful['num_warnings'].sum()}")
            print(f"  Tests with warnings: {len(successful[successful['num_warnings'] > 0])}")

        # Flag concerning cases
        if len(successful) > 0:
            high_error = successful[successful['mass_balance_error_pct'] > 1.0]
            if len(high_error) > 0:
                print(f"\n⚠️  {len(high_error)} tests with mass balance error > 1%")

            negative_removal = successful[successful['removal_efficiency_pct'] < 0]
            if len(negative_removal) > 0:
                print(f"⚠️  {len(negative_removal)} tests with negative removal efficiency")


def main():
    """Example usage"""

    # Test with Atrazine + GAC extreme cases
    test_matrix_file = '/home/user/MPiRe2/tools/sensitivity/test_matrices/atrazine_gac_extreme_cases.csv'

    print("=" * 80)
    print("SENSITIVITY TEST RUNNER - EXAMPLE")
    print("=" * 80)

    runner = SensitivityTestRunner(
        test_matrix_file=test_matrix_file,
        output_dir='/home/user/MPiRe2/outputs/sensitivity/atrazine_gac_extreme'
    )

    # Run tests
    results_df = runner.run_all_tests(verbose=True)

    # Save results
    runner.save_results(results_df)

    # Print summary
    runner.print_summary(results_df)


if __name__ == '__main__':
    main()
