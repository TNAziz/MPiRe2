#!/usr/bin/env python3
"""
Diagnostic Analysis of Sensitivity Results

Identifies patterns, common issues, and problematic parameter combinations
from sensitivity analysis results.
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import json
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import List, Dict, Tuple
from collections import defaultdict

from project_paths import output_path, plot_path, ensure_directories


class SensitivityDiagnostics:
    """Analyze sensitivity results to identify issues and patterns"""

    def __init__(self, results_file: str = "sensitivity_analysis_results.json"):
        """Load results from JSON file"""
        self.results_file = output_path(results_file)

        if not self.results_file.exists():
            raise FileNotFoundError(f"Results file not found: {self.results_file}")

        with self.results_file.open('r') as f:
            data = json.load(f)

        self.results = data['results']
        self.timestamp = data['timestamp']
        self.n_scenarios = data['n_scenarios']

        print(f"Loaded {self.n_scenarios} scenarios from {self.results_file}")

        ensure_directories()

    def identify_problematic_parameters(self, error_threshold: float = 5.0) -> Dict:
        """
        Identify which parameter ranges cause high mass balance errors

        Returns dict with analysis by parameter
        """
        print("\n" + "="*80)
        print(f"IDENTIFYING PROBLEMATIC PARAMETERS (error threshold: {error_threshold}%)")
        print("="*80)

        successful_results = [r for r in self.results if r['success']]
        high_error_results = [r for r in successful_results
                             if r['mass_balance_error_pct'] > error_threshold]

        print(f"\nTotal successful runs: {len(successful_results)}")
        print(f"High error runs (>{error_threshold}%): {len(high_error_results)}")

        analysis = {
            'n_total': len(successful_results),
            'n_high_error': len(high_error_results),
            'error_threshold': error_threshold,
            'Kd_analysis': {},
            'R_analysis': {},
            'alfak_analysis': {},
            'halfbio_analysis': {},
            'sorption_method_analysis': {}
        }

        # Analyze Kd ranges
        print("\n1. Kd (Partition Coefficient) Analysis:")
        Kd_bins = [0, 10, 100, 1000, 10000, 100000, 1e10]
        Kd_labels = ['0-10', '10-100', '100-1K', '1K-10K', '10K-100K', '>100K']

        for i, (low, high) in enumerate(zip(Kd_bins[:-1], Kd_bins[1:])):
            in_range = [r for r in successful_results
                       if low <= r['Kd'] < high]
            in_range_high_error = [r for r in in_range
                                  if r['mass_balance_error_pct'] > error_threshold]

            if in_range:
                error_rate = len(in_range_high_error) / len(in_range) * 100
                avg_error = np.mean([r['mass_balance_error_pct'] for r in in_range])

                analysis['Kd_analysis'][Kd_labels[i]] = {
                    'count': len(in_range),
                    'high_error_count': len(in_range_high_error),
                    'error_rate_pct': error_rate,
                    'avg_error_pct': avg_error
                }

                print(f"  Kd {Kd_labels[i]:12s} L/kg: {len(in_range):3d} runs, "
                      f"{len(in_range_high_error):3d} high error ({error_rate:5.1f}%), "
                      f"avg error: {avg_error:6.3f}%")

        # Analyze Retardation Factor
        print("\n2. Retardation Factor (R) Analysis:")
        R_bins = [0, 1, 10, 100, 1000, 10000, 1e10]
        R_labels = ['0-1', '1-10', '10-100', '100-1K', '1K-10K', '>10K']

        for i, (low, high) in enumerate(zip(R_bins[:-1], R_bins[1:])):
            in_range = [r for r in successful_results
                       if low <= r['retardation_factor'] < high]
            in_range_high_error = [r for r in in_range
                                  if r['mass_balance_error_pct'] > error_threshold]

            if in_range:
                error_rate = len(in_range_high_error) / len(in_range) * 100
                avg_error = np.mean([r['mass_balance_error_pct'] for r in in_range])

                analysis['R_analysis'][R_labels[i]] = {
                    'count': len(in_range),
                    'high_error_count': len(in_range_high_error),
                    'error_rate_pct': error_rate,
                    'avg_error_pct': avg_error
                }

                print(f"  R {R_labels[i]:12s}: {len(in_range):3d} runs, "
                      f"{len(in_range_high_error):3d} high error ({error_rate:5.1f}%), "
                      f"avg error: {avg_error:6.3f}%")

        # Analyze sorption method
        print("\n3. Sorption Method Analysis:")
        equilibrium_runs = [r for r in successful_results
                           if r.get('used_equilibrium_sorption', False)]
        kinetic_runs = [r for r in successful_results
                       if not r.get('used_equilibrium_sorption', False)]

        equilibrium_high_error = [r for r in equilibrium_runs
                                 if r['mass_balance_error_pct'] > error_threshold]
        kinetic_high_error = [r for r in kinetic_runs
                             if r['mass_balance_error_pct'] > error_threshold]

        if equilibrium_runs:
            eq_error_rate = len(equilibrium_high_error) / len(equilibrium_runs) * 100
            eq_avg_error = np.mean([r['mass_balance_error_pct'] for r in equilibrium_runs])
            print(f"  Equilibrium (R>10): {len(equilibrium_runs):3d} runs, "
                  f"{len(equilibrium_high_error):3d} high error ({eq_error_rate:5.1f}%), "
                  f"avg error: {eq_avg_error:6.3f}%")

            analysis['sorption_method_analysis']['equilibrium'] = {
                'count': len(equilibrium_runs),
                'high_error_count': len(equilibrium_high_error),
                'error_rate_pct': eq_error_rate,
                'avg_error_pct': eq_avg_error
            }

        if kinetic_runs:
            kin_error_rate = len(kinetic_high_error) / len(kinetic_runs) * 100
            kin_avg_error = np.mean([r['mass_balance_error_pct'] for r in kinetic_runs])
            print(f"  Kinetic (R≤10):     {len(kinetic_runs):3d} runs, "
                  f"{len(kinetic_high_error):3d} high error ({kin_error_rate:5.1f}%), "
                  f"avg error: {kin_avg_error:6.3f}%")

            analysis['sorption_method_analysis']['kinetic'] = {
                'count': len(kinetic_runs),
                'high_error_count': len(kinetic_high_error),
                'error_rate_pct': kin_error_rate,
                'avg_error_pct': kin_avg_error
            }

        # Analyze by media type
        print("\n4. Media Type Analysis:")
        media_stats = defaultdict(lambda: {'runs': [], 'high_error': []})

        for r in successful_results:
            media_stats[r['media']]['runs'].append(r)
            if r['mass_balance_error_pct'] > error_threshold:
                media_stats[r['media']]['high_error'].append(r)

        for media in sorted(media_stats.keys()):
            runs = media_stats[media]['runs']
            high_error = media_stats[media]['high_error']
            error_rate = len(high_error) / len(runs) * 100 if runs else 0
            avg_error = np.mean([r['mass_balance_error_pct'] for r in runs]) if runs else 0

            print(f"  {media:15s}: {len(runs):3d} runs, "
                  f"{len(high_error):3d} high error ({error_rate:5.1f}%), "
                  f"avg error: {avg_error:6.3f}%")

        # Analyze by contaminant
        print("\n5. Contaminant Analysis:")
        contam_stats = defaultdict(lambda: {'runs': [], 'high_error': []})

        for r in successful_results:
            contam_stats[r['contaminant']]['runs'].append(r)
            if r['mass_balance_error_pct'] > error_threshold:
                contam_stats[r['contaminant']]['high_error'].append(r)

        # Show top 10 most problematic contaminants
        contam_sorted = sorted(contam_stats.items(),
                              key=lambda x: len(x[1]['high_error']), reverse=True)

        for contam, stats in contam_sorted[:10]:
            runs = stats['runs']
            high_error = stats['high_error']
            error_rate = len(high_error) / len(runs) * 100 if runs else 0
            avg_error = np.mean([r['mass_balance_error_pct'] for r in runs]) if runs else 0

            print(f"  {contam:20s}: {len(runs):3d} runs, "
                  f"{len(high_error):3d} high error ({error_rate:5.1f}%), "
                  f"avg error: {avg_error:6.3f}%")

        return analysis

    def identify_common_issues(self) -> List[Dict]:
        """
        Identify common failure modes and issues

        Returns list of issue descriptions with affected scenarios
        """
        print("\n" + "="*80)
        print("IDENTIFYING COMMON ISSUES")
        print("="*80)

        issues = []

        # Issue 1: Very high Kd values
        extreme_kd = [r for r in self.results
                     if r['success'] and r['Kd'] > 100000]
        if extreme_kd:
            avg_error = np.mean([r['mass_balance_error_pct'] for r in extreme_kd])
            issues.append({
                'issue': 'Extreme Kd values (>100,000 L/kg)',
                'count': len(extreme_kd),
                'avg_error': avg_error,
                'examples': [(r['media'], r['contaminant'], r['Kd'])
                           for r in extreme_kd[:5]]
            })
            print(f"\n⚠️  Issue 1: Extreme Kd values (>100,000 L/kg)")
            print(f"   Affected scenarios: {len(extreme_kd)}")
            print(f"   Average error: {avg_error:.3f}%")
            print(f"   Examples:")
            for media, contam, kd in issues[-1]['examples']:
                print(f"     - {media} + {contam}: Kd = {kd:,.0f} L/kg")

        # Issue 2: Very low alfak (slow sorption kinetics)
        slow_kinetics = [r for r in self.results
                        if r['success'] and r['alfak'] < 1e-6]
        if slow_kinetics:
            avg_error = np.mean([r['mass_balance_error_pct'] for r in slow_kinetics])
            issues.append({
                'issue': 'Very slow sorption kinetics (alfak < 1e-6 s⁻¹)',
                'count': len(slow_kinetics),
                'avg_error': avg_error,
                'examples': [(r['media'], r['contaminant'], r['alfak'])
                           for r in slow_kinetics[:5]]
            })
            print(f"\n⚠️  Issue 2: Very slow sorption kinetics (alfak < 1e-6 s⁻¹)")
            print(f"   Affected scenarios: {len(slow_kinetics)}")
            print(f"   Average error: {avg_error:.3f}%")

        # Issue 3: Very long half-lives (persistent contaminants)
        persistent = [r for r in self.results
                     if r['success'] and r['halfbio_days'] > 10000]
        if persistent:
            avg_error = np.mean([r['mass_balance_error_pct'] for r in persistent])
            issues.append({
                'issue': 'Very persistent contaminants (half-life > 10,000 days)',
                'count': len(persistent),
                'avg_error': avg_error,
                'examples': [(r['media'], r['contaminant'], r['halfbio_days'])
                           for r in persistent[:5]]
            })
            print(f"\n⚠️  Issue 3: Very persistent contaminants (half-life > 10,000 days)")
            print(f"   Affected scenarios: {len(persistent)}")
            print(f"   Average error: {avg_error:.3f}%")

        # Issue 4: Very high retardation factors
        high_retardation = [r for r in self.results
                           if r['success'] and r['retardation_factor'] > 10000]
        if high_retardation:
            avg_error = np.mean([r['mass_balance_error_pct'] for r in high_retardation])
            issues.append({
                'issue': 'Very high retardation (R > 10,000)',
                'count': len(high_retardation),
                'avg_error': avg_error,
                'examples': [(r['media'], r['contaminant'], r['retardation_factor'])
                           for r in high_retardation[:5]]
            })
            print(f"\n⚠️  Issue 4: Very high retardation (R > 10,000)")
            print(f"   Affected scenarios: {len(high_retardation)}")
            print(f"   Average error: {avg_error:.3f}%")
            print(f"   Examples:")
            for media, contam, R in issues[-1]['examples']:
                print(f"     - {media} + {contam}: R = {R:,.0f}")

        # Issue 5: Failed runs
        failed = [r for r in self.results if not r['success']]
        if failed:
            issues.append({
                'issue': 'Model failed to complete',
                'count': len(failed),
                'avg_error': 999.0,
                'examples': [(r['media'], r['contaminant'], r.get('error_message', 'Unknown'))
                           for r in failed[:5]]
            })
            print(f"\n❌ Issue 5: Model failed to complete")
            print(f"   Failed scenarios: {len(failed)}")
            print(f"   Examples:")
            for media, contam, error in issues[-1]['examples']:
                print(f"     - {media} + {contam}: {error}")

        # Issue 6: Low reliability parameters causing high errors
        low_reliability_high_error = [r for r in self.results
                                     if r['success']
                                     and r.get('reliability_Kd') == 5
                                     and r['mass_balance_error_pct'] > 5.0]
        if low_reliability_high_error:
            avg_error = np.mean([r['mass_balance_error_pct'] for r in low_reliability_high_error])
            issues.append({
                'issue': 'Low reliability Kd (score=5) causing high errors',
                'count': len(low_reliability_high_error),
                'avg_error': avg_error,
                'examples': [(r['media'], r['contaminant'], r['mass_balance_error_pct'])
                           for r in low_reliability_high_error[:5]]
            })
            print(f"\n⚠️  Issue 6: Low reliability Kd (score=5) causing high errors")
            print(f"   Affected scenarios: {len(low_reliability_high_error)}")
            print(f"   Average error: {avg_error:.3f}%")

        return issues

    def create_diagnostic_plots(self):
        """Generate diagnostic plots"""
        print("\n" + "="*80)
        print("GENERATING DIAGNOSTIC PLOTS")
        print("="*80)

        successful_results = [r for r in self.results if r['success']]

        if not successful_results:
            print("No successful results to plot")
            return

        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        fig.suptitle('Sensitivity Analysis Diagnostic Plots', fontsize=16, fontweight='bold')

        # Plot 1: Mass balance error vs Kd
        ax = axes[0, 0]
        Kd_values = [r['Kd'] for r in successful_results]
        errors = [r['mass_balance_error_pct'] for r in successful_results]
        ax.loglog(Kd_values, errors, 'o', alpha=0.6)
        ax.axhline(y=5.0, color='r', linestyle='--', label='5% error threshold')
        ax.axhline(y=2.0, color='orange', linestyle='--', label='2% error threshold')
        ax.set_xlabel('Kd (L/kg)', fontweight='bold')
        ax.set_ylabel('Mass Balance Error (%)', fontweight='bold')
        ax.set_title('Error vs Partition Coefficient')
        ax.grid(True, alpha=0.3)
        ax.legend()

        # Plot 2: Mass balance error vs Retardation factor
        ax = axes[0, 1]
        R_values = [r['retardation_factor'] for r in successful_results if r['retardation_factor'] > 0]
        R_errors = [r['mass_balance_error_pct'] for r in successful_results if r['retardation_factor'] > 0]
        ax.loglog(R_values, R_errors, 'o', alpha=0.6, color='green')
        ax.axhline(y=5.0, color='r', linestyle='--', label='5% error threshold')
        ax.axvline(x=10, color='blue', linestyle='--', label='R=10 (equilibrium threshold)')
        ax.set_xlabel('Retardation Factor R', fontweight='bold')
        ax.set_ylabel('Mass Balance Error (%)', fontweight='bold')
        ax.set_title('Error vs Retardation Factor')
        ax.grid(True, alpha=0.3)
        ax.legend()

        # Plot 3: Error distribution histogram
        ax = axes[0, 2]
        ax.hist(errors, bins=30, edgecolor='black', alpha=0.7)
        ax.axvline(x=np.median(errors), color='r', linestyle='--',
                  label=f'Median: {np.median(errors):.3f}%')
        ax.axvline(x=np.mean(errors), color='orange', linestyle='--',
                  label=f'Mean: {np.mean(errors):.3f}%')
        ax.set_xlabel('Mass Balance Error (%)', fontweight='bold')
        ax.set_ylabel('Frequency', fontweight='bold')
        ax.set_title('Error Distribution')
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')

        # Plot 4: Error vs alfak (sorption rate)
        ax = axes[1, 0]
        alfak_values = [r['alfak'] for r in successful_results if r['alfak'] > 0]
        alfak_errors = [r['mass_balance_error_pct'] for r in successful_results if r['alfak'] > 0]
        ax.semilogx(alfak_values, alfak_errors, 'o', alpha=0.6, color='purple')
        ax.axhline(y=5.0, color='r', linestyle='--', label='5% error threshold')
        ax.set_xlabel('alfak (1/s)', fontweight='bold')
        ax.set_ylabel('Mass Balance Error (%)', fontweight='bold')
        ax.set_title('Error vs Sorption Rate Constant')
        ax.grid(True, alpha=0.3)
        ax.legend()

        # Plot 5: Sorption method comparison
        ax = axes[1, 1]
        equilibrium_runs = [r for r in successful_results if r.get('used_equilibrium_sorption', False)]
        kinetic_runs = [r for r in successful_results if not r.get('used_equilibrium_sorption', False)]

        eq_errors = [r['mass_balance_error_pct'] for r in equilibrium_runs]
        kin_errors = [r['mass_balance_error_pct'] for r in kinetic_runs]

        bp_data = []
        labels = []
        if eq_errors:
            bp_data.append(eq_errors)
            labels.append(f'Equilibrium\n(n={len(eq_errors)})')
        if kin_errors:
            bp_data.append(kin_errors)
            labels.append(f'Kinetic\n(n={len(kin_errors)})')

        if bp_data:
            bp = ax.boxplot(bp_data, labels=labels, patch_artist=True)
            for patch in bp['boxes']:
                patch.set_facecolor('lightblue')
            ax.axhline(y=5.0, color='r', linestyle='--', alpha=0.5)
            ax.set_ylabel('Mass Balance Error (%)', fontweight='bold')
            ax.set_title('Error by Sorption Method')
            ax.grid(True, alpha=0.3, axis='y')

        # Plot 6: Media type comparison
        ax = axes[1, 2]
        media_stats = defaultdict(list)
        for r in successful_results:
            media_stats[r['media']].append(r['mass_balance_error_pct'])

        media_names = sorted(media_stats.keys())
        media_errors = [media_stats[m] for m in media_names]

        if media_errors:
            bp = ax.boxplot(media_errors, labels=media_names, patch_artist=True)
            for patch in bp['boxes']:
                patch.set_facecolor('lightgreen')
            ax.axhline(y=5.0, color='r', linestyle='--', alpha=0.5)
            ax.set_ylabel('Mass Balance Error (%)', fontweight='bold')
            ax.set_xlabel('Media Type', fontweight='bold')
            ax.set_title('Error by Media Type')
            ax.grid(True, alpha=0.3, axis='y')
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

        plt.tight_layout()

        plot_file = plot_path('sensitivity_analysis_diagnostics.png')
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        print(f"\n✅ Saved diagnostic plots to {plot_file}")

        plt.close()

    def generate_report(self, output_file: str = "sensitivity_diagnostics_report.txt"):
        """Generate comprehensive diagnostic report"""
        print("\n" + "="*80)
        print("GENERATING COMPREHENSIVE DIAGNOSTIC REPORT")
        print("="*80)

        report = []
        report.append("="*80)
        report.append("SENSITIVITY ANALYSIS DIAGNOSTIC REPORT")
        report.append("="*80)
        report.append(f"\nAnalysis Date: {self.timestamp}")
        report.append(f"Total Scenarios: {self.n_scenarios}")

        # Parameter analysis
        param_analysis = self.identify_problematic_parameters(error_threshold=5.0)

        # Common issues
        issues = self.identify_common_issues()

        report.append("\n" + "="*80)
        report.append("KEY FINDINGS")
        report.append("="*80)

        if issues:
            for i, issue in enumerate(issues, 1):
                report.append(f"\n{i}. {issue['issue']}")
                report.append(f"   Affected scenarios: {issue['count']}")
                report.append(f"   Average error: {issue['avg_error']:.3f}%")

        # Save report
        report_path = output_path(output_file)
        with report_path.open('w') as f:
            f.write('\n'.join(report))

        print(f"\n✅ Saved diagnostic report to {report_path}")

        return report_path


def main():
    """Run diagnostic analysis"""
    diagnostics = SensitivityDiagnostics()

    # Run analyses
    diagnostics.identify_problematic_parameters(error_threshold=5.0)
    diagnostics.identify_common_issues()

    # Create plots
    diagnostics.create_diagnostic_plots()

    # Generate report
    diagnostics.generate_report()


if __name__ == "__main__":
    main()
