#!/usr/bin/env python3
"""
Compare Original Model (Leah's Excel-based) vs Updated Model (modular text-based)

This script runs both model versions with equivalent inputs and compares:
- Hydraulic outputs (flows, depths, saturation)
- Contaminant concentrations (pond, filter, submerged zone)
- Mass balances (removal efficiency, overflow, etc.)
- Computational performance (runtime, memory)

Usage:
    python3 tools/comparison/compare_original_vs_updated.py \
        --media Base \
        --contaminant Copper \
        --duration 73  # days
"""

import sys
import os
import time
import numpy as np
import pandas as pd
from pathlib import Path
import argparse
import matplotlib.pyplot as plt

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from project_paths import OUTPUTS_DIR, DATA_DIR


class ModelComparison:
    """Compare original and updated MPiRe models"""

    def __init__(self, media='Base', contaminant='Copper', duration_days=73):
        self.media = media
        self.contaminant = contaminant
        self.duration_days = duration_days

        self.results = {
            'original': {},
            'updated': {},
            'comparison': {}
        }

    def run_updated_model(self):
        """Run the updated modular model (core/hydraulics.py + core/transport.py)"""
        print("\n" + "="*80)
        print("RUNNING UPDATED MODEL (core/)")
        print("="*80)

        from core import hydraulics, transport

        # Run hydraulics
        start_time = time.time()
        print("\n[1/2] Running hydraulics model...")
        hydraulics.run()
        hydraulics_time = time.time() - start_time
        print(f"✓ Hydraulics completed in {hydraulics_time:.2f}s")

        # Run transport
        start_time = time.time()
        print("\n[2/2] Running transport model...")
        transport.run()
        transport_time = time.time() - start_time
        print(f"✓ Transport completed in {transport_time:.2f}s")

        total_time = hydraulics_time + transport_time

        # Load results
        self.results['updated']['runtime'] = total_time
        self.results['updated']['hydraulics_file'] = OUTPUTS_DIR / 'OUTPUTC2.txt'
        self.results['updated']['concentrations_file'] = OUTPUTS_DIR / 'outC.txt'
        self.results['updated']['mass_balance_file'] = OUTPUTS_DIR / 'mass_balance_summary.csv'

        # Parse mass balance
        if (OUTPUTS_DIR / 'mass_balance_summary.csv').exists():
            mb_df = pd.read_csv(OUTPUTS_DIR / 'mass_balance_summary.csv')
            self.results['updated']['removal_efficiency'] = mb_df['removal_efficiency_pct'].values[0]
            self.results['updated']['mass_balance_error'] = mb_df['mass_balance_error_pct'].values[0]
            self.results['updated']['overflow_pct'] = mb_df['overflow_pct'].values[0]

        print(f"\n✓ Updated model completed in {total_time:.2f}s")
        return self.results['updated']

    def run_original_model(self):
        """Run original model (would need adaptation for file paths)"""
        print("\n" + "="*80)
        print("RUNNING ORIGINAL MODEL (Original Model from Leah/)")
        print("="*80)

        # NOTE: The original model has hardcoded Windows paths and Excel inputs
        # For now, we'll create a placeholder that explains what would be needed

        print("\n⚠️  Original model requires:")
        print("   - Excel input files (MPiRe Contams Input, MPiRe Parameters Input)")
        print("   - CSV hydrograph files")
        print("   - Nutrient_v012525.py module (currently missing)")
        print("   - Path adaptations (Windows -> Linux)")

        self.results['original']['status'] = 'requires_setup'
        self.results['original']['notes'] = 'Needs input file conversion and path fixes'

        return self.results['original']

    def compare_results(self):
        """Compare outputs from both models"""
        print("\n" + "="*80)
        print("COMPARISON RESULTS")
        print("="*80)

        if self.results['original'].get('status') == 'requires_setup':
            print("\n⚠️  Original model not yet runnable - setup required")
            print("\nNext steps to enable comparison:")
            print("1. Convert Excel inputs to text format OR adapt original code paths")
            print("2. Locate/create Nutrient_v012525.py module")
            print("3. Fix hardcoded Windows paths in original scripts")
            print("4. Ensure both models use same input data")
            return

        # If both ran successfully, compare outputs
        updated = self.results['updated']
        original = self.results['original']

        print(f"\nModel Performance Comparison:")
        print(f"{'Metric':<30} {'Updated':<20} {'Original':<20} {'Difference':<20}")
        print("-" * 90)

        # Runtime
        if 'runtime' in updated and 'runtime' in original:
            diff = ((updated['runtime'] - original['runtime']) / original['runtime']) * 100
            print(f"{'Runtime (s)':<30} {updated['runtime']:<20.2f} {original['runtime']:<20.2f} {diff:+.1f}%")

        # Removal efficiency
        if 'removal_efficiency' in updated and 'removal_efficiency' in original:
            diff = updated['removal_efficiency'] - original['removal_efficiency']
            print(f"{'Removal Efficiency (%)':<30} {updated['removal_efficiency']:<20.2f} {original['removal_efficiency']:<20.2f} {diff:+.2f}")

        # Mass balance error
        if 'mass_balance_error' in updated and 'mass_balance_error' in original:
            diff = updated['mass_balance_error'] - original['mass_balance_error']
            print(f"{'Mass Balance Error (%)':<30} {updated['mass_balance_error']:<20.4f} {original['mass_balance_error']:<20.4f} {diff:+.4f}")

    def generate_report(self, output_file=None):
        """Generate detailed comparison report"""
        if output_file is None:
            output_file = OUTPUTS_DIR / f"model_comparison_{self.media}_{self.contaminant}.txt"

        with open(output_file, 'w') as f:
            f.write("="*80 + "\n")
            f.write("MPiRe Model Comparison: Original vs Updated\n")
            f.write("="*80 + "\n\n")

            f.write(f"Configuration:\n")
            f.write(f"  Media: {self.media}\n")
            f.write(f"  Contaminant: {self.contaminant}\n")
            f.write(f"  Duration: {self.duration_days} days\n\n")

            f.write("Updated Model Results:\n")
            f.write("-" * 80 + "\n")
            for key, value in self.results['updated'].items():
                f.write(f"  {key}: {value}\n")

            f.write("\n\nOriginal Model Results:\n")
            f.write("-" * 80 + "\n")
            for key, value in self.results['original'].items():
                f.write(f"  {key}: {value}\n")

        print(f"\n✓ Report saved to: {output_file}")
        return output_file


