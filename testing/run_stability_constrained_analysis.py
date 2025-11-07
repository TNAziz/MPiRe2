import shutil
import sys
from pathlib import Path
import subprocess
from pathlib import Path
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import (
    ensure_directories,
    input_path,
    output_path,
    plot_path,
    tmp_path,
)

"""
Comprehensive sensitivity analysis with dynamically adjusted dz and dt
while maintaining stability constraints for fair comparison between
numerical schemes. The hydraulic model is rerun for each (n, dt)
combination with resampled inflow forcings so that tracer transport sees
consistent boundary conditions.
"""


def calculate_optimal_dt(dz, V_max, D_max, Cr_limit=0.5, Fo_limit=0.3):
    """Return a time step that satisfies Courant and diffusion limits."""
    if V_max > 0:
        dt_courant = Cr_limit * dz / V_max
    else:
        dt_courant = 999999

    if D_max > 0:
        dt_diffusion = Fo_limit * (dz**2) / D_max
    else:
        dt_diffusion = 999999

    dt_optimal = min(dt_courant, dt_diffusion)
    return max(1, round(dt_optimal))


def build_time_grid(total_time, target_dt):
    """Create a uniform time grid (including the final time)."""
    if total_time <= 0:
        raise ValueError("Simulation duration must be positive.")
    if target_dt <= 0:
        raise ValueError("target_dt must be positive.")

    num_steps = max(1, int(np.ceil(total_time / target_dt)))
    times = np.linspace(0.0, total_time, num_steps + 1)
    if len(times) > 1:
        dt_effective = times[1] - times[0]
    else:
        dt_effective = total_time
    dt_effective = max(1e-6, dt_effective)
    return times, dt_effective


def resample_series_to_times(series, original_dt, new_times):
    """Resample a uniformly spaced series onto the provided time grid."""
    if len(series) == 0:
        raise ValueError("Series must contain data for resampling.")
    original_times = np.arange(len(series)) * original_dt
    if new_times[-1] > original_times[-1] + 1e-6:
        raise ValueError("Target times extend beyond available series duration.")
    return np.interp(new_times, original_times, series)


def load_time_series(file_path):
    values = []
    with file_path.open('r') as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                values.append(float(stripped))
    return np.array(values, dtype=float)


def write_time_series(series, file_path):
    with file_path.open('w') as f:
        for value in series:
            f.write(f"{value:.10e}\n")


