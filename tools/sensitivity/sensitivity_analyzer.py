"""
Sensitivity Analysis Results Analyzer

Analyzes results from parameter sensitivity tests to identify which parameters
most influence model performance.

Author: MPiRe Team
Date: 2025-12-01
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import List, Dict
import seaborn as sns


class SensitivityResultsAnalyzer:
    """
    Analyzes sensitivity test results and generates insights.
    """

    def __init__(self, results_file: str):
        """
        Initialize analyzer with results file.

        Args:
            results_file: Path to CSV with detailed results
        """
        self.results_df = pd.read_csv(results_file)
        self.results_file = results_file
        self.output_dir = Path(results_file).parent

    def calculate_sensitivity_indices(self,
                                      output_var: str = 'removal_efficiency_pct',
                                      input_params: List[str] = None) -> pd.DataFrame:
        """
        Calculate first-order sensitivity indices using variance-based analysis.

        Args:
            output_var: Output variable to analyze
            input_params: List of input parameters (default: Kd, alfak, halfbio, Kvol)

        Returns:
            DataFrame with sensitivity indices
        """
        if input_params is None:
            input_params = ['Kd', 'alfak', 'halfbio', 'Kvol']

        # Filter successful tests
        df = self.results_df[self.results_df['status'] == 'success'].copy()

        # Calculate total variance of output
        total_var = df[output_var].var()

        sensitivity_indices = []

        for param in input_params:
            if param not in df.columns:
                continue

            # Normalize parameter to [0, 1]
            param_min = df[param].min()
            param_max = df[param].max()

            if param_max == param_min:
                continue

            df[f'{param}_norm'] = (df[param] - param_min) / (param_max - param_min)

            # Calculate correlation
            correlation = df[[f'{param}_norm', output_var]].corr().iloc[0, 1]

            # Calculate partial variance contribution
            # Using squared correlation as approximation of first-order sensitivity
            S_i = correlation ** 2

            # Calculate Spearman rank correlation (for monotonicity)
            rank_corr = df[[param, output_var]].corr(method='spearman').iloc[0, 1]

            sensitivity_indices.append({
                'parameter': param,
                'sensitivity_index': S_i,
                'pearson_correlation': correlation,
                'spearman_correlation': rank_corr,
                'param_range': f"{param_min:.3e} to {param_max:.3e}"
            })

        si_df = pd.DataFrame(sensitivity_indices)
        si_df = si_df.sort_values('sensitivity_index', ascending=False)

        return si_df

    def calculate_parameter_ranges_impact(self,
                                         output_var: str = 'removal_efficiency_pct') -> pd.DataFrame:
        """
        Calculate how output varies across parameter ranges.

        Args:
            output_var: Output variable to analyze

        Returns:
            DataFrame with parameter impact analysis
        """
        df = self.results_df[self.results_df['status'] == 'success'].copy()

        param_cols = ['Kd', 'alfak', 'halfbio', 'Kvol']
        results = []

        for param in param_cols:
            if param not in df.columns:
                continue

            # Divide parameter range into quantiles
            df[f'{param}_quartile'] = pd.qcut(df[param], q=4, labels=['Q1', 'Q2', 'Q3', 'Q4'], duplicates='drop')

            # Calculate output statistics for each quartile
            grouped = df.groupby(f'{param}_quartile')[output_var].agg(['mean', 'std', 'min', 'max'])

            output_range = grouped['mean'].max() - grouped['mean'].min()
            output_std_max = grouped['std'].max()

            results.append({
                'parameter': param,
                'output_range': output_range,
                'output_std_max': output_std_max,
                'Q1_mean': grouped.loc['Q1', 'mean'] if 'Q1' in grouped.index else np.nan,
                'Q4_mean': grouped.loc['Q4', 'mean'] if 'Q4' in grouped.index else np.nan,
            })

        impact_df = pd.DataFrame(results)
        impact_df = impact_df.sort_values('output_range', ascending=False)

        return impact_df

    def identify_problematic_parameter_combinations(self,
                                                    mass_balance_threshold: float = 1.0) -> pd.DataFrame:
        """
        Identify parameter combinations that cause problems.

        Args:
            mass_balance_threshold: Threshold for flagging mass balance errors (%)

        Returns:
            DataFrame with problematic cases
        """
        df = self.results_df.copy()

        # Flag problems
        df['high_mb_error'] = df['mass_balance_error_pct'] > mass_balance_threshold
        df['has_warnings'] = df['num_warnings'] > 0
        df['failed'] = df['status'] == 'failed'

        df['is_problematic'] = df['high_mb_error'] | df['has_warnings'] | df['failed']

        problematic = df[df['is_problematic']].copy()

        if len(problematic) > 0:
            problematic = problematic.sort_values('mass_balance_error_pct', ascending=False)

        return problematic

    def generate_scatter_matrix(self,
                               output_file: str = None,
                               params: List[str] = None):
        """
        Generate scatter matrix showing parameter relationships.

        Args:
            output_file: Path to save figure (default: auto-generate)
            params: Parameters to include (default: all key params)
        """
        if params is None:
            params = ['Kd', 'alfak', 'halfbio', 'removal_efficiency_pct', 'mass_balance_error_pct']

        df = self.results_df[self.results_df['status'] == 'success'].copy()

        # Create figure
        fig, axes = plt.subplots(len(params), len(params), figsize=(16, 16))
        fig.suptitle('Parameter Sensitivity Scatter Matrix', fontsize=16, y=0.995)

        for i, param_y in enumerate(params):
            for j, param_x in enumerate(params):
                ax = axes[i, j]

                if i == j:
                    # Diagonal: histograms
                    ax.hist(df[param_x].dropna(), bins=20, edgecolor='black', alpha=0.7)
                    ax.set_ylabel('Count')
                else:
                    # Off-diagonal: scatter plots
                    ax.scatter(df[param_x], df[param_y], alpha=0.5, s=10)

                # Labels
                if i == len(params) - 1:
                    ax.set_xlabel(param_x, fontsize=8)
                else:
                    ax.set_xticklabels([])

                if j == 0:
                    ax.set_ylabel(param_y, fontsize=8)
                else:
                    ax.set_yticklabels([])

                ax.tick_params(labelsize=6)

        plt.tight_layout()

        if output_file is None:
            output_file = self.output_dir / 'scatter_matrix.png'

        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"✅ Scatter matrix saved: {output_file}")
        plt.close()

    def generate_sensitivity_report(self, output_file: str = None):
        """
        Generate comprehensive sensitivity analysis report.

        Args:
            output_file: Path to save report (default: auto-generate)
        """
        if output_file is None:
            output_file = self.output_dir / 'sensitivity_report.txt'

        with open(output_file, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write("PARAMETER SENSITIVITY ANALYSIS REPORT\n")
            f.write("=" * 80 + "\n\n")

            f.write(f"Results file: {self.results_file}\n")
            f.write(f"Generated: {pd.Timestamp.now()}\n\n")

            # Overall statistics
            f.write("=" * 80 + "\n")
            f.write("OVERALL STATISTICS\n")
            f.write("=" * 80 + "\n\n")

            successful = self.results_df[self.results_df['status'] == 'success']
            f.write(f"Total tests: {len(self.results_df)}\n")
            f.write(f"Successful: {len(successful)} ({len(successful)/len(self.results_df)*100:.1f}%)\n\n")

            # Sensitivity indices for removal efficiency
            f.write("=" * 80 + "\n")
            f.write("SENSITIVITY INDICES: REMOVAL EFFICIENCY\n")
            f.write("=" * 80 + "\n\n")

            si_removal = self.calculate_sensitivity_indices('removal_efficiency_pct')
            f.write(si_removal.to_string(index=False))
            f.write("\n\n")

            # Sensitivity indices for mass balance error
            f.write("=" * 80 + "\n")
            f.write("SENSITIVITY INDICES: MASS BALANCE ERROR\n")
            f.write("=" * 80 + "\n\n")

            si_mb = self.calculate_sensitivity_indices('mass_balance_error_pct')
            f.write(si_mb.to_string(index=False))
            f.write("\n\n")

            # Parameter range impacts
            f.write("=" * 80 + "\n")
            f.write("PARAMETER RANGE IMPACTS\n")
            f.write("=" * 80 + "\n\n")

            impact = self.calculate_parameter_ranges_impact('removal_efficiency_pct')
            f.write(impact.to_string(index=False))
            f.write("\n\n")

            # Problematic cases
            f.write("=" * 80 + "\n")
            f.write("PROBLEMATIC PARAMETER COMBINATIONS\n")
            f.write("=" * 80 + "\n\n")

            problematic = self.identify_problematic_parameter_combinations()
            f.write(f"Found {len(problematic)} problematic cases\n\n")

            if len(problematic) > 0:
                f.write("Top 10 worst cases:\n\n")
                top_problems = problematic.head(10)
                cols = ['test_id', 'Kd', 'alfak', 'halfbio', 'mass_balance_error_pct',
                       'removal_efficiency_pct', 'num_warnings']
                f.write(top_problems[cols].to_string(index=False))
                f.write("\n\n")

        print(f"✅ Sensitivity report saved: {output_file}")


def main():
    """Example usage"""

    results_file = '/home/user/MPiRe2/outputs/sensitivity/atrazine_gac_extreme/detailed_results.csv'

    if not Path(results_file).exists():
        print(f"Results file not found: {results_file}")
        print("Run sensitivity_test_runner.py first to generate results.")
        return

    print("=" * 80)
    print("SENSITIVITY RESULTS ANALYZER - EXAMPLE")
    print("=" * 80)

    analyzer = SensitivityResultsAnalyzer(results_file)

    # Calculate sensitivity indices
    print("\nCalculating sensitivity indices...")
    si_removal = analyzer.calculate_sensitivity_indices('removal_efficiency_pct')
    print("\nSensitivity Indices (Removal Efficiency):")
    print(si_removal)

    si_mb = analyzer.calculate_sensitivity_indices('mass_balance_error_pct')
    print("\nSensitivity Indices (Mass Balance Error):")
    print(si_mb)

    # Generate visualizations
    print("\nGenerating visualizations...")
    analyzer.generate_scatter_matrix()

    # Generate report
    print("\nGenerating sensitivity report...")
    analyzer.generate_sensitivity_report()

    print("\n✅ Analysis complete!")


if __name__ == '__main__':
    main()
