"""
Comprehensive Parameter Sensitivity Study
Runs n-sample sensitivity analysis for all contaminant-media pairs

Author: MPiRe Team
Date: 2025-12-01
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
import argparse
import json
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from tools.sensitivity.parameter_sensitivity_analyzer import ParameterSensitivityAnalyzer
from tools.sensitivity.sensitivity_test_runner import SensitivityTestRunner


class ComprehensiveSensitivityStudy:
    """
    Orchestrates sensitivity analysis across all contaminant-media pairs
    """

    def __init__(self,
                 params_file: str,
                 n_samples: int = 50,
                 include_extreme_cases: bool = True):
        """
        Initialize comprehensive study.

        Args:
            params_file: Path to contaminant parameters Excel file
            n_samples: Number of LHS samples per contaminant-media pair
            include_extreme_cases: Whether to include extreme corner cases
        """
        self.params_file = params_file
        self.n_samples = n_samples
        self.include_extreme_cases = include_extreme_cases

        self.analyzer = ParameterSensitivityAnalyzer(params_file)
        self.df = pd.read_excel(params_file, sheet_name='Parameter Summary')

        self.output_dir = Path('tools/sensitivity/test_matrices/comprehensive')
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.results_dir = Path('outputs/sensitivity/comprehensive')
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def get_all_contaminant_media_pairs(self,
                                       min_parameters: int = 3) -> list:
        """
        Extract all unique contaminant-media pairs from database.

        Args:
            min_parameters: Minimum number of parameters required for inclusion

        Returns:
            List of (contaminant, media) tuples
        """
        # Get unique pairs that have key parameters
        key_params = ['Kd', 'alfak', 'halfbio', 'Kvol']

        pairs = []
        for contaminant in self.df['Contaminant'].unique():
            if pd.isna(contaminant):
                continue

            for media in self.df['Media'].unique():
                if pd.isna(media):
                    continue

                # Check if this pair has enough parameters
                pair_data = self.df[
                    (self.df['Contaminant'] == contaminant) &
                    (self.df['Media'] == media) &
                    (self.df['Parameter'].isin(key_params))
                ]

                if len(pair_data) >= min_parameters:
                    pairs.append((contaminant, media))

        return sorted(set(pairs))

    def generate_all_test_matrices(self,
                                   pairs_subset: list = None,
                                   overwrite: bool = False) -> dict:
        """
        Generate test matrices for all contaminant-media pairs.

        Args:
            pairs_subset: Optional list of specific (contaminant, media) tuples to process
            overwrite: Whether to overwrite existing matrices

        Returns:
            Dictionary mapping (contaminant, media) to list of matrix files
        """
        if pairs_subset is None:
            pairs = self.get_all_contaminant_media_pairs()
        else:
            pairs = pairs_subset

        print("=" * 80)
        print("GENERATING TEST MATRICES FOR ALL CONTAMINANT-MEDIA PAIRS")
        print("=" * 80)
        print(f"\nTotal pairs to process: {len(pairs)}")
        print(f"Samples per pair: {self.n_samples} (LHS)")
        if self.include_extreme_cases:
            print(f"Plus extreme cases for each pair")
        print()

        generated_matrices = {}
        failed = []

        for idx, (contaminant, media) in enumerate(pairs, 1):
            print(f"\n[{idx}/{len(pairs)}] Processing: {contaminant} + {media}")

            # Create safe filename
            safe_contam = contaminant.replace('[', '').replace(']', '').replace('/', '_')
            safe_media = media.replace(' ', '_')
            base_name = f"{safe_contam}_{safe_media}"

            matrix_files = []

            try:
                # Generate LHS matrix
                lhs_file = self.output_dir / f"{base_name}_lhs_n{self.n_samples}.csv"

                if not lhs_file.exists() or overwrite:
                    lhs_matrix = self.analyzer.create_test_matrix_for_contaminant(
                        contaminant=contaminant,
                        media=media,
                        n_samples=self.n_samples
                    )

                    if len(lhs_matrix) > 0:
                        self.analyzer.save_test_matrix(
                            lhs_matrix,
                            str(lhs_file),
                            metadata={
                                'contaminant': contaminant,
                                'media': media,
                                'sampling_method': 'Latin Hypercube',
                                'n_samples': self.n_samples,
                                'generated_at': datetime.now().isoformat()
                            }
                        )
                        matrix_files.append(str(lhs_file))
                        print(f"  ✓ Generated LHS matrix: {lhs_file.name}")
                    else:
                        print(f"  ⚠️  No LHS samples generated (insufficient parameters)")
                else:
                    matrix_files.append(str(lhs_file))
                    print(f"  ✓ LHS matrix exists: {lhs_file.name}")

                # Generate extreme cases matrix
                if self.include_extreme_cases:
                    extreme_file = self.output_dir / f"{base_name}_extreme_cases.csv"

                    if not extreme_file.exists() or overwrite:
                        extreme_matrix = self.analyzer.create_extreme_cases_matrix(
                            contaminant=contaminant,
                            media=media
                        )

                        if len(extreme_matrix) > 0:
                            self.analyzer.save_test_matrix(
                                extreme_matrix,
                                str(extreme_file),
                                metadata={
                                    'contaminant': contaminant,
                                    'media': media,
                                    'sampling_method': 'Extreme cases',
                                    'description': 'Min/max corners and single-parameter extremes',
                                    'generated_at': datetime.now().isoformat()
                                }
                            )
                            matrix_files.append(str(extreme_file))
                            print(f"  ✓ Generated extreme cases: {extreme_file.name}")
                        else:
                            print(f"  ⚠️  No extreme cases generated")
                    else:
                        matrix_files.append(str(extreme_file))
                        print(f"  ✓ Extreme cases exist: {extreme_file.name}")

                generated_matrices[(contaminant, media)] = matrix_files

            except Exception as e:
                print(f"  ❌ Failed: {str(e)}")
                failed.append((contaminant, media, str(e)))

        # Summary
        print("\n" + "=" * 80)
        print("MATRIX GENERATION SUMMARY")
        print("=" * 80)
        print(f"Successful: {len(generated_matrices)}/{len(pairs)} pairs")
        print(f"Failed: {len(failed)} pairs")

        if failed:
            print("\nFailed pairs:")
            for contam, med, error in failed:
                print(f"  - {contam} + {med}: {error}")

        # Save summary
        summary = {
            'timestamp': datetime.now().isoformat(),
            'n_samples': self.n_samples,
            'include_extreme_cases': self.include_extreme_cases,
            'total_pairs': len(pairs),
            'successful': len(generated_matrices),
            'failed': len(failed),
            'pairs': {
                f"{c}_{m}": files
                for (c, m), files in generated_matrices.items()
            }
        }

        summary_file = self.output_dir / 'generation_summary.json'
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)

        print(f"\n✅ Summary saved: {summary_file}")

        return generated_matrices

    def run_all_tests(self,
                     matrix_dict: dict = None,
                     max_parallel: int = 1) -> pd.DataFrame:
        """
        Run sensitivity tests for all generated matrices.

        Args:
            matrix_dict: Dictionary from generate_all_test_matrices()
                        If None, will scan output_dir for matrices
            max_parallel: Number of parallel test runs (currently only 1 supported)

        Returns:
            Combined results DataFrame
        """
        if matrix_dict is None:
            # Scan for existing matrices
            matrix_files = list(self.output_dir.glob("*_lhs_*.csv"))
            if self.include_extreme_cases:
                matrix_files.extend(list(self.output_dir.glob("*_extreme_*.csv")))
        else:
            matrix_files = []
            for files_list in matrix_dict.values():
                matrix_files.extend([Path(f) for f in files_list])

        print("=" * 80)
        print("RUNNING SENSITIVITY TESTS FOR ALL PAIRS")
        print("=" * 80)
        print(f"\nTotal test matrices: {len(matrix_files)}\n")

        all_results = []

        for idx, matrix_file in enumerate(matrix_files, 1):
            print(f"\n[{idx}/{len(matrix_files)}] Testing: {matrix_file.name}")

            # Create output directory for this test
            output_name = matrix_file.stem
            test_output_dir = self.results_dir / output_name

            try:
                # Run tests
                runner = SensitivityTestRunner(
                    test_matrix_file=str(matrix_file),
                    output_dir=str(test_output_dir)
                )

                results_df = runner.run_all_tests(verbose=False)
                runner.save_results(results_df)

                # Add to combined results
                results_df['matrix_file'] = matrix_file.name
                all_results.append(results_df)

                # Print quick summary
                successful = len(results_df[results_df['status'] == 'success'])
                print(f"  ✓ Completed: {successful}/{len(results_df)} tests successful")

            except Exception as e:
                print(f"  ❌ Failed: {str(e)}")

        # Combine all results
        if all_results:
            combined_df = pd.concat(all_results, ignore_index=True)

            # Save combined results
            combined_file = self.results_dir / 'all_results_combined.csv'
            combined_df.to_csv(combined_file, index=False)
            print(f"\n✅ Combined results saved: {combined_file}")

            return combined_df
        else:
            print("\n⚠️  No results to combine")
            return pd.DataFrame()

    def generate_summary_report(self, results_df: pd.DataFrame):
        """
        Generate summary report across all contaminant-media pairs.

        Args:
            results_df: Combined results from run_all_tests()
        """
        report_file = self.results_dir / 'comprehensive_summary_report.txt'

        with open(report_file, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write("COMPREHENSIVE SENSITIVITY ANALYSIS SUMMARY\n")
            f.write("=" * 80 + "\n\n")

            f.write(f"Generated: {datetime.now()}\n")
            f.write(f"Total tests: {len(results_df)}\n\n")

            # Overall statistics
            f.write("=" * 80 + "\n")
            f.write("OVERALL STATISTICS\n")
            f.write("=" * 80 + "\n\n")

            successful = results_df[results_df['status'] == 'success']

            f.write(f"Successful tests: {len(successful)}/{len(results_df)}\n")
            f.write(f"Success rate: {len(successful)/len(results_df)*100:.1f}%\n\n")

            if len(successful) > 0:
                f.write(f"Mass Balance Error (%):\n")
                f.write(f"  Mean: {successful['mass_balance_error_pct'].mean():.4f}\n")
                f.write(f"  Std:  {successful['mass_balance_error_pct'].std():.4f}\n")
                f.write(f"  Max:  {successful['mass_balance_error_pct'].max():.4f}\n\n")

                f.write(f"Removal Efficiency (%):\n")
                f.write(f"  Mean: {successful['removal_efficiency_pct'].mean():.2f}\n")
                f.write(f"  Std:  {successful['removal_efficiency_pct'].std():.2f}\n")
                f.write(f"  Range: {successful['removal_efficiency_pct'].min():.2f} - {successful['removal_efficiency_pct'].max():.2f}\n\n")

            # By contaminant
            f.write("=" * 80 + "\n")
            f.write("RESULTS BY CONTAMINANT\n")
            f.write("=" * 80 + "\n\n")

            for contaminant in successful['contaminant'].unique():
                contam_data = successful[successful['contaminant'] == contaminant]
                f.write(f"\n{contaminant}:\n")
                f.write(f"  Tests: {len(contam_data)}\n")
                f.write(f"  Avg MB Error: {contam_data['mass_balance_error_pct'].mean():.4f}%\n")
                f.write(f"  Avg Removal: {contam_data['removal_efficiency_pct'].mean():.2f}%\n")

            # Problematic cases
            f.write("\n" + "=" * 80 + "\n")
            f.write("PROBLEMATIC CASES (MB Error > 1%)\n")
            f.write("=" * 80 + "\n\n")

            problematic = successful[successful['mass_balance_error_pct'] > 1.0]
            f.write(f"Found {len(problematic)} problematic cases\n\n")

            if len(problematic) > 0:
                top_10 = problematic.nlargest(10, 'mass_balance_error_pct')
                f.write("Top 10 worst cases:\n\n")
                for idx, row in top_10.iterrows():
                    f.write(f"{row['contaminant']} + {row['media']}:\n")
                    f.write(f"  Kd={row['Kd']:.2e}, MB Error={row['mass_balance_error_pct']:.2f}%\n")

        print(f"\n✅ Summary report saved: {report_file}")


def main():
    parser = argparse.ArgumentParser(
        description='Comprehensive sensitivity analysis for all contaminant-media pairs'
    )
    parser.add_argument(
        '--n-samples',
        type=int,
        default=50,
        help='Number of LHS samples per pair (default: 50)'
    )
    parser.add_argument(
        '--no-extreme',
        action='store_true',
        help='Skip extreme case generation'
    )
    parser.add_argument(
        '--generate-only',
        action='store_true',
        help='Only generate matrices, do not run tests'
    )
    parser.add_argument(
        '--run-only',
        action='store_true',
        help='Only run tests on existing matrices'
    )
    parser.add_argument(
        '--pairs',
        nargs='+',
        help='Specific contaminant-media pairs to process (format: "Atrazine,GAC" "Copper,Base")'
    )

    args = parser.parse_args()

    # Initialize study
    params_file = 'data/parameters/MPiRe contam summary v050825.xlsx'
    study = ComprehensiveSensitivityStudy(
        params_file=params_file,
        n_samples=args.n_samples,
        include_extreme_cases=not args.no_extreme
    )

    # Parse specific pairs if provided
    pairs_subset = None
    if args.pairs:
        pairs_subset = []
        for pair_str in args.pairs:
            contam, media = pair_str.split(',')
            pairs_subset.append((contam.strip(), media.strip()))
        print(f"Processing {len(pairs_subset)} specific pairs")

    # Generate matrices
    if not args.run_only:
        matrix_dict = study.generate_all_test_matrices(
            pairs_subset=pairs_subset,
            overwrite=False
        )
    else:
        matrix_dict = None

    # Run tests
    if not args.generate_only:
        results_df = study.run_all_tests(matrix_dict=matrix_dict)

        if len(results_df) > 0:
            study.generate_summary_report(results_df)


if __name__ == '__main__':
    main()