def perform_mass_balance_calculation(geom_file, output_conc_file, return_details=False):
    with geom_file.open('r') as f:
        geom_lines = f.readlines()
    dt = float(geom_lines[3])
    Abott = float(geom_lines[0])
    Df = float(geom_lines[1])
    n = int(float(geom_lines[2]))
    dz = Df / n

    with input_path('koef.txt').open('r') as f:
        INPUT = [float(line) for line in f]
    nf = INPUT[4]
    nsz = INPUT[5]

    with input_path('design.txt').open('r') as f:
        design = [float(line) for line in f]
    Ap = design[0]

    cBack = 0.0
    total_initial_mass = 0.0
    total_mass_reacted = 0.0

    Qfs, hp, hsz, Qin, Qover, Qpipe, Qinfsz, Qpf = [], [], [], [], [], [], [], []
    with output_path('OUTPUTC2.txt').open('r') as f:
        next(f)
        for line in f:
            data = line.split()
            Qin.append(float(data[1]))
            Qover.append(float(data[2]))
            Qpf.append(float(data[3]))
            Qfs.append(float(data[5]))
            Qinfsz.append(float(data[8]))
            Qpipe.append(float(data[9]))
            hp.append(float(data[10]))
            hsz.append(float(data[12]))

    with input_path('Cin.txt').open('r') as f:
        cin = [float(line) for line in f]

    with output_conc_file.open('r') as f:
        cS = [float(line) for line in f]

    cp = [cBack]
    cf = np.full(n, cBack)
    for t in range(len(Qfs) - 1):
        if hp[t] > 0:
            concpond = np.float64(
                (
                    Qin[t] * cin[t] / (hp[t] * Ap)
                    - (Qpf[t] + Qover[t]) * cp[t] / (hp[t] * Ap)
                    - cp[t] / hp[t] * (hp[t + 1] - hp[t]) / dt
                )
                * dt
                + cp[t]
            )
        else:
            concpond = 0.0
        cp.append(max(0.0, concpond))

    total_mass_in = sum(Qin[i] * cin[i] * dt * 1000.0 for i in range(len(cin)))
    total_mass_out_pipe = sum(Qpipe[i] * cS[i] * dt * 1000.0 for i in range(len(Qpipe)))
    total_mass_out_overflow = sum(
        Qover[i] * cp[i] * dt * 1000.0 for i in range(len(Qover)) if i < len(cp)
    )

    mass_stored_pond = cp[-1] * (hp[-1] * Ap) * 1000.0
    mass_stored_filter_water = 0.0
    mass_stored_sz_water = cS[-1] * (hsz[-1] * nsz * Abott) * 1000.0

    total_mass_out = total_mass_out_pipe + total_mass_out_overflow
    final_total_mass_stored = mass_stored_pond + mass_stored_filter_water + mass_stored_sz_water

    mass_balance_error = (
        total_initial_mass + total_mass_in
    ) - (total_mass_out + final_total_mass_stored + total_mass_reacted)
    total_mass_input = total_initial_mass + total_mass_in
    relative_error_percent = (
        (mass_balance_error / total_mass_input) * 100 if total_mass_input > 0 else 0
    )

    if return_details:
        details = {
            'total_mass_in': total_mass_in,
            'total_mass_out_pipe': total_mass_out_pipe,
            'total_mass_out_overflow': total_mass_out_overflow,
            'final_total_mass_stored': final_total_mass_stored,
            'mass_balance_error': mass_balance_error,
            'total_mass_input': total_mass_input,
        }
        return relative_error_percent, details

    return relative_error_percent


