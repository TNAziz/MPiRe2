#!/usr/bin/env python3
"""
Parameter Extraction Module for MPiRe2

Extracts contaminant transport parameters from Excel database and
creates model input files for systematic sensitivity analysis.
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import openpyxl
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import shutil
from project_paths import input_path

class ParameterExtractor:
    """Extract and manage parameters from Excel database"""

    def __init__(self, excel_path: str = "MPiRe contam summary v050825.xlsx"):
        """Initialize with path to Excel database"""
        self.excel_path = Path(excel_path)
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel file not found: {excel_path}")

        # Load workbook
        self.wb = openpyxl.load_workbook(self.excel_path, data_only=True)
        self.ws = self.wb['Parameter Summary']

        # Cache data for faster access
        self._load_data()

    def _load_data(self):
        """Load all data from Excel into memory"""
        self.data = []
        headers = []

        # Get headers
        for col_idx in range(1, self.ws.max_column + 1):
            header = self.ws.cell(1, col_idx).value
            headers.append(header if header else f"Col{col_idx}")

        # Get all data rows
        for row_idx in range(2, self.ws.max_row + 1):
            row_data = {}
            for col_idx, header in enumerate(headers, 1):
                row_data[header] = self.ws.cell(row_idx, col_idx).value
            self.data.append(row_data)

        print(f"Loaded {len(self.data)} parameter records from Excel")

    def get_available_media(self) -> List[str]:
        """Get list of all media types in database"""
        media = set(row['Media'] for row in self.data if row['Media'])
        return sorted(media)

    def get_available_contaminants(self) -> List[str]:
        """Get list of all contaminants in database"""
        contaminants = set(row['Contaminant'] for row in self.data if row['Contaminant'])
        return sorted(contaminants)

    def get_parameters(self, media: str, contaminant: str) -> Dict[str, Dict]:
        """
        Extract all parameters for a specific media-contaminant combination

        Returns dict of parameter_name -> {value, units, distribution, reliability, etc.}
        """
        params = {}

        for row in self.data:
            if row['Media'] == media and row['Contaminant'] == contaminant:
                param_name = row['Parameter']
                params[param_name] = {
                    'avg': row['Avg'],
                    'units': row['Units'],
                    'param1': row['Param1'],
                    'param2': row['Param2'],
                    'distribution': row['Distribution'],
                    'sample_size': row['Sample Size'],
                    'reliability': row['Reliability Score'],
                    'references': row['References'],
                    'ref_type': row['Ref Type'],
                    'notes': row['Notes']
                }

        return params

    def get_parameter_stats(self, parameter_name: str) -> Dict:
        """Get statistics for a parameter across all media-contaminant combinations"""
        values = []
        for row in self.data:
            if row['Parameter'] == parameter_name and row['Avg'] is not None:
                if isinstance(row['Avg'], (int, float)):
                    values.append(row['Avg'])

        if not values:
            return {}

        return {
            'count': len(values),
            'min': min(values),
            'max': max(values),
            'mean': np.mean(values),
            'median': np.median(values),
            'std': np.std(values),
            'range': max(values) - min(values)
        }

    def create_contam_file(self, media: str, contaminant: str,
                          output_path: Optional[Path] = None,
                          backup: bool = True) -> Dict:
        """
        Create contam.txt input file for specified media-contaminant combination

        Args:
            media: Media type (e.g., 'Base', 'Biochar')
            contaminant: Contaminant name (e.g., 'Atrazine')
            output_path: Path to write file (default: data/inputs/contam.txt)
            backup: Whether to backup existing file

        Returns:
            Dict with parameter values used
        """
        if output_path is None:
            output_path = input_path('contam.txt')

        # Backup existing file if requested
        if backup and output_path.exists():
            backup_path = output_path.with_suffix('.txt.backup')
            shutil.copy(output_path, backup_path)
            print(f"Backed up existing file to {backup_path}")

        # Get parameters
        params = self.get_parameters(media, contaminant)

        if not params:
            raise ValueError(f"No parameters found for {media} + {contaminant}")

        # Extract required parameters with unit conversions
        # Line 1: HalfBio (convert days to hours)
        halfbio_days = params.get('halfbio', {}).get('avg', 0)
        halfbio_hours = halfbio_days * 24 if halfbio_days else 0

        # Line 2: Kd1 (L/kg) - no conversion
        Kd1 = params.get('Kd', {}).get('avg', 0)

        # Line 3: alfak1 (1/s) - no conversion
        alfak1 = params.get('alfak', {}).get('avg', 0)

        # Line 4: cBack (mg/L) - no conversion
        cBack = params.get('cBack', {}).get('avg', 0)

        # Line 5: skBack (mg/kg) - no conversion
        skBack = params.get('skBack', {}).get('avg', 0)

        # Line 6: fe1 (fraction of sites that do NOT sorb - inert fraction) - NOT IN EXCEL
        # For equilibrium sorption with all sites active, fe = 0
        # The formula sk = (1-fe)*Kd*C means fe=0 gives full sorption
        fe1 = 0.0  # Default: no inert fraction (all sites participate in sorption)

        # Line 7: fe2 (submerged zone inert fraction) - NOT IN EXCEL, use default
        fe2 = 0.0  # Default: no inert fraction

        # Line 8: dispersivity (m) - NOT IN EXCEL, calculate from Dm
        # alfa = Dm / V (typical), use small default
        alfa = 0.01  # Default dispersivity (m)

        # Line 9: Kvol (convert 1/d to 1/s)
        Kvol_per_day = params.get('Kvol', {}).get('avg', 0)
        Kvol_per_sec = Kvol_per_day / 86400 if Kvol_per_day else 0

        # Line 10: Unused
        unused = 0

        # Write to file
        with output_path.open('w') as f:
            f.write(f"{halfbio_hours}\n")  # Line 1
            f.write(f"{Kd1}\n")             # Line 2
            f.write(f"{alfak1}\n")          # Line 3
            f.write(f"{cBack}\n")           # Line 4
            f.write(f"{skBack}\n")          # Line 5
            f.write(f"{fe1}\n")             # Line 6
            f.write(f"{fe2}\n")             # Line 7
            f.write(f"{alfa}\n")            # Line 8
            f.write(f"{Kvol_per_sec}\n")    # Line 9
            f.write(f"{unused}\n")          # Line 10

        # Return parameters used
        result = {
            'media': media,
            'contaminant': contaminant,
            'halfbio_hours': halfbio_hours,
            'halfbio_days': halfbio_days,
            'Kd': Kd1,
            'alfak': alfak1,
            'cBack': cBack,
            'skBack': skBack,
            'fe1': fe1,
            'fe2': fe2,
            'dispersivity': alfa,
            'Kvol_per_sec': Kvol_per_sec,
            'Kvol_per_day': Kvol_per_day,
            'reliability': {
                'halfbio': params.get('halfbio', {}).get('reliability'),
                'Kd': params.get('Kd', {}).get('reliability'),
                'alfak': params.get('alfak', {}).get('reliability'),
                'Kvol': params.get('Kvol', {}).get('reliability'),
            },
            'distributions': {
                'halfbio': params.get('halfbio', {}).get('distribution'),
                'Kd': params.get('Kd', {}).get('distribution'),
                'alfak': params.get('alfak', {}).get('distribution'),
                'Kvol': params.get('Kvol', {}).get('distribution'),
            },
            'param_ranges': {
                'halfbio': (params.get('halfbio', {}).get('param1'),
                           params.get('halfbio', {}).get('param2')),
                'Kd': (params.get('Kd', {}).get('param1'),
                      params.get('Kd', {}).get('param2')),
                'alfak': (params.get('alfak', {}).get('param1'),
                         params.get('alfak', {}).get('param2')),
                'Kvol': (params.get('Kvol', {}).get('param1'),
                        params.get('Kvol', {}).get('param2')),
            }
        }

        print(f"\nCreated contam.txt for {media} + {contaminant}")
        print(f"  Kd = {Kd1:.3g} L/kg (Reliability: {result['reliability']['Kd']})")
        print(f"  alfak = {alfak1:.3g} 1/s (Reliability: {result['reliability']['alfak']})")
        print(f"  halfbio = {halfbio_days:.3g} days (Reliability: {result['reliability']['halfbio']})")
        print(f"  Kvol = {Kvol_per_day:.3g} 1/d (Reliability: {result['reliability']['Kvol']})")

        return result

    def get_extreme_kd_scenarios(self, threshold: float = 1000) -> List[Tuple[str, str, float]]:
        """
        Find all media-contaminant combinations with Kd above threshold

        Returns list of (media, contaminant, Kd_value) tuples
        """
        extreme_scenarios = []

        for row in self.data:
            if row['Parameter'] == 'Kd' and row['Avg'] is not None:
                if isinstance(row['Avg'], (int, float)) and row['Avg'] >= threshold:
                    extreme_scenarios.append((
                        row['Media'],
                        row['Contaminant'],
                        row['Avg']
                    ))

        # Sort by Kd value (descending)
        extreme_scenarios.sort(key=lambda x: x[2], reverse=True)

        return extreme_scenarios

    def get_low_reliability_scenarios(self, max_reliability: int = 5) -> List[Tuple[str, str, str, int]]:
        """
        Find scenarios with low reliability scores (higher number = lower reliability)

        Returns list of (media, contaminant, parameter, reliability) tuples
        """
        low_reliability = []

        for row in self.data:
            if row['Reliability Score'] == max_reliability:
                low_reliability.append((
                    row['Media'],
                    row['Contaminant'],
                    row['Parameter'],
                    row['Reliability Score']
                ))

        return low_reliability


def main():
    """Example usage"""
    print("="*80)
    print("PARAMETER EXTRACTOR - Example Usage")
    print("="*80)

    extractor = ParameterExtractor()

    print("\n1. Available Media Types:")
    media_types = extractor.get_available_media()
    for media in media_types:
        print(f"   - {media}")

    print("\n2. Available Contaminants:")
    contaminants = extractor.get_available_contaminants()
    for contam in contaminants[:5]:  # Show first 5
        print(f"   - {contam}")
    print(f"   ... and {len(contaminants) - 5} more")

    print("\n3. Parameter Statistics for Kd:")
    kd_stats = extractor.get_parameter_stats('Kd')
    print(f"   Count: {kd_stats['count']}")
    print(f"   Min: {kd_stats['min']:.3g} L/kg")
    print(f"   Max: {kd_stats['max']:.3g} L/kg")
    print(f"   Mean: {kd_stats['mean']:.3g} L/kg")
    print(f"   Median: {kd_stats['median']:.3g} L/kg")

    print("\n4. Extreme Kd Scenarios (Kd >= 1000 L/kg):")
    extreme = extractor.get_extreme_kd_scenarios(threshold=1000)
    print(f"   Found {len(extreme)} scenarios with extreme Kd values:")
    for media, contam, kd in extreme[:10]:  # Show top 10
        print(f"   - {media:15s} + {contam:20s}: Kd = {kd:,.0f} L/kg")
    if len(extreme) > 10:
        print(f"   ... and {len(extreme) - 10} more")

    print("\n5. Low Reliability Scenarios (Score = 5):")
    low_rel = extractor.get_low_reliability_scenarios(max_reliability=5)
    print(f"   Found {len(low_rel)} parameters with Reliability 5")

    print("\n6. Example: Create contam.txt for Base + Atrazine:")
    try:
        result = extractor.create_contam_file('Base', 'Atrazine',
                                              output_path=Path('/tmp/contam_test.txt'),
                                              backup=False)
        print(f"\n   Successfully created test file")
        print(f"   File contains {len([k for k in result.keys() if not k.startswith('_')])} parameters")
    except Exception as e:
        print(f"   Error: {e}")

    print("\n" + "="*80)


if __name__ == "__main__":
    main()
