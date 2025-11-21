"""
Pollutant Parameter Sampler

Randomly samples pollutant parameters from MPiRe contam summary spreadsheet
based on specified distributions (uniform, normal, lognormal).

Usage:
    from pollutant_parameter_sampler import sample_pollutant_parameters

    params = sample_pollutant_parameters('Copper', 'Base', n_samples=100)
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import pandas as pd
import numpy as np
from pathlib import Path


class PollutantParameterSampler:
    """
    Loads and samples from pollutant parameter database
    """

    def __init__(self, excel_file=None):
        """
        Initialize sampler with parameter database

        Args:
            excel_file: Path to Excel file with parameter data (default: data/parameters/MPiRe contam summary v050825.xlsx)
        """
        if excel_file is None:
            # Default to data/parameters location
            root_dir = Path(__file__).resolve().parent.parent.parent
            excel_file = root_dir / 'data' / 'parameters' / 'MPiRe contam summary v050825.xlsx'

        self.excel_file = Path(excel_file)
        if not self.excel_file.exists():
            raise FileNotFoundError(f"Parameter file not found: {excel_file}")

        # Load parameter database
        self.df = pd.read_excel(self.excel_file, sheet_name='Parameter Summary')

        # Get available options
        self.media_types = sorted(self.df['Media'].unique())
        self.contaminants = sorted(self.df['Contaminant'].unique())
        self.parameters = sorted(self.df['Parameter'].unique())

        print(f"Loaded parameter database from {excel_file}")
        print(f"  Media types: {len(self.media_types)}")
        print(f"  Contaminants: {len(self.contaminants)}")
        print(f"  Parameters per contaminant: {len(self.parameters)}")

    def get_parameter_info(self, contaminant, media, parameter):
        """
        Get parameter information for specific contaminant/media/parameter

        Returns:
            dict with keys: avg, param1, param2, distribution, units
        """
        row = self.df[
            (self.df['Contaminant'] == contaminant) &
            (self.df['Media'] == media) &
            (self.df['Parameter'] == parameter)
        ]

        if len(row) == 0:
            return None

        row = row.iloc[0]

        return {
            'avg': row['Avg'],
            'param1': row['Param1'],
            'param2': row['Param2'],
            'distribution': row['Distribution'],
            'units': row['Units']
        }

    def sample_parameter(self, contaminant, media, parameter, n_samples=1, seed=None):
        """
        Sample parameter value(s) from distribution

        Args:
            contaminant: Contaminant name (e.g., 'Copper', 'Lead')
            media: Media type (e.g., 'Base', 'Biochar')
            parameter: Parameter name (e.g., 'Kd', 'halfbio')
            n_samples: Number of samples to generate
            seed: Random seed for reproducibility

        Returns:
            float or numpy array of sampled values
        """
        if seed is not None:
            np.random.seed(seed)

        info = self.get_parameter_info(contaminant, media, parameter)

        if info is None:
            raise ValueError(f"No data for {contaminant}/{media}/{parameter}")

        distribution = info['distribution']
        param1 = info['param1']
        param2 = info['param2']
        avg = info['avg']

        # Handle missing distribution (use average value)
        if pd.isna(distribution) or distribution == 'nan':
            return np.full(n_samples, avg) if n_samples > 1 else avg

        # Sample from distribution
        if distribution == 'uniform':
            # Param1 = min, Param2 = max
            samples = np.random.uniform(param1, param2, n_samples)

        elif distribution == 'normal':
            # Param1 = mean, Param2 = std dev
            samples = np.random.normal(param1, param2, n_samples)
            # Ensure non-negative for physical parameters
            samples = np.maximum(samples, 0)

        elif distribution == 'lognormal':
            # Param1 = ln(mean), Param2 = ln(std)
            # Using scipy's parameterization: lognormal(mu, sigma)
            samples = np.random.lognormal(param1, param2, n_samples)

        else:
            raise ValueError(f"Unknown distribution: {distribution}")

        return samples[0] if n_samples == 1 else samples

    def sample_all_parameters(self, contaminant, media, n_samples=1, seed=None):
        """
        Sample all parameters for a given contaminant and media

        Args:
            contaminant: Contaminant name
            media: Media type
            n_samples: Number of parameter sets to generate
            seed: Random seed for reproducibility

        Returns:
            dict of parameter_name: sampled_values
        """
        if seed is not None:
            np.random.seed(seed)

        results = {}

        for param in self.parameters:
            try:
                values = self.sample_parameter(contaminant, media, param, n_samples, seed=None)
                results[param] = values
            except ValueError:
                # Parameter not available for this contaminant/media
                results[param] = None

        return results

    def list_available_parameters(self, contaminant, media):
        """
        List available parameters for contaminant/media combination

        Returns:
            DataFrame with parameter info
        """
        subset = self.df[
            (self.df['Contaminant'] == contaminant) &
            (self.df['Media'] == media)
        ]

        return subset[['Parameter', 'Units', 'Avg', 'Param1', 'Param2', 'Distribution']]

    def get_kd_range(self, contaminant):
        """
        Get Kd range across all media types for a contaminant

        Returns:
            dict with min, max, media_values
        """
        kd_data = self.df[
            (self.df['Contaminant'] == contaminant) &
            (self.df['Parameter'] == 'Kd')
        ]

        media_kd = {}
        for _, row in kd_data.iterrows():
            media_kd[row['Media']] = {
                'avg': row['Avg'],
                'param1': row['Param1'],
                'param2': row['Param2'],
                'distribution': row['Distribution']
            }

        # Get overall range
        all_kd = [v['avg'] for v in media_kd.values() if not pd.isna(v['avg'])]

        return {
            'min': min(all_kd) if all_kd else None,
            'max': max(all_kd) if all_kd else None,
            'media_values': media_kd
        }


def sample_pollutant_parameters(contaminant, media, n_samples=1, seed=None):
    """
    Convenience function to sample all parameters for a pollutant

    Args:
        contaminant: Contaminant name (e.g., 'Copper')
        media: Media type (e.g., 'Base')
        n_samples: Number of parameter sets to generate
        seed: Random seed for reproducibility

    Returns:
        dict of parameter_name: sampled_values
    """
    sampler = PollutantParameterSampler()
    return sampler.sample_all_parameters(contaminant, media, n_samples, seed)


# Example usage
if __name__ == "__main__":

    print("=" * 80)
    print("POLLUTANT PARAMETER SAMPLER DEMO")
    print("=" * 80)
    print()

    # Initialize sampler
    sampler = PollutantParameterSampler()

    # List available contaminants and media
    print("Available contaminants:")
    for i, c in enumerate(sampler.contaminants, 1):
        print(f"  {i:2d}. {c}")
    print()

    print("Available media types:")
    for i, m in enumerate(sampler.media_types, 1):
        print(f"  {i}. {m}")
    print()

    # Example 1: Sample Kd for Copper in Base media
    print("=" * 80)
    print("EXAMPLE 1: Sample Kd for Copper in Base media (10 samples)")
    print("=" * 80)
    kd_samples = sampler.sample_parameter('Copper', 'Base', 'Kd', n_samples=10, seed=42)
    print(f"Kd samples (L/kg): {kd_samples}")
    print(f"  Mean: {np.mean(kd_samples):.2f}")
    print(f"  Std:  {np.std(kd_samples):.2f}")
    print(f"  Min:  {np.min(kd_samples):.2f}")
    print(f"  Max:  {np.max(kd_samples):.2f}")
    print()

    # Example 2: Get Kd range across all media for Lead
    print("=" * 80)
    print("EXAMPLE 2: Kd range for Lead across all media types")
    print("=" * 80)
    lead_kd = sampler.get_kd_range('Lead')
    print(f"Overall Kd range: {lead_kd['min']:.1f} to {lead_kd['max']:.1f} L/kg")
    print()
    print("By media type:")
    for media, values in lead_kd['media_values'].items():
        print(f"  {media:15s}: {values['avg']:10.1f} L/kg  ({values['distribution']})")
    print()

    # Example 3: Sample all parameters for Atrazine in Base media
    print("=" * 80)
    print("EXAMPLE 3: All parameters for Atrazine in Base media (single sample)")
    print("=" * 80)
    params = sampler.sample_all_parameters('Atrazine', 'Base', n_samples=1, seed=42)
    for param, value in params.items():
        if value is not None:
            info = sampler.get_parameter_info('Atrazine', 'Base', param)
            print(f"  {param:10s}: {value:12.6e}  {info['units'] if info else ''}")
    print()

    # Example 4: Show parameter distributions for Copper in Base media
    print("=" * 80)
    print("EXAMPLE 4: Parameter info for Copper in Base media")
    print("=" * 80)
    copper_params = sampler.list_available_parameters('Copper', 'Base')
    print(copper_params.to_string())
    print()

    # Example 5: Generate Monte Carlo parameter sets
    print("=" * 80)
    print("EXAMPLE 5: Generate 5 Monte Carlo parameter sets for Lead in Biochar")
    print("=" * 80)
    mc_params = sampler.sample_all_parameters('Lead', 'Biochar', n_samples=5, seed=123)
    print(f"{'Parameter':<12} {'Sample 1':>12} {'Sample 2':>12} {'Sample 3':>12} {'Sample 4':>12} {'Sample 5':>12}")
    print("-" * 80)
    for param, values in mc_params.items():
        if values is not None and not pd.isna(values).all():
            if isinstance(values, np.ndarray):
                row = f"{param:<12}"
                for v in values:
                    row += f" {v:12.4e}"
                print(row)
    print()
