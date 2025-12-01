#!/usr/bin/env python3
"""
Model Input Adapter: Convert between Original (Excel) and Updated (Text) formats

This ensures both models can run with identical BRC sizing, contaminant properties,
and hydraulic conditions for fair comparison.

Usage:
    from tools.comparison.model_input_adapter import InputAdapter

    adapter = InputAdapter()

    # Option 1: Use updated model config for original model
    adapter.export_to_excel_format(media='Base', contaminant='Copper')

    # Option 2: Use original model config for updated model
    adapter.export_to_text_format(media='Base', contaminant='Copper')
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from project_paths import DATA_DIR


class InputAdapter:
    """Bidirectional converter between original and updated model input formats"""

    def __init__(self):
        self.data_dir = DATA_DIR
        self.excel_params = project_root / "MPiRe Parameters Input.xlsx"
        self.text_design = self.data_dir / "inputs" / "design.txt"
        self.text_geom = self.data_dir / "inputs" / "geom.txt"
        self.text_contam = self.data_dir / "inputs" / "contam.txt"

    def read_updated_config(self):
        """Read current updated model configuration from text files"""
        config = {}

        # Read design parameters
        with open(self.text_design, 'r') as f:
            design_values = [float(line.strip()) for line in f if line.strip()]

        config['design'] = {
            'Ap': design_values[0],      # Pond area (m2)
            'As': design_values[1],      # Surface area (m2)
            'Af': design_values[2],      # Filter area (m2)
            'hp': design_values[3],      # Initial pond depth (m)
            'HmaxWSUD': design_values[4],  # Max WSUD depth (m)
            'hW': design_values[5],      # Weir height (m)
            'Dsz': design_values[6],     # Submerged zone depth (m)
            'Df': design_values[7],      # Filter depth (m)
            'hPipe': design_values[8],   # Pipe height (m)
            'Cs': design_values[9],      # Side flow coefficient
            'P': design_values[10],      # Unlined perimeter (m)
            'wWeir': design_values[11],  # Weir width (m)
            'kWeir': design_values[12],  # Weir coefficient
            'expWeir': design_values[13],  # Weir exponent
            'Ks': design_values[14]      # Saturated permeability (m/s)
        }

        # Read geometry parameters
        with open(self.text_geom, 'r') as f:
            geom_values = [float(line.strip()) for line in f if line.strip()]

        config['geom'] = {
            'np': geom_values[0],  # Number of points
            'pd': geom_values[1],  # ??
            'n': int(geom_values[2]),  # Number of filter nodes
            'dt': geom_values[3]   # Timestep (s)
        }

        # Read contaminant parameters
        with open(self.text_contam, 'r') as f:
            contam_values = [float(line.strip()) for line in f if line.strip()]

        config['contam'] = {
            't_half': contam_values[0],  # Half-life (days)
            'Kd': contam_values[1],      # Partition coefficient (L/kg)
            'alfak': contam_values[2],   # Kinetic sorption rate (1/s)
            'cpBack': contam_values[3],  # Background pond conc (mg/L)
            'skBack': contam_values[4],  # Background kinetic sorbed (mg/kg)
            'Kvol': contam_values[5],    # Volatilization rate (1/s)
            'Imax': contam_values[6],    # Max plant uptake (mg/m2/s)
            'Km': contam_values[7],      # Michaelis constant (mg/L)
            'Dm': contam_values[8]       # Molecular diffusivity (m2/s)
        }

        return config

    def read_original_config(self, media='Base'):
        """Read original model configuration from Excel files"""
        config = {}

        if not self.excel_params.exists():
            print(f"⚠️  Excel parameters file not found: {self.excel_params}")
            return None

        # Read design parameters
        design_df = pd.read_excel(self.excel_params, sheet_name='design', header=0)
        config['design'] = {
            'Ap': design_df.iloc[0]['Value'],
            'As': design_df.iloc[1]['Value'],
            'Af': design_df.iloc[2]['Value'],
            'hp': design_df.iloc[3]['Value'],
            'HmaxWSUD': design_df.iloc[4]['Value'],
            'hW': design_df.iloc[5]['Value'],
            'Dsz': design_df.iloc[6]['Value'],
            'Df': design_df.iloc[7]['Value'],
            'hPipe': design_df.iloc[8]['Value'],
            'Cs': design_df.iloc[9]['Value'],
            'P': design_df.iloc[10]['Value'],
            'wWeir': design_df.iloc[11]['Value'],
            'kWeir': design_df.iloc[12]['Value'],
            'expWeir': design_df.iloc[13]['Value'],
            'Ks': design_df.iloc[14]['Value']
        }

        # Read geometry parameters
        geom_df = pd.read_excel(self.excel_params, sheet_name='geom')
        config['geom'] = {
            'np': geom_df.iloc[0]['Value'],
            'pd': geom_df.iloc[1]['Value'],
            'n': int(geom_df.iloc[2]['Value']),
            'dt': geom_df.iloc[3]['Value']
        }

        # Read media-specific coefficients
        koef_df = pd.read_excel(self.excel_params, sheet_name='koef')
        if media in koef_df.columns:
            config['media'] = {
                'ro': koef_df[media].iloc[0],    # Bulk density
                'fe': koef_df[media].iloc[1],    # Fraction equilibrium sites
                'foc1': koef_df[media].iloc[2],  # Organic carbon fraction 1
                'foc2': koef_df[media].iloc[3],  # Organic carbon fraction 2
                'alfa': koef_df[media].iloc[12]  # Dispersivity
            }

        return config

    def compare_configs(self):
        """Compare original vs updated configurations"""
        print("\n" + "="*80)
        print("Configuration Comparison: Original vs Updated")
        print("="*80)

        original = self.read_original_config()
        updated = self.read_updated_config()

        if original is None:
            print("\n⚠️  Could not read original configuration")
            return

        print(f"\n{'Parameter':<25} {'Original':<20} {'Updated':<20} {'Match':<10}")
        print("-" * 80)

        # Compare design parameters
        for key in original['design']:
            orig_val = original['design'][key]
            upd_val = updated['design'].get(key, None)
            match = "✓" if upd_val and abs(orig_val - upd_val) < 1e-6 else "✗"
            print(f"{key:<25} {orig_val:<20.4e} {upd_val:<20.4e} {match:<10}")

        print()

        # Compare geometry
        for key in original['geom']:
            orig_val = original['geom'][key]
            upd_val = updated['geom'].get(key, None)
            if isinstance(orig_val, int):
                match = "✓" if upd_val == orig_val else "✗"
            else:
                match = "✓" if upd_val and abs(orig_val - upd_val) < 1e-6 else "✗"
            print(f"{key:<25} {orig_val:<20} {upd_val:<20} {match:<10}")

    def export_to_text_format(self, config_dict):
        """Export a configuration dictionary to updated model text format"""
        # Write design.txt
        design_values = [
            config_dict['design']['Ap'],
            config_dict['design']['As'],
            config_dict['design']['Af'],
            config_dict['design']['hp'],
            config_dict['design']['HmaxWSUD'],
            config_dict['design']['hW'],
            config_dict['design']['Dsz'],
            config_dict['design']['Df'],
            config_dict['design']['hPipe'],
            config_dict['design']['Cs'],
            config_dict['design']['P'],
            config_dict['design']['wWeir'],
            config_dict['design']['kWeir'],
            config_dict['design']['expWeir'],
            config_dict['design']['Ks']
        ]

        output_dir = Path("outputs/comparison_inputs")
        output_dir.mkdir(parents=True, exist_ok=True)

        with open(output_dir / "design.txt", 'w') as f:
            for val in design_values:
                f.write(f"{val}\n")

        # Write geom.txt
        geom_values = [
            config_dict['geom']['np'],
            config_dict['geom']['pd'],
            config_dict['geom']['n'],
            config_dict['geom']['dt']
        ]

        with open(output_dir / "geom.txt", 'w') as f:
            for val in geom_values:
                f.write(f"{val}\n")

        print(f"✓ Exported text format configuration to {output_dir}")
        return output_dir


def main():
    """Compare configurations"""
    adapter = InputAdapter()
    adapter.compare_configs()


if __name__ == '__main__':
    main()