def main():
    parser = argparse.ArgumentParser(description='Compare original vs updated MPiRe models')
    parser.add_argument('--media', type=str, default='Base',
                       help='Media type (Base, Biochar, GAC, etc.)')
    parser.add_argument('--contaminant', type=str, default='Copper',
                       help='Contaminant name (Copper, Lead, Nickel, etc.)')
    parser.add_argument('--duration', type=int, default=73,
                       help='Simulation duration in days')

    args = parser.parse_args()

    print("\n" + "="*80)
    print("MPiRe Model Comparison: Original vs Updated")
    print("="*80)
    print(f"\nConfiguration:")
    print(f"  Media: {args.media}")
    print(f"  Contaminant: {args.contaminant}")
    print(f"  Duration: {args.duration} days")

    # Create comparison object
    comparison = ModelComparison(
        media=args.media,
        contaminant=args.contaminant,
        duration_days=args.duration
    )

    # Run both models
    try:
        comparison.run_updated_model()
    except Exception as e:
        print(f"\n❌ Updated model failed: {e}")

    try:
        comparison.run_original_model()
    except Exception as e:
        print(f"\n❌ Original model failed: {e}")

    # Compare results
    comparison.compare_results()

    # Generate report
    report_file = comparison.generate_report()

    print("\n" + "="*80)
    print("Comparison Complete!")
    print("="*80)


if __name__ == '__main__':
    main()
