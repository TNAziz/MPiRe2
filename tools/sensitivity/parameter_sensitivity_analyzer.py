"""
Parameter Sensitivity Analysis Framework for MPiRe Model

This module identifies high-variability parameters and creates test matrices
to explore how parameter uncertainty influences model performance.

Author: MPiRe Team
Date: 2025-12-01
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
from scipy.stats import qmc
import json


class ParameterSensitivityAnalyzer:
    """
    Analyzes parameter variability and generates test matrices for sensitivity analysis.
    """

    def __init__(self, contam_params_file: str):
        """
        Initialize analyzer with contaminant parameters file.

        Args:
            contam_params_file: Path to Excel file with contaminant parameters
        """
        self.params_file = contam_params_file
        self.df = pd.read_excel(contam_params_file, sheet_name='Parameter Summary')
        self.variable_params = None

    def calculate_variability_metrics(self) -> pd.DataFrame:
        """
        Calculate variability metrics for all parameters.

        Returns:
            DataFrame with variability metrics (CV%, range ratios, etc.)
        """
        results = []

        # Focus on key parameters that affect model behavior
        key_params = ['Kd', 'alfak', 'halfbio', 'Kvol']

        for param in key_params:
            param_data = self.df[self.df['Parameter'] == param].copy()

            for contaminant in param_data['Contaminant'].unique():
                contam_data = param_data[param_data['Contaminant'] == contaminant]

                for idx, row in contam_data.iterrows():
                    media = row['Media']
                    avg = row['Avg']
                    dist = row['Distribution']

                    # Calculate uncertainty metrics
                    if dist == 'normal' and not pd.isna(row['Param2']):
                        mean = row['Param1']
                        std = row['Param2']
                        cv = (std / mean * 100) if mean != 0 else 0
                        lower_95 = mean - 1.96 * std
                        upper_95 = mean + 1.96 * std

                    elif dist == 'uniform':
                        lower_95 = row['Param1']
                        upper_95 = row['Param2']
                        cv = ((upper_95 - lower_95) / avg * 100 / 2) if avg != 0 else 0

                    elif dist == 'lognormal':
                        mu = row['Param1']
                        sigma = row['Param2']
                        lower_95 = np.exp(mu - 1.96 * sigma)
                        upper_95 = np.exp(mu + 1.96 * sigma)
                        median = np.exp(mu)
                        cv = (upper_95 / median - 1) * 100

                    else:
                        continue

                    results.append({
                        'Contaminant': contaminant,
                        'Media': media,
                        'Parameter': param,
                        'Units': row['Units'],
                        'Average': avg,
                        'Lower_95': lower_95,
                        'Upper_95': upper_95,
                        'CV_percent': cv,
                        'Distribution': dist,
                        'Reliability': row['Reliability Score'],
                        'References': row['References']
                    })

        return pd.DataFrame(results)

    def identify_high_variability_params(self,
                                         cv_threshold: float = 50.0,
                                         top_n: int = 20) -> pd.DataFrame:
        """
        Identify parameters with highest variability.

        Args:
            cv_threshold: Minimum CV% to consider high variability
            top_n: Number of top variable parameters to return

        Returns:
            DataFrame with top variable parameters
        """
        metrics_df = self.calculate_variability_metrics()

        # Filter for high CV and sort
        high_var = metrics_df[metrics_df['CV_percent'] >= cv_threshold].copy()
        high_var = high_var.sort_values('CV_percent', ascending=False)

        # Store for later use
        self.variable_params = high_var.head(top_n)

        return self.variable_params

    def generate_lhs_samples(self,
                            param_ranges: Dict[str, Tuple[float, float]],
                            n_samples: int = 100,
                            seed: int = 42) -> pd.DataFrame:
        """
        Generate Latin Hypercube Samples for parameter combinations.

        Args:
            param_ranges: Dict mapping parameter names to (lower, upper) bounds
            n_samples: Number of samples to generate
            seed: Random seed for reproducibility

        Returns:
            DataFrame with sampled parameter combinations
        """
        n_params = len(param_ranges)
        param_names = list(param_ranges.keys())

        # Create Latin Hypercube sampler
        sampler = qmc.LatinHypercube(d=n_params, seed=seed)

        # Generate samples in [0, 1]^n_params
        unit_samples = sampler.random(n=n_samples)

        # Scale to actual parameter ranges
        scaled_samples = np.zeros_like(unit_samples)
        for i, param_name in enumerate(param_names):
            lower, upper = param_ranges[param_name]
            scaled_samples[:, i] = lower + unit_samples[:, i] * (upper - lower)

        # Create DataFrame
        samples_df = pd.DataFrame(scaled_samples, columns=param_names)
        samples_df.insert(0, 'sample_id', range(n_samples))

        return samples_df

    def create_test_matrix_for_contaminant(self,
                                           contaminant: str,
                                           media: str,
                                           n_samples: int = 100,
                                           parameters: List[str] = None) -> pd.DataFrame:
        """
        Create test matrix for specific contaminant-media pair.

        Args:
            contaminant: Contaminant name (e.g., 'Atrazine', 'Copper')
            media: Media type (e.g., 'GAC', 'Biochar', 'Base')
            n_samples: Number of parameter combinations to test
            parameters: List of parameters to vary (default: all available)

        Returns:
            DataFrame with test matrix
        """
        # Get parameters for this contaminant-media pair
        contam_data = self.df[
            (self.df['Contaminant'] == contaminant) &
            (self.df['Media'] == media)
        ].copy()

        if parameters is None:
            parameters = ['Kd', 'alfak', 'halfbio', 'Kvol']

        # Extract parameter ranges
        param_ranges = {}
        param_info = {}

        for param in parameters:
            param_row = contam_data[contam_data['Parameter'] == param]

            if len(param_row) == 0:
                continue

            param_row = param_row.iloc[0]
            dist = param_row['Distribution']

            # Determine bounds based on distribution
            if dist == 'normal':
                mean = param_row['Param1']
                std = param_row['Param2']
                lower = max(0, mean - 2 * std)  # Don't go negative
                upper = mean + 2 * std

            elif dist == 'uniform':
                lower = param_row['Param1']
                upper = param_row['Param2']

            elif dist == 'lognormal':
                mu = param_row['Param1']
                sigma = param_row['Param2']
                lower = np.exp(mu - 2 * sigma)
                upper = np.exp(mu + 2 * sigma)

            else:
                # Use ±50% of average as fallback
                avg = param_row['Avg']
                lower = avg * 0.5
                upper = avg * 1.5

            param_ranges[param] = (lower, upper)
            param_info[param] = {
                'units': param_row['Units'],
                'avg': param_row['Avg'],
                'distribution': dist,
                'lower': lower,
                'upper': upper
            }

        # Generate samples
        samples = self.generate_lhs_samples(param_ranges, n_samples)

        # Add metadata
        samples['contaminant'] = contaminant
        samples['media'] = media

        # Store parameter info for reference
        self.test_param_info = param_info

        return samples

    def create_extreme_cases_matrix(self,
                                   contaminant: str,
                                   media: str,
                                   parameters: List[str] = None) -> pd.DataFrame:
        """
        Create test matrix with extreme cases (min/max combinations).

        Tests corners of parameter space: all min, all max, and each parameter
        at extreme while others at median.

        Args:
            contaminant: Contaminant name
            media: Media type
            parameters: List of parameters to vary

        Returns:
            DataFrame with extreme case test matrix
        """
        # Get parameter ranges
        contam_data = self.df[
            (self.df['Contaminant'] == contaminant) &
            (self.df['Media'] == media)
        ].copy()

        if parameters is None:
            parameters = ['Kd', 'alfak', 'halfbio', 'Kvol']

        # Extract values
        param_values = {}
        for param in parameters:
            param_row = contam_data[contam_data['Parameter'] == param]

            if len(param_row) == 0:
                continue

            param_row = param_row.iloc[0]
            dist = param_row['Distribution']

            if dist == 'normal':
                mean = param_row['Param1']
                std = param_row['Param2']
                min_val = max(0, mean - 2 * std)
                med_val = mean
                max_val = mean + 2 * std

            elif dist == 'uniform':
                min_val = param_row['Param1']
                max_val = param_row['Param2']
                med_val = (min_val + max_val) / 2

            elif dist == 'lognormal':
                mu = param_row['Param1']
                sigma = param_row['Param2']
                min_val = np.exp(mu - 2 * sigma)
                med_val = np.exp(mu)
                max_val = np.exp(mu + 2 * sigma)

            else:
                avg = param_row['Avg']
                min_val = avg * 0.5
                med_val = avg
                max_val = avg * 1.5

            param_values[param] = {
                'min': min_val,
                'median': med_val,
                'max': max_val
            }

        # Create test cases
        test_cases = []
        case_id = 0

        # Baseline (all median)
        baseline = {'case_id': case_id, 'case_name': 'baseline_median'}
        for param in param_values:
            baseline[param] = param_values[param]['median']
        test_cases.append(baseline)
        case_id += 1

        # All minimum
        all_min = {'case_id': case_id, 'case_name': 'all_minimum'}
        for param in param_values:
            all_min[param] = param_values[param]['min']
        test_cases.append(all_min)
        case_id += 1

        # All maximum
        all_max = {'case_id': case_id, 'case_name': 'all_maximum'}
        for param in param_values:
            all_max[param] = param_values[param]['max']
        test_cases.append(all_max)
        case_id += 1

        # Each parameter at min, others at median
        for param in param_values:
            case = {'case_id': case_id, 'case_name': f'{param}_minimum'}
            for p in param_values:
                if p == param:
                    case[p] = param_values[p]['min']
                else:
                    case[p] = param_values[p]['median']
            test_cases.append(case)
            case_id += 1

        # Each parameter at max, others at median
        for param in param_values:
            case = {'case_id': case_id, 'case_name': f'{param}_maximum'}
            for p in param_values:
                if p == param:
                    case[p] = param_values[p]['max']
                else:
                    case[p] = param_values[p]['median']
            test_cases.append(case)
            case_id += 1

        df = pd.DataFrame(test_cases)
        df['contaminant'] = contaminant
        df['media'] = media

        return df

    def save_test_matrix(self,
                        test_matrix: pd.DataFrame,
                        output_file: str,
                        metadata: Dict = None):
        """
        Save test matrix to CSV with metadata.

        Args:
            test_matrix: DataFrame with test cases
            output_file: Path to output CSV
            metadata: Optional metadata dictionary
        """
        # Save test matrix
        test_matrix.to_csv(output_file, index=False)

        # Save metadata as JSON
        if metadata is not None:
            meta_file = output_file.replace('.csv', '_metadata.json')
            with open(meta_file, 'w') as f:
                json.dump(metadata, f, indent=2)

        print(f"✅ Test matrix saved: {output_file}")
        print(f"   {len(test_matrix)} test cases generated")


def main():
    """Example usage of ParameterSensitivityAnalyzer"""

    # Initialize analyzer
    params_file = '/home/user/MPiRe2/data/parameters/MPiRe contam summary v050825.xlsx'
    analyzer = ParameterSensitivityAnalyzer(params_file)

    # Identify high variability parameters
    print("=" * 80)
    print("IDENTIFYING HIGH VARIABILITY PARAMETERS")
    print("=" * 80)

    high_var = analyzer.identify_high_variability_params(cv_threshold=50.0, top_n=20)
    print(f"\nFound {len(high_var)} parameters with CV% > 50%\n")
    print(high_var[['Contaminant', 'Media', 'Parameter', 'CV_percent', 'Average']].to_string())

    # Create test matrix for Atrazine + GAC
    print("\n\n" + "=" * 80)
    print("CREATING TEST MATRIX: ATRAZINE + GAC")
    print("=" * 80)

    # LHS sampling
    lhs_matrix = analyzer.create_test_matrix_for_contaminant(
        contaminant='Atrazine',
        media='GAC',
        n_samples=100
    )

    print(f"\nLatin Hypercube Sampling: {len(lhs_matrix)} test cases")
    print(lhs_matrix.head(10))

    # Extreme cases
    extreme_matrix = analyzer.create_extreme_cases_matrix(
        contaminant='Atrazine',
        media='GAC'
    )

    print(f"\nExtreme Cases: {len(extreme_matrix)} test cases")
    print(extreme_matrix)

    # Save matrices
    output_dir = Path('/home/user/MPiRe2/tools/sensitivity/test_matrices')
    output_dir.mkdir(parents=True, exist_ok=True)

    analyzer.save_test_matrix(
        lhs_matrix,
        str(output_dir / 'atrazine_gac_lhs_n100.csv'),
        metadata={
            'contaminant': 'Atrazine',
            'media': 'GAC',
            'sampling_method': 'Latin Hypercube',
            'n_samples': 100,
            'parameters': list(lhs_matrix.columns[1:-2])
        }
    )

    analyzer.save_test_matrix(
        extreme_matrix,
        str(output_dir / 'atrazine_gac_extreme_cases.csv'),
        metadata={
            'contaminant': 'Atrazine',
            'media': 'GAC',
            'sampling_method': 'Extreme cases',
            'description': 'Min/max corners and single-parameter extremes'
        }
    )


if __name__ == '__main__':
    main()
