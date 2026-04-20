"""
Pollutant Parameter Sampler

Samples pollutant parameters from the MPiRe2 parameter database
using specified distributions (uniform, normal, lognormal).

Updated to use the new CSV parameter database (parameter_database.csv)
with proper truncated sampling to enforce physical bounds.

Usage:
    from tools.parameter_sampling.pollutant_parameter_sampler import (
        PollutantParameterSampler,
        sample_pollutant_parameters,
    )

    sampler = PollutantParameterSampler()
    params = sampler.sample_all_parameters('Copper', 'Base', n_samples=100)
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

import numpy as np
import pandas as pd
from scipy import stats as sp_stats

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_CSV = ROOT_DIR / "data" / "parameters" / "parameter_database.csv"
LEGACY_EXCEL = ROOT_DIR / "data" / "parameters" / "MPiRe contam summary v050825.xlsx"

# Physical lower bounds for parameters (all non-negative)
LOWER_BOUNDS = {
    "Dm": 0.0,
    "Kd": 0.0,
    "halfbio": 0.0,
    "Kvol": 0.0,
    "alfak": 0.0,
    "cBack": 0.0,
    "skBack": 0.0,
    "CPUmin": 0.0,
    "Imax": 0.0,
    "Km": 0.0,
}

# Physical upper bounds (generous; mainly to catch sampling artifacts)
UPPER_BOUNDS = {
    "Dm": 1e-7,       # 10× largest expected Dm
    "Kd": 1e8,        # Very high sorption (PAHs on GAC)
    "halfbio": 1e11,   # Effectively infinite for metals
    "Kvol": 1e5,       # Very high volatilization
    "alfak": 1e2,      # Very fast kinetics
}


class PollutantParameterSampler:
    """
    Loads and samples from the MPiRe2 parameter database.

    Supports two data sources:
    - New CSV (parameter_database.csv) - default
    - Legacy Excel (MPiRe contam summary v050825.xlsx) - backward compat

    Column naming:
    - CSV: lowercase (contaminant, media, parameter, avg, param1, param2, distribution, units)
    - Excel: title case (Contaminant, Media, Parameter, Avg, Param1, Param2, Distribution, Units)
    """

    def __init__(self, source=None, seed=None):
        """
        Initialize sampler with parameter database.

        Args:
            source: Path to CSV or Excel file, or None for auto-detect
            seed: Random seed for reproducibility
        """
        self.rng = np.random.default_rng(seed)
        self._seed = seed

        if source is not None:
            source = Path(source)
        elif DEFAULT_CSV.exists():
            source = DEFAULT_CSV
        elif LEGACY_EXCEL.exists():
            source = LEGACY_EXCEL
        else:
            raise FileNotFoundError(
                f"No parameter database found. Expected:\n"
                f"  {DEFAULT_CSV}\n  or\n  {LEGACY_EXCEL}"
            )

        self.source_path = source

        # Load and normalize column names
        if source.suffix == ".csv":
            self.df = pd.read_csv(source)
            self._col = {
                "contaminant": "contaminant",
                "media": "media",
                "parameter": "parameter",
                "avg": "avg",
                "param1": "param1",
                "param2": "param2",
                "distribution": "distribution",
                "units": "units",
            }
        else:
            self.df = pd.read_excel(source, sheet_name="Parameter Summary")
            self._col = {
                "contaminant": "Contaminant",
                "media": "Media",
                "parameter": "Parameter",
                "avg": "Avg",
                "param1": "Param1",
                "param2": "Param2",
                "distribution": "Distribution",
                "units": "Units",
            }

        c = self._col
        self.media_types = sorted(self.df[c["media"]].unique())
        self.contaminants = sorted(self.df[c["contaminant"]].unique())
        self.parameters = sorted(self.df[c["parameter"]].unique())

        print(f"Loaded parameter database from {source.name}")
        print(f"  Media types: {len(self.media_types)}")
        print(f"  Contaminants: {len(self.contaminants)}")
        print(f"  Parameters: {len(self.parameters)}")

    def get_parameter_info(self, contaminant, media, parameter):
        """
        Get parameter information for specific contaminant/media/parameter.

        Returns:
            dict with keys: avg, param1, param2, distribution, units
            or None if not found
        """
        c = self._col
        row = self.df[
            (self.df[c["contaminant"]] == contaminant)
            & (self.df[c["media"]] == media)
            & (self.df[c["parameter"]] == parameter)
        ]

        if len(row) == 0:
            return None

        row = row.iloc[0]
        return {
            "avg": row[c["avg"]],
            "param1": row[c["param1"]],
            "param2": row[c["param2"]],
            "distribution": row[c["distribution"]],
            "units": row[c["units"]],
        }

    def sample_parameter(self, contaminant, media, parameter, n_samples=1,
                         seed=None, truncate=True):
        """
        Sample parameter value(s) from distribution.

        Args:
            contaminant: Contaminant name (e.g., 'Copper', 'Lead')
            media: Media type (e.g., 'Base', 'Biochar')
            parameter: Parameter name (e.g., 'Kd', 'halfbio')
            n_samples: Number of samples to generate
            seed: Random seed (overrides instance seed for this call)
            truncate: If True, clip samples to physical bounds

        Returns:
            float or numpy array of sampled values
        """
        rng = np.random.default_rng(seed) if seed is not None else self.rng

        info = self.get_parameter_info(contaminant, media, parameter)
        if info is None:
            raise ValueError(f"No data for {contaminant}/{media}/{parameter}")

        distribution = info["distribution"]
        param1 = info["param1"]
        param2 = info["param2"]
        avg = info["avg"]

        # Handle missing distribution -> deterministic value
        if pd.isna(distribution) or str(distribution) == "nan":
            return np.full(n_samples, avg) if n_samples > 1 else avg

        # Sample from distribution
        if distribution == "uniform":
            samples = rng.uniform(param1, param2, n_samples)

        elif distribution == "normal":
            if truncate:
                lo = LOWER_BOUNDS.get(parameter, 0.0)
                hi = UPPER_BOUNDS.get(parameter, np.inf)
                # Use scipy truncated normal
                a = (lo - param1) / param2 if param2 > 0 else -np.inf
                b = (hi - param1) / param2 if param2 > 0 else np.inf
                samples = sp_stats.truncnorm.rvs(
                    a, b, loc=param1, scale=param2, size=n_samples,
                    random_state=rng
                )
            else:
                samples = rng.normal(param1, param2, n_samples)

        elif distribution == "lognormal":
            # param1 = mu_ln (mean of log), param2 = sigma_ln (std of log)
            samples = rng.lognormal(param1, param2, n_samples)

            if truncate:
                hi = UPPER_BOUNDS.get(parameter, np.inf)
                samples = np.minimum(samples, hi)

        elif distribution in ("gamma", "weibull"):
            # Future: add gamma/weibull support
            raise NotImplementedError(
                f"Distribution '{distribution}' not yet implemented"
            )
        else:
            raise ValueError(f"Unknown distribution: {distribution}")

        return samples[0] if n_samples == 1 else samples

    def sample_all_parameters(self, contaminant, media, n_samples=1, seed=None):
        """
        Sample all parameters for a given contaminant and media.

        Args:
            contaminant: Contaminant name
            media: Media type
            n_samples: Number of parameter sets to generate
            seed: Random seed for reproducibility

        Returns:
            dict of parameter_name: sampled_values (or None if unavailable)
        """
        if seed is not None:
            self.rng = np.random.default_rng(seed)

        results = {}
        for param in self.parameters:
            try:
                values = self.sample_parameter(
                    contaminant, media, param, n_samples
                )
                results[param] = values
            except (ValueError, NotImplementedError):
                results[param] = None

        return results

    def list_available_parameters(self, contaminant, media):
        """List available parameters for a contaminant/media combination."""
        c = self._col
        subset = self.df[
            (self.df[c["contaminant"]] == contaminant)
            & (self.df[c["media"]] == media)
        ]
        return subset[
            [c["parameter"], c["units"], c["avg"],
             c["param1"], c["param2"], c["distribution"]]
        ]

    def get_kd_range(self, contaminant):
        """Get Kd range across all media types for a contaminant."""
        c = self._col
        kd_data = self.df[
            (self.df[c["contaminant"]] == contaminant)
            & (self.df[c["parameter"]] == "Kd")
        ]

        media_kd = {}
        for _, row in kd_data.iterrows():
            media_kd[row[c["media"]]] = {
                "avg": row[c["avg"]],
                "param1": row[c["param1"]],
                "param2": row[c["param2"]],
                "distribution": row[c["distribution"]],
            }

        all_kd = [v["avg"] for v in media_kd.values() if not pd.isna(v["avg"])]
        return {
            "min": min(all_kd) if all_kd else None,
            "max": max(all_kd) if all_kd else None,
            "media_values": media_kd,
        }

    def generate_mc_parameter_sets(self, contaminant, media, n_sets=1000,
                                   seed=42):
        """
        Generate N complete parameter sets for Monte Carlo simulation.

        Returns:
            DataFrame with columns = parameters, rows = MC realizations
        """
        rng_backup = self.rng
        self.rng = np.random.default_rng(seed)

        records = []
        all_params = self.sample_all_parameters(contaminant, media, n_sets)

        for i in range(n_sets):
            row = {"realization": i}
            for param, values in all_params.items():
                if values is not None:
                    row[param] = values[i] if hasattr(values, "__len__") else values
            records.append(row)

        self.rng = rng_backup
        return pd.DataFrame(records)


def sample_pollutant_parameters(contaminant, media, n_samples=1, seed=None):
    """Convenience function to sample all parameters for a pollutant."""
    sampler = PollutantParameterSampler(seed=seed)
    return sampler.sample_all_parameters(contaminant, media, n_samples)


# Demo
if __name__ == "__main__":
    print("=" * 80)
    print("POLLUTANT PARAMETER SAMPLER DEMO")
    print("=" * 80)
    print()

    sampler = PollutantParameterSampler(seed=42)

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
    kd_samples = sampler.sample_parameter("Copper", "Base", "Kd", n_samples=10)
    print(f"Kd samples (L/kg): {kd_samples}")
    print(f"  Mean: {np.mean(kd_samples):.2f}")
    print(f"  Std:  {np.std(kd_samples):.2f}")
    print()

    # Example 2: Get Kd range across all media for Lead
    print("=" * 80)
    print("EXAMPLE 2: Kd range for Lead across all media types")
    print("=" * 80)
    lead_kd = sampler.get_kd_range("Lead")
    print(f"Overall Kd range: {lead_kd['min']:.1f} to {lead_kd['max']:.1f} L/kg")
    for media, values in lead_kd["media_values"].items():
        print(f"  {media:15s}: {values['avg']:10.1f} L/kg  ({values['distribution']})")
    print()

    # Example 3: Sample all parameters for Atrazine in Base
    print("=" * 80)
    print("EXAMPLE 3: All parameters for Atrazine in Base (single sample)")
    print("=" * 80)
    params = sampler.sample_all_parameters("Atrazine", "Base", n_samples=1)
    for param, value in params.items():
        if value is not None:
            info = sampler.get_parameter_info("Atrazine", "Base", param)
            units = info["units"] if info else ""
            print(f"  {param:10s}: {value:12.6e}  {units}")
    print()

    # Example 4: Generate MC parameter sets
    print("=" * 80)
    print("EXAMPLE 4: Generate 5 MC parameter sets for Copper in Base")
    print("=" * 80)
    mc_df = sampler.generate_mc_parameter_sets("Copper", "Base", n_sets=5, seed=42)
    print(mc_df.to_string(index=False))
    print()