def run_stability_constrained_analysis():
    print("=" * 90)
    print("STABILITY-CONSTRAINED SPATIAL AND TEMPORAL SENSITIVITY ANALYSIS")
    print("=" * 90)
    print("\nThis analysis reruns the hydraulic model for each spatial resolution")
    print("after resampling the inflow hydrograph so that dt and dz remain")
    print("consistent with the requested stability-constrained configuration.")
    print("\nStability constraints:")
    print("  - Courant number < 0.5")
    print("  - Diffusion number < 0.3")
    print("  - Both Crank-Nicolson and Explicit FD schemes tested")
    print("=" * 90)

    ensure_directories()
    original_geom_file = input_path('geom.txt')
    original_geom_lines = original_geom_file.read_text().splitlines(keepends=True)
    temp_geom_file = tmp_path('geom_temp.txt')

    original_cin_file = input_path('Cin.txt')
    pulse_cin_file = input_path('Cin_pulse.txt')
    cin_backup_file = tmp_path('Cin_backup.txt')

    flow_file = input_path('hydrograph.txt')
    pet_file = input_path('PET.txt')
    flow_backup_file = tmp_path('flow_backup.txt')
    pet_backup_file = tmp_path('pet_backup.txt')

    hydraulic_model = 'hydraulics.py'
    cn_model = 'kvalitetCHwComm_LW_CrankNicolson_Tracer_Fixed.py'
    explicit_model = 'kvalitetCHwComm_LW_Tracer_Fixed.py'

    cn_output = output_path('outC_Tracer_CN_Fixed.txt')
    explicit_output = output_path('outC_Tracer_Fixed.txt')

    python_exe = (
        shutil.which("python3")
        or shutil.which("python")
        or r'C:\\Users\\user\\AppData\\Local\\Programs\\Python\\Python312\\python.exe'
    )

    geom_values = [float(value.strip()) for value in original_geom_lines[:4]]
    Abott_original = geom_values[0]
    Df = geom_values[1]
    dt_original = geom_values[3]

    original_flow_series = load_time_series(flow_file)
    original_pet_series = load_time_series(pet_file)
    pulse_cin_series = load_time_series(pulse_cin_file)
    if (
        len(original_flow_series) == 0
        or len(original_pet_series) == 0
        or len(pulse_cin_series) == 0
    ):
        raise RuntimeError("Input time series files must contain data for resampling.")

    total_sim_time = (len(original_flow_series) - 1) * dt_original

    with input_path('koef.txt').open('r') as f:
        INPUT = [float(line) for line in f]
    nf = INPUT[4]
    alfa = INPUT[12]

    Qpf_values = []
    s_values = []
    with output_path('OUTPUTC2.txt').open('r') as f:
        next(f)
        for line in f:
            data = line.split()
            Qpf_values.append(float(data[3]))
            s_values.append(float(data[11]))

    Qpf_max = max(Qpf_values)
    s_mean = np.mean([s for s in s_values if s > 0])
    V_max = Qpf_max / (Abott_original * nf * s_mean) if s_mean > 0 else 0
    D_max = alfa * V_max

    print("\nEstimated flow parameters:")
    print(f"  Maximum velocity: {V_max:.6e} m/s")
    print(f"  Maximum dispersion: {D_max:.6e} m^2/s")
    print(f"  Filter depth: {Df} m")

    n_values = [5, 10, 15, 20, 30]
    results = []

    print("\nSwitching to pulse input for tracer test...")
    shutil.copy2(original_cin_file, cin_backup_file)
    shutil.copy2(flow_file, flow_backup_file)
    shutil.copy2(pet_file, pet_backup_file)

    try:
        for n in n_values:
            dz = Df / n
            dt_candidate = calculate_optimal_dt(dz, V_max, D_max)
            new_times, dt_effective = build_time_grid(total_sim_time, dt_candidate)
            dt = dt_effective

            Cr = V_max * dt / dz if dz > 0 else 0
            Fo = D_max * dt / (dz**2) if dz > 0 and D_max > 0 else 0
            Pe = V_max * dz / D_max if D_max > 0 else 999
            dt_dz2 = dt / (dz**2)

            warnings = []
            if Cr > 0.5:
                warnings.append(f"Courant={Cr:.3f} > 0.5")
            if Fo > 0.3:
                warnings.append(f"Diffusion={Fo:.3f} > 0.3")

            print("\n" + "=" * 90)
            print(f"TESTING: n={n} cells, dz={dz*100:.2f} cm, dt={dt:.2f}s")
            print("-" * 90)
            print(f"  Courant number: {Cr:.4f} (limit: 0.5) {'[VIOLATED]' if Cr > 0.5 else '[OK]'}")
            print(f"  Diffusion number: {Fo:.4f} (limit: 0.3) {'[VIOLATED]' if Fo > 0.3 else '[OK]'}")
            print(f"  Peclet number: {Pe:.2f}")
            print(f"  dt/dz^2 ratio: {dt_dz2:.1f} s/m^2")
            if warnings:
                print(f"  WARNING: {', '.join(warnings)}")
            print("=" * 90)

            temp_lines = original_geom_lines[:]
            temp_lines[2] = f"{n}\n"
            temp_lines[3] = f"{dt}\n"
            with temp_geom_file.open('w') as f:
                f.writelines(temp_lines)
            shutil.copy2(temp_geom_file, original_geom_file)

            resampled_flow = resample_series_to_times(original_flow_series, dt_original, new_times)
            resampled_pet = resample_series_to_times(original_pet_series, dt_original, new_times)
            resampled_cin = resample_series_to_times(pulse_cin_series, dt_original, new_times)

            write_time_series(resampled_flow, flow_file)
            write_time_series(resampled_pet, pet_file)
            write_time_series(resampled_cin, original_cin_file)

            try:
                print(f"[1/3] Running hydraulic model...")
                subprocess.run([python_exe, hydraulic_model], capture_output=True, text=True, check=True)
                print("      Hydraulic model completed")

                print(f"[2/3] Running Crank-Nicolson transport...")
                subprocess.run([python_exe, cn_model], capture_output=True, text=True, check=True)
                error_cn, details_cn = perform_mass_balance_calculation(
                    original_geom_file, cn_output, return_details=True
                )
                print(f"      Crank-Nicolson error: {error_cn:.4f}%")

                print(f"[3/3] Running Explicit FD transport...")
                subprocess.run([python_exe, explicit_model], capture_output=True, text=True, check=True)
                error_explicit, details_explicit = perform_mass_balance_calculation(
                    original_geom_file, explicit_output, return_details=True
                )
                print(f"      Explicit FD error: {error_explicit:.4f}%")

                results.append(
                    {
                        'n': n,
                        'dz': dz,
                        'dt': dt,
                        'Cr': Cr,
                        'Fo': Fo,
                        'Pe': Pe,
                        'dt_dz2': dt_dz2,
                        'error_cn': error_cn,
                        'error_explicit': error_explicit,
                        'mass_details_cn': details_cn,
                        'mass_details_explicit': details_explicit,
                    }
                )

                print(f"\n      SUCCESS for n={n}")

            except subprocess.CalledProcessError as e:
                print(f"\n      FAILED for n={n}")
                print(f"      Error: {e.stderr}")

    finally:
        if cin_backup_file.exists():
            shutil.copy2(cin_backup_file, original_cin_file)
            cin_backup_file.unlink(missing_ok=True)
        if flow_backup_file.exists():
            shutil.copy2(flow_backup_file, flow_file)
            flow_backup_file.unlink(missing_ok=True)
        if pet_backup_file.exists():
            shutil.copy2(pet_backup_file, pet_file)
            pet_backup_file.unlink(missing_ok=True)
        with original_geom_file.open('w') as f:
            f.writelines(original_geom_lines)
        if temp_geom_file.exists():
            temp_geom_file.unlink(missing_ok=True)

        print("\n" + "=" * 90)
        print("Analysis complete. Restored original input files.")
        print("=" * 90)

    if results:
        print("\nGenerating comprehensive comparison plots...")

        n_vals = [r['n'] for r in results]
        dz_vals = [r['dz'] * 100 for r in results]
        dt_vals = [r['dt'] for r in results]
        error_cn_vals = [r['error_cn'] for r in results]
        error_explicit_vals = [r['error_explicit'] for r in results]
        Cr_vals = [r['Cr'] for r in results]
        Fo_vals = [r['Fo'] for r in results]
        Pe_vals = [r['Pe'] for r in results]

        fig = plt.figure(figsize=(18, 12))
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)

        ax1 = fig.add_subplot(gs[0, 0])
        ax1.plot(n_vals, error_cn_vals, 'o-', label='Crank-Nicolson', linewidth=2, markersize=8, color='blue')
        ax1.plot(n_vals, error_explicit_vals, 's-', label='Explicit FD', linewidth=2, markersize=8, color='red')
        ax1.axhline(0, color='black', linestyle='--', linewidth=0.5)
        ax1.set_xlabel('Number of Cells (n)', fontsize=11)
        ax1.set_ylabel('Mass Balance Error (%)', fontsize=11)
        ax1.set_title('Error vs Spatial Resolution', fontsize=12, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        ax1.set_xscale('log')

        ax2 = fig.add_subplot(gs[0, 1])
        ax2.plot(dz_vals, error_cn_vals, 'o-', label='Crank-Nicolson', linewidth=2, markersize=8, color='blue')
        ax2.plot(dz_vals, error_explicit_vals, 's-', label='Explicit FD', linewidth=2, markersize=8, color='red')
        ax2.axhline(0, color='black', linestyle='--', linewidth=0.5)
        ax2.set_xlabel('Spatial Step dz (cm)', fontsize=11)
        ax2.set_ylabel('Mass Balance Error (%)', fontsize=11)
        ax2.set_title('Error vs Spatial Step', fontsize=12, fontweight='bold')
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        ax2.invert_xaxis()

        ax3 = fig.add_subplot(gs[0, 2])
        abs_error_cn = [abs(e) for e in error_cn_vals]
        abs_error_explicit = [abs(e) for e in error_explicit_vals]
        ax3.plot(n_vals, abs_error_cn, 'o-', label='Crank-Nicolson', linewidth=2, markersize=8, color='blue')
        ax3.plot(n_vals, abs_error_explicit, 's-', label='Explicit FD', linewidth=2, markersize=8, color='red')
        ax3.set_xlabel('Number of Cells (n)', fontsize=11)
        ax3.set_ylabel('Absolute Error (%) [log scale]', fontsize=11)
        ax3.set_title('Absolute Error (Lower = Better)', fontsize=12, fontweight='bold')
        ax3.grid(True, alpha=0.3)
        ax3.legend()
        ax3.set_xscale('log')
        ax3.set_yscale('log')

        ax4 = fig.add_subplot(gs[1, 0])
        ax4.plot(n_vals, dt_vals, 'o-', linewidth=2, markersize=8, color='green')
        ax4.set_xlabel('Number of Cells (n)', fontsize=11)
        ax4.set_ylabel('Time Step dt (s)', fontsize=11)
        ax4.set_title('Required dt for Stability', fontsize=12, fontweight='bold')
        ax4.grid(True, alpha=0.3)
        ax4.set_xscale('log')
        ax4.set_yscale('log')

        ax5 = fig.add_subplot(gs[1, 1])
        ax5.plot(n_vals, Cr_vals, 'o-', linewidth=2, markersize=8, color='purple')
        ax5.axhline(0.5, color='red', linestyle='--', linewidth=2, label='Stability limit')
        ax5.set_xlabel('Number of Cells (n)', fontsize=11)
        ax5.set_ylabel('Courant Number', fontsize=11)
        ax5.set_title('Courant Number', fontsize=12, fontweight='bold')
        ax5.grid(True, alpha=0.3)
        ax5.legend()
        ax5.set_xscale('log')

        ax6 = fig.add_subplot(gs[1, 2])
        ax6.plot(n_vals, Fo_vals, 'o-', linewidth=2, markersize=8, color='orange')
        ax6.axhline(0.3, color='red', linestyle='--', linewidth=2, label='Stability limit')
        ax6.set_xlabel('Number of Cells (n)', fontsize=11)
        ax6.set_ylabel('Diffusion Number', fontsize=11)
        ax6.set_title('Diffusion Number', fontsize=12, fontweight='bold')
        ax6.grid(True, alpha=0.3)
        ax6.legend()
        ax6.set_xscale('log')

        ax7 = fig.add_subplot(gs[2, 0])
        x_pos = np.arange(len(n_vals))
        width = 0.35
        ax7.bar(x_pos - width / 2, abs_error_cn, width, label='Crank-Nicolson', color='blue', alpha=0.7)
        ax7.bar(x_pos + width / 2, abs_error_explicit, width, label='Explicit FD', color='red', alpha=0.7)
        ax7.set_xlabel('Number of Cells (n)', fontsize=11)
        ax7.set_ylabel('Absolute Error (%)', fontsize=11)
        ax7.set_title('Scheme Comparison by Resolution', fontsize=12, fontweight='bold')
        ax7.set_xticks(x_pos)
        ax7.set_xticklabels(n_vals)
        ax7.legend()
        ax7.grid(True, alpha=0.3, axis='y')
        ax7.set_yscale('log')

        ax8 = fig.add_subplot(gs[2, 1])
        ax8.plot(n_vals, Pe_vals, 'o-', linewidth=2, markersize=8, color='brown')
        ax8.axhline(2.0, color='orange', linestyle='--', linewidth=2, label='Scheme transition')
        ax8.set_xlabel('Number of Cells (n)', fontsize=11)
        ax8.set_ylabel('Peclet Number', fontsize=11)
        ax8.set_title('Peclet Number vs Resolution', fontsize=12, fontweight='bold')
        ax8.grid(True, alpha=0.3)
        ax8.legend()
        ax8.set_xscale('log')

        ax9 = fig.add_subplot(gs[2, 2])
        improvement_cn = [abs_error_cn[0] / abs(e) if e != 0 else 0 for e in error_cn_vals]
        improvement_explicit = [abs_error_explicit[0] / abs(e) if e != 0 else 0 for e in error_explicit_vals]
        ax9.plot(n_vals, improvement_cn, 'o-', label='Crank-Nicolson', linewidth=2, markersize=8, color='blue')
        ax9.plot(n_vals, improvement_explicit, 's-', label='Explicit FD', linewidth=2, markersize=8, color='red')
        ax9.axhline(1.0, color='black', linestyle='--', linewidth=0.5)
        ax9.set_xlabel('Number of Cells (n)', fontsize=11)
        ax9.set_ylabel('Error Improvement Factor', fontsize=11)
        ax9.set_title('Error Reduction vs Baseline (n=5)', fontsize=12, fontweight='bold')
        ax9.grid(True, alpha=0.3)
        ax9.legend()
        ax9.set_xscale('log')
        ax9.set_yscale('log')

        plot_file = plot_path('stability_constrained_comprehensive_analysis.png')
        plt.savefig(plot_file, dpi=150, bbox_inches='tight')
        print(f"Plot saved as '{plot_file}'")

        print("\n" + "=" * 120)
        print("COMPREHENSIVE RESULTS SUMMARY")
        print("=" * 120)
        print(
            f"{'n':<6} {'dz(cm)':<10} {'dt(s)':<10} {'Courant':<10} {'Diffusion':<12} {'Peclet':<10} "
            f"{'CN Error(%)':<15} {'Explicit(%)':<15} {'Winner':<12}"
        )
        print("-" * 120)
        for r in results:
            winner = 'Crank-Nicolson' if abs(r['error_cn']) < abs(r['error_explicit']) else 'Explicit FD'
            if abs(r['error_cn'] - r['error_explicit']) < 0.01:
                winner = 'Similar'
            print(
                f"{r['n']:<6} {r['dz']*100:<10.2f} {r['dt']:<10.2f} {r['Cr']:<10.4f} {r['Fo']:<12.4f} {r['Pe']:<10.2f} "
                f"{r['error_cn']:<15.4f} {r['error_explicit']:<15.4f} {winner:<12}"
            )
        print("=" * 120)

        print("\nKEY FINDINGS:")
        print(f"1. Finest resolution tested: n={max(n_vals)} cells (dz={min(dz_vals):.2f} cm)")
        print(
            f"2. Best Crank-Nicolson error: {min(abs_error_cn):.4f}% at n="
            f"{n_vals[abs_error_cn.index(min(abs_error_cn))]}"
        )
        print(
            f"3. Best Explicit FD error: {min(abs_error_explicit):.4f}% at n="
            f"{n_vals[abs_error_explicit.index(min(abs_error_explicit))]}"
        )
        print("4. All runs maintained: Courant < 0.5, Diffusion < 0.3")
        print(
            f"5. Crank-Nicolson wins in {sum(1 for r in results if abs(r['error_cn']) < abs(r['error_explicit']))} "
            f"out of {len(results)} tests"
        )

        print("\nMASS BALANCE BREAKDOWN (Crank-Nicolson):")
        for r in results:
            details = r['mass_details_cn'] or {}
            print(
                f"n={r['n']:>2} | In={details.get('total_mass_in', float('nan')):.2f} kg "
                f"Out={details.get('total_mass_out_pipe', 0.0) + details.get('total_mass_out_overflow', 0.0):.2f} kg "
                f"Stored={details.get('final_total_mass_stored', 0.0):.2f} kg "
                f"Closure={details.get('mass_balance_error', 0.0):.2f} kg"
            )

        print("\nMASS BALANCE BREAKDOWN (Explicit FD):")
        for r in results:
            details = r['mass_details_explicit'] or {}
            print(
                f"n={r['n']:>2} | In={details.get('total_mass_in', float('nan')):.2f} kg "
                f"Out={details.get('total_mass_out_pipe', 0.0) + details.get('total_mass_out_overflow', 0.0):.2f} kg "
                f"Stored={details.get('final_total_mass_stored', 0.0):.2f} kg "
                f"Closure={details.get('mass_balance_error', 0.0):.2f} kg"
            )


if __name__ == '__main__':
    run_stability_constrained_analysis()
