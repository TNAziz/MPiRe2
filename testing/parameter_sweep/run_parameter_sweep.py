#!/usr/bin/env python3
"""
Contaminant Parameter Sweep Framework

Systematically test model reliability across ranges of:
- Degradation rate (half-life)
- Sorption coefficient (Kd)
- Volatilization rate (Kvol)

Objectives:
1. Validate mass balance closure across parameter space
2. Identify problematic parameter combinations
3. Calculate sensitivity coefficients
4. Define reliable operating envelope
"""

import sys
from pathlib import Path
import numpy as np
import subprocess
import shutil
import time
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from project_paths import input_path, output_path, ensure_directories

class ParameterSweep:
    """
    Manages contaminant parameter sweeps
    """

    def __init__(self, base_contam_file='contam.txt'):
        """Initialize with base contaminant file"""
        self.base_contam = input_path(base_contam_file)
        self.backup_file = input_path('contam.txt.sweep_backup')
        self.results_dir = Path(__file__).parent / 'results'
        self.results_dir.mkdir(exist_ok=True, parents=True)

        # Read baseline parameters
        self.baseline_params = self._read_contam_file()

    def _read_contam_file(self):
        """Read current contaminant parameters"""
        with self.base_contam.open('r') as f:
            lines = [line.strip() for line in f.readlines()]

        params = {
            'HalfBio': float(lines[0]),      # Half-life (hours)
            'Kd1': float(lines[1]),          # Sorption coefficient (L/kg)
            'alfak1': float(lines[2]),       # Rate constant
            'HalfPhoto': float(lines[3]),    # Photodegradation half-life
            'HalfHydro': float(lines[4]),    # Hydrolysis half-life
            'foc': float(lines[5]),          # Fraction organic carbon
            'Koc': float(lines[6]),          # Organic carbon partition coefficient
            'fe': float(lines[7]),           # Fraction exchangeable
            'Kvol': float(lines[8]),         # Volatilization rate (m/s)
        }

        return params

    def _write_contam_file(self, params):
        """Write modified contaminant parameters"""
        lines = [
            f"{params['HalfBio']}\n",
            f"{params['Kd1']}\n",
            f"{params['alfak1']}\n",
            f"{params['HalfPhoto']}\n",
            f"{params['HalfHydro']}\n",
            f"{params['foc']}\n",
            f"{params['Koc']}\n",
            f"{params['fe']}\n",
            f"{params['Kvol']}\n",
        ]

        with self.base_contam.open('w') as f:
            f.writelines(lines)

    def backup_contam(self):
        """Backup original contaminant file"""
        shutil.copy(self.base_contam, self.backup_file)
        print(f"✓ Backed up contaminant parameters to {self.backup_file}")

    def restore_contam(self):
        """Restore original contaminant file"""
        if self.backup_file.exists():
            shutil.copy(self.backup_file, self.base_contam)
            print(f"✓ Restored original contaminant parameters")

    def run_model(self, run_hydraulics=False, verbose=False):
        """
        Run hydraulic and transport models

        Returns:
            dict: Results including mass balance error, removal efficiency, etc.
        """
        base_dir = Path(__file__).parent.parent.parent

        # Run hydraulics if requested
        if run_hydraulics:
            cmd = ['python3', str(base_dir / 'hydraulics.py')]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                return {'error': 'Hydraulics failed', 'stderr': result.stderr}

        # Run transport model
        cmd = ['python3', str(base_dir / 'transport.py')]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            return {'error': 'Transport failed', 'stderr': result.stderr}

        # Parse output for mass balance
        output = result.stdout
        results = self._parse_transport_output(output)

        if verbose:
            print(f"  Mass balance error: {results.get('relative_error', 'N/A'):.4f}%")
            print(f"  Removal efficiency: {results.get('removal_efficiency', 'N/A'):.2f}%")

        return results

    def _parse_transport_output(self, output):
        """Parse transport model output for key metrics"""
        results = {}

        try:
            lines = output.split('\n')
            for i, line in enumerate(lines):
                if 'Total Mass In:' in line:
                    results['mass_in'] = float(line.split(':')[1].strip().split()[0])
                elif 'Total Mass Out:' in line:
                    results['mass_out'] = float(line.split(':')[1].strip().split()[0])
                elif 'Final Mass Stored:' in line:
                    results['mass_stored'] = float(line.split(':')[1].strip().split()[0])
                elif 'Mass Removal (Total):' in line:
                    results['mass_reacted'] = float(line.split(':')[1].strip().split()[0])
                elif '- Biodegraded:' in line:
                    results['mass_biodegraded'] = float(line.split(':')[1].strip().split()[0])
                elif '- Volatilized:' in line:
                    results['mass_volatilized'] = float(line.split(':')[1].strip().split()[0])
                elif 'Mass Balance Error:' in line:
                    results['mass_balance_error'] = float(line.split(':')[1].strip().split()[0])
                elif 'Relative Error:' in line:
                    error_str = line.split(':')[1].strip().split()[0]
                    results['relative_error'] = float(error_str)

            # Calculate removal efficiency (% of input removed via all pathways)
            if 'mass_in' in results and 'mass_reacted' in results:
                results['removal_efficiency'] = (results['mass_reacted'] / results['mass_in']) * 100

            # Calculate total removal (reacted + stored)
            if 'mass_in' in results and 'mass_reacted' in results and 'mass_stored' in results:
                total_removed = results['mass_reacted'] + results['mass_stored']
                results['total_removal'] = (total_removed / results['mass_in']) * 100

        except Exception as e:
            results['parse_error'] = str(e)

        return results

    def sweep_single_parameter(self, param_name, param_values, run_name=None):
        """
        Sweep a single parameter while keeping others constant

        Args:
            param_name: Name of parameter to sweep (HalfBio, Kd1, Kvol)
            param_values: List of values to test
            run_name: Optional name for this sweep run

        Returns:
            dict: Results for each parameter value
        """
        if run_name is None:
            run_name = f"{param_name}_sweep_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        print("="*70)
        print(f"SINGLE PARAMETER SWEEP: {param_name}")
        print("="*70)
        print(f"Test values: {param_values}")
        print(f"Baseline parameters: {self.baseline_params}")
        print()

        self.backup_contam()

        results = []

        for i, value in enumerate(param_values, 1):
            print(f"\n[{i}/{len(param_values)}] Testing {param_name} = {value}")

            # Modify parameters
            test_params = self.baseline_params.copy()
            test_params[param_name] = value

            # Special handling for degradation: update rate constant
            if param_name == 'HalfBio':
                if value > 0:
                    test_params['alfak1'] = np.log(2) / value  # k = ln(2) / t_half
                else:
                    test_params['alfak1'] = 0.0

            self._write_contam_file(test_params)

            # Run model
            start_time = time.time()
            result = self.run_model(run_hydraulics=False, verbose=True)
            runtime = time.time() - start_time

            result['param_name'] = param_name
            result['param_value'] = value
            result['runtime'] = runtime

            results.append(result)

        # Restore original parameters
        self.restore_contam()

        # Save results
        self._save_sweep_results(results, run_name)

        return results

    def sweep_two_parameters(self, param1_name, param1_values, param2_name, param2_values, run_name=None):
        """
        Sweep two parameters to create response surface

        Args:
            param1_name: First parameter name
            param1_values: Values for first parameter
            param2_name: Second parameter name
            param2_values: Values for second parameter
            run_name: Optional name for this sweep run

        Returns:
            dict: 2D grid of results
        """
        if run_name is None:
            run_name = f"{param1_name}_vs_{param2_name}_sweep_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        print("="*70)
        print(f"TWO PARAMETER SWEEP: {param1_name} vs {param2_name}")
        print("="*70)
        print(f"{param1_name} values: {param1_values}")
        print(f"{param2_name} values: {param2_values}")
        print(f"Total combinations: {len(param1_values) * len(param2_values)}")
        print()

        self.backup_contam()

        results = []
        total = len(param1_values) * len(param2_values)
        count = 0

        for val1 in param1_values:
            for val2 in param2_values:
                count += 1
                print(f"\n[{count}/{total}] Testing {param1_name}={val1}, {param2_name}={val2}")

                # Modify parameters
                test_params = self.baseline_params.copy()
                test_params[param1_name] = val1
                test_params[param2_name] = val2

                # Handle rate constant updates
                if param1_name == 'HalfBio' or param2_name == 'HalfBio':
                    halflife = test_params['HalfBio']
                    if halflife > 0:
                        test_params['alfak1'] = np.log(2) / halflife
                    else:
                        test_params['alfak1'] = 0.0

                self._write_contam_file(test_params)

                # Run model
                start_time = time.time()
                result = self.run_model(run_hydraulics=False, verbose=True)
                runtime = time.time() - start_time

                result['param1_name'] = param1_name
                result['param1_value'] = val1
                result['param2_name'] = param2_name
                result['param2_value'] = val2
                result['runtime'] = runtime

                results.append(result)

        # Restore original parameters
        self.restore_contam()

        # Save results
        self._save_sweep_results(results, run_name)

        return results

    def _save_sweep_results(self, results, run_name):
        """Save sweep results to CSV"""
        import csv

        output_file = self.results_dir / f"{run_name}.csv"

        if not results:
            print("⚠ No results to save")
            return

        # Get all keys from results
        keys = set()
        for r in results:
            keys.update(r.keys())
        keys = sorted(keys)

        with output_file.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(results)

        print(f"\n✓ Results saved to: {output_file}")

def main():
    """Example usage"""
    sweep = ParameterSweep()

    print("="*70)
    print("CONTAMINANT PARAMETER SWEEP FRAMEWORK")
    print("="*70)
    print(f"\nBaseline parameters:")
    for key, val in sweep.baseline_params.items():
        print(f"  {key:12s} = {val}")

    print("\n" + "="*70)
    print("EXAMPLE SWEEPS")
    print("="*70)
    print("\n1. Half-life sweep")
    print("2. Sorption coefficient sweep")
    print("3. Volatilization sweep")
    print("4. Half-life vs Sorption (2D)")
    print("\nRun individual sweeps by calling specific functions.")

if __name__ == '__main__':
    main()
