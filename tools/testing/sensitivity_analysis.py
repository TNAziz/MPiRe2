#!/usr/bin/env python3
"""
Sensitivity Analysis Framework for Mass Balance Testing

Systematically tests parameter ranges from Excel database to identify
which combinations cause mass balance issues and numerical instability.
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import subprocess
import sys
import json
import time
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import numpy as np

from parameter_extractor import ParameterExtractor
from project_paths import input_path, output_path, ensure_directories


@dataclass
class SimulationResult:
    """Store results from a single model run"""
    media: str
    contaminant: str
    Kd: float
    alfak: float
    halfbio_days: float
    Kvol_per_day: float
    retardation_factor: float
    mass_balance_error_pct: float
    mass_in: float
    mass_out: float
    mass_stored: float
    mass_reacted: float
    success: bool
    runtime_seconds: float
    error_message: Optional[str] = None
    reliability_Kd: Optional[int] = None
    reliability_alfak: Optional[int] = None
    reliability_halfbio: Optional[int] = None
    peak_effluent_conc: Optional[float] = None
    used_equilibrium_sorption: Optional[bool] = None


class SensitivityAnalyzer:
    """Run systematic sensitivity analysis on parameter ranges"""

    def __init__(self, excel_path: str = "MPiRe contam summary v050825.xlsx"):
        """Initialize with parameter extractor"""
        self.extractor = ParameterExtractor(excel_path)
        self.results: List[SimulationResult] = []
        ensure_directories()

    def run_single_scenario(self, media: str, contaminant: str,
                           timeout: int = 120) -> SimulationResult:
        """
        Run model for a single media-contaminant combination

        Returns SimulationResult with mass balance info
        """
        print(f"\n{'='*80}")
        print(f"Running: {media} + {contaminant}")
        print('='*80)

        start_time = time.time()

        try:
            # Create contam.txt from Excel
            param_info = self.extractor.create_contam_file(media, contaminant,
                                                           backup=True)

            # Calculate retardation factor
            # R = 1 + (ro * fe * Kd) / nf
            # Using typical values: ro=1.5 kg/L, fe=1.0, nf=0.4
            ro = 1.5
            fe = param_info['fe1']
            nf = 0.4
            Kd = param_info['Kd']
            R = 1 + (ro * fe * Kd) / nf

            # Determine if equilibrium sorption will be used (threshold from transport.py)
            R_EQUILIBRIUM_THRESHOLD = 10.0
            use_equilibrium = R > R_EQUILIBRIUM_THRESHOLD

            print(f"\nRetardation factor: R = {R:.2f}")
            print(f"Will use: {'Equilibrium sorption' if use_equilibrium else 'Kinetic sorption'}")

            # Run hydraulics
            print("\n[1/2] Running hydraulics.py...")
            result_hydraulics = subprocess.run(
                [sys.executable, 'hydraulics.py'],
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result_hydraulics.returncode != 0:
                raise RuntimeError(f"Hydraulics failed: {result_hydraulics.stderr}")

            # Run transport
            print("[2/2] Running transport.py...")
            result_transport = subprocess.run(
                [sys.executable, 'transport.py'],
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result_transport.returncode != 0:
                raise RuntimeError(f"Transport failed: {result_transport.stderr}")

            # Parse mass balance from output
            mass_balance = self._parse_mass_balance(result_transport.stdout)

            # Calculate runtime
            runtime = time.time() - start_time

            # Parse peak effluent concentration
            peak_conc = self._parse_peak_concentration()

            # Create result object
            result = SimulationResult(
                media=media,
                contaminant=contaminant,
                Kd=param_info['Kd'],
                alfak=param_info['alfak'],
                halfbio_days=param_info['halfbio_days'],
                Kvol_per_day=param_info['Kvol_per_day'],
                retardation_factor=R,
                mass_balance_error_pct=mass_balance['error_pct'],
                mass_in=mass_balance['mass_in'],
                mass_out=mass_balance['mass_out'],
                mass_stored=mass_balance['mass_stored'],
                mass_reacted=mass_balance['mass_reacted'],
                success=True,
                runtime_seconds=runtime,
                reliability_Kd=param_info['reliability']['Kd'],
                reliability_alfak=param_info['reliability']['alfak'],
                reliability_halfbio=param_info['reliability']['halfbio'],
                peak_effluent_conc=peak_conc,
                used_equilibrium_sorption=use_equilibrium
            )

            # Print summary
            print(f"\n✅ SUCCESS")
            print(f"   Mass balance error: {mass_balance['error_pct']:.4f}%")
            print(f"   Runtime: {runtime:.2f} seconds")
            if peak_conc is not None:
                print(f"   Peak effluent: {peak_conc:.6f} mg/L")

            return result

        except subprocess.TimeoutExpired:
            runtime = time.time() - start_time
            print(f"\n❌ TIMEOUT after {timeout} seconds")
            return SimulationResult(
                media=media,
                contaminant=contaminant,
                Kd=param_info.get('Kd', 0) if 'param_info' in locals() else 0,
                alfak=param_info.get('alfak', 0) if 'param_info' in locals() else 0,
                halfbio_days=param_info.get('halfbio_days', 0) if 'param_info' in locals() else 0,
                Kvol_per_day=param_info.get('Kvol_per_day', 0) if 'param_info' in locals() else 0,
                retardation_factor=0,
                mass_balance_error_pct=999.0,
                mass_in=0, mass_out=0, mass_stored=0, mass_reacted=0,
                success=False,
                runtime_seconds=runtime,
                error_message=f"Timeout after {timeout}s"
            )

        except Exception as e:
            runtime = time.time() - start_time
            print(f"\n❌ ERROR: {str(e)}")
            return SimulationResult(
                media=media,
                contaminant=contaminant,
                Kd=param_info.get('Kd', 0) if 'param_info' in locals() else 0,
                alfak=param_info.get('alfak', 0) if 'param_info' in locals() else 0,
                halfbio_days=param_info.get('halfbio_days', 0) if 'param_info' in locals() else 0,
                Kvol_per_day=param_info.get('Kvol_per_day', 0) if 'param_info' in locals() else 0,
                retardation_factor=0,
                mass_balance_error_pct=999.0,
                mass_in=0, mass_out=0, mass_stored=0, mass_reacted=0,
                success=False,
                runtime_seconds=runtime,
                error_message=str(e)
            )

    def _parse_mass_balance(self, stdout: str) -> Dict:
        """Parse mass balance information from transport.py output"""
        mass_balance = {
            'error_pct': 999.0,
            'mass_in': 0.0,
            'mass_out': 0.0,
            'mass_stored': 0.0,
            'mass_reacted': 0.0
        }

        try:
            lines = stdout.split('\n')
            for i, line in enumerate(lines):
                if 'Total Mass In:' in line:
                    mass_balance['mass_in'] = float(line.split(':')[1].strip().split()[0])
                elif 'Total Mass Out:' in line:
                    mass_balance['mass_out'] = float(line.split(':')[1].strip().split()[0])
                elif 'Final Mass Stored:' in line:
                    mass_balance['mass_stored'] = float(line.split(':')[1].strip().split()[0])
                elif 'Mass Removal (Total):' in line:
                    mass_balance['mass_reacted'] = float(line.split(':')[1].strip().split()[0])
                elif 'Relative Error:' in line:
                    error_str = line.split(':')[1].strip().split()[0]
                    mass_balance['error_pct'] = float(error_str)
        except Exception as e:
            print(f"   Warning: Could not parse mass balance: {e}")

        return mass_balance

    def _parse_peak_concentration(self) -> Optional[float]:
        """Parse peak effluent concentration from output file"""
        try:
            outC_path = output_path('outC.txt')
            if outC_path.exists():
                concentrations = np.loadtxt(outC_path)
                return float(np.max(concentrations))
        except Exception:
            return None

    def run_extreme_kd_analysis(self, threshold: float = 1000,
                                max_scenarios: int = 20) -> List[SimulationResult]:
        """
        Test scenarios with extreme Kd values to identify mass balance issues

        Args:
            threshold: Minimum Kd value to test
            max_scenarios: Maximum number of scenarios to test

        Returns:
            List of SimulationResult objects
        """
        print("\n" + "="*80)
        print(f"EXTREME Kd ANALYSIS (Kd >= {threshold} L/kg)")
        print("="*80)

        extreme_scenarios = self.extractor.get_extreme_kd_scenarios(threshold=threshold)
        print(f"\nFound {len(extreme_scenarios)} scenarios with Kd >= {threshold} L/kg")

        if max_scenarios:
            extreme_scenarios = extreme_scenarios[:max_scenarios]
            print(f"Testing first {max_scenarios} scenarios")

        results = []
        for i, (media, contaminant, kd) in enumerate(extreme_scenarios, 1):
            print(f"\n[{i}/{len(extreme_scenarios)}] Testing: {media} + {contaminant} (Kd = {kd:,.0f} L/kg)")
            result = self.run_single_scenario(media, contaminant)
            results.append(result)
            self.results.append(result)

        return results

    def run_reliability_analysis(self, reliability_level: int = 5,
                                 max_scenarios: int = 10) -> List[SimulationResult]:
        """
        Test scenarios with low reliability (estimated parameters)

        Args:
            reliability_level: Reliability score to test (5 = undocumented estimates)
            max_scenarios: Maximum number of scenarios to test

        Returns:
            List of SimulationResult objects
        """
        print("\n" + "="*80)
        print(f"LOW RELIABILITY ANALYSIS (Reliability = {reliability_level})")
        print("="*80)

        low_rel_scenarios = self.extractor.get_low_reliability_scenarios(
            max_reliability=reliability_level
        )
        print(f"\nFound {len(low_rel_scenarios)} parameters with Reliability {reliability_level}")

        # Group by media-contaminant combination
        scenario_set = set((media, contam) for media, contam, param, rel in low_rel_scenarios)
        scenarios = list(scenario_set)[:max_scenarios]

        print(f"Testing {len(scenarios)} unique media-contaminant combinations")

        results = []
        for i, (media, contaminant) in enumerate(scenarios, 1):
            print(f"\n[{i}/{len(scenarios)}] Testing: {media} + {contaminant}")
            result = self.run_single_scenario(media, contaminant)
            results.append(result)
            self.results.append(result)

        return results

    def run_random_sample(self, n_samples: int = 10) -> List[SimulationResult]:
        """
        Run random sample of scenarios for baseline comparison

        Args:
            n_samples: Number of random scenarios to test

        Returns:
            List of SimulationResult objects
        """
        print("\n" + "="*80)
        print(f"RANDOM SAMPLE ANALYSIS (n = {n_samples})")
        print("="*80)

        media_types = self.extractor.get_available_media()
        contaminants = self.extractor.get_available_contaminants()

        # Remove SRP (uses different mechanism)
        if 'SRP' in contaminants:
            contaminants.remove('SRP')

        # Generate random samples
        np.random.seed(42)  # Reproducible
        scenarios = []
        for _ in range(n_samples):
            media = np.random.choice(media_types)
            contam = np.random.choice(contaminants)
            scenarios.append((media, contam))

        results = []
        for i, (media, contaminant) in enumerate(scenarios, 1):
            print(f"\n[{i}/{len(scenarios)}] Testing: {media} + {contaminant}")
            result = self.run_single_scenario(media, contaminant)
            results.append(result)
            self.results.append(result)

        return results

    def save_results(self, filepath: str = "sensitivity_analysis_results.json"):
        """Save all results to JSON file"""
        output_file = output_path(filepath)

        results_dict = {
            'timestamp': datetime.now().isoformat(),
            'n_scenarios': len(self.results),
            'results': [asdict(r) for r in self.results]
        }

        with output_file.open('w') as f:
            json.dump(results_dict, f, indent=2)

        print(f"\n✅ Saved {len(self.results)} results to {output_file}")
        return output_file

    def generate_summary_report(self) -> str:
        """Generate summary report of all results"""
        if not self.results:
            return "No results to summarize"

        report = []
        report.append("\n" + "="*80)
        report.append("SENSITIVITY ANALYSIS SUMMARY")
        report.append("="*80)

        # Overall statistics
        n_total = len(self.results)
        n_success = sum(1 for r in self.results if r.success)
        n_failed = n_total - n_success

        report.append(f"\nTotal scenarios tested: {n_total}")
        report.append(f"  Successful: {n_success} ({100*n_success/n_total:.1f}%)")
        report.append(f"  Failed: {n_failed} ({100*n_failed/n_total:.1f}%)")

        # Mass balance error statistics (successful runs only)
        successful_results = [r for r in self.results if r.success]
        if successful_results:
            errors = [r.mass_balance_error_pct for r in successful_results]
            report.append(f"\nMass Balance Error Statistics (successful runs):")
            report.append(f"  Min: {min(errors):.4f}%")
            report.append(f"  Max: {max(errors):.4f}%")
            report.append(f"  Mean: {np.mean(errors):.4f}%")
            report.append(f"  Median: {np.median(errors):.4f}%")
            report.append(f"  Std Dev: {np.std(errors):.4f}%")

            # High error cases (> 5%)
            high_error = [r for r in successful_results if r.mass_balance_error_pct > 5.0]
            if high_error:
                report.append(f"\n⚠️  HIGH ERROR CASES (> 5%):")
                report.append(f"  Count: {len(high_error)}")
                for r in sorted(high_error, key=lambda x: x.mass_balance_error_pct, reverse=True):
                    report.append(f"    {r.media:15s} + {r.contaminant:20s}: "
                                f"{r.mass_balance_error_pct:.2f}% error, "
                                f"Kd={r.Kd:,.0f}, R={r.retardation_factor:.1f}")

        # Kd range analysis
        kd_values = [r.Kd for r in successful_results if r.Kd > 0]
        if kd_values:
            report.append(f"\nKd Value Distribution:")
            report.append(f"  Min: {min(kd_values):.3g} L/kg")
            report.append(f"  Max: {max(kd_values):.3g} L/kg")
            report.append(f"  Median: {np.median(kd_values):.3g} L/kg")
            report.append(f"  Range: {max(kd_values)/min(kd_values):.2e}× (orders of magnitude: {np.log10(max(kd_values)/min(kd_values)):.1f})")

        # Retardation factor analysis
        R_values = [r.retardation_factor for r in successful_results if r.retardation_factor > 0]
        if R_values:
            report.append(f"\nRetardation Factor Distribution:")
            report.append(f"  Min: {min(R_values):.3g}")
            report.append(f"  Max: {max(R_values):.3g}")
            report.append(f"  Median: {np.median(R_values):.3g}")

            # Equilibrium vs kinetic
            equilibrium_runs = [r for r in successful_results if r.used_equilibrium_sorption]
            kinetic_runs = [r for r in successful_results if not r.used_equilibrium_sorption]
            report.append(f"\nSorption Method:")
            report.append(f"  Equilibrium (R > 10): {len(equilibrium_runs)} runs")
            report.append(f"  Kinetic (R ≤ 10): {len(kinetic_runs)} runs")

        # Failed runs analysis
        if n_failed > 0:
            report.append(f"\n❌ FAILED RUNS:")
            for r in self.results:
                if not r.success:
                    report.append(f"  {r.media:15s} + {r.contaminant:20s}: {r.error_message}")

        report.append("\n" + "="*80)

        return "\n".join(report)


def main():
    """Run sensitivity analysis"""
    print("="*80)
    print("SENSITIVITY ANALYSIS - Mass Balance Testing")
    print("="*80)

    analyzer = SensitivityAnalyzer()

    # Test extreme Kd scenarios
    print("\nPhase 1: Extreme Kd Analysis")
    extreme_results = analyzer.run_extreme_kd_analysis(threshold=1000, max_scenarios=10)

    # Test low reliability scenarios
    print("\nPhase 2: Low Reliability Analysis")
    reliability_results = analyzer.run_reliability_analysis(reliability_level=5, max_scenarios=5)

    # Test random sample for baseline
    print("\nPhase 3: Random Sample")
    random_results = analyzer.run_random_sample(n_samples=10)

    # Save results
    analyzer.save_results()

    # Generate and print summary
    summary = analyzer.generate_summary_report()
    print(summary)

    # Save summary to file
    summary_path = output_path('sensitivity_analysis_summary.txt')
    with summary_path.open('w') as f:
        f.write(summary)
    print(f"\nSummary saved to {summary_path}")


if __name__ == "__main__":
    main()
