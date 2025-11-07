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

def perform_mass_balance_calculation(geom_file, output_conc_file):
    """
    Reads all necessary files and performs a comprehensive mass balance.
    Returns the relative error percentage.
    """
    # Read all necessary data from files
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

    # Since this is a tracer, many parameters are zero
    cBack = 0.0
    total_initial_mass = 0.0
    total_mass_reacted = 0.0

    # Read time-series data
    Qfs, hp, hsz, Qin, Qover, Qpipe, Qinfsz, Qpf = [], [], [], [], [], [], [], []
    with output_path('OUTPUTC2.txt').open('r') as f:
        next(f) # skip header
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

    # This is a simplified version of the logic in the main script
    # to get final pond and filter concentrations for the mass balance.
    # It is not a re-simulation.
    cp = [cBack]
    cf = np.full(n, cBack)
    for t in range(len(Qfs)-1):
        if hp[t] > 0:
            concpond = np.float64((Qin[t]*cin[t]/(hp[t]*Ap)-(Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap)-cp[t]/hp[t]*(hp[t+1]-hp[t])/dt)*dt+cp[t])
        else:
            concpond = 0.0
        cp.append(max(0.0, concpond))

    # Calculate total mass in and out over the simulation
    # Calculate total mass in and out over the simulation using explicit loops for robustness
    total_mass_in = 0
    for i in range(len(cin)):
        total_mass_in += Qin[i] * cin[i] * dt * 1000.0

    total_mass_out_pipe = 0
    for i in range(len(Qpipe)):
        total_mass_out_pipe += Qpipe[i] * cS[i] * dt * 1000.0

    total_mass_out_overflow = 0
    for i in range(len(Qover)):
        # cp has one less value than Qover, so we can only loop this far
        if i < len(cp):
            total_mass_out_overflow += Qover[i] * cp[i] * dt * 1000.0

    # Calculate final stored mass
    mass_stored_pond = cp[-1] * (hp[-1] * Ap) * 1000.0
    # We don't have final filter concentration, so this is an approximation
    mass_stored_filter_water = 0.0 
    mass_stored_sz_water = cS[-1] * (hsz[-1] * nsz * Abott) * 1000.0
    
    total_mass_out = total_mass_out_pipe + total_mass_out_overflow
    final_total_mass_stored = mass_stored_pond + mass_stored_filter_water + mass_stored_sz_water

    mass_balance_error = (total_initial_mass + total_mass_in) - (total_mass_out + final_total_mass_stored + total_mass_reacted)
    total_mass_input = total_initial_mass + total_mass_in
    relative_error_percent = (mass_balance_error / total_mass_input) * 100 if total_mass_input > 0 else 0

    return relative_error_percent

def run_analysis():
    print("Starting definitive sensitivity analysis...")
    ensure_directories()
    original_geom_file = input_path('geom.txt')
    temp_geom_file = tmp_path('geom_temp.txt')
    geom_backup_file = tmp_path('geom_backup.txt')
    original_cin_file = input_path('Cin.txt')
    pulse_cin_file = input_path('Cin_pulse.txt')
    cin_backup_file = tmp_path('Cin_backup.txt')
    model_script = 'kvalitetCHwComm_LW_CrankNicolson_Tracer_Fixed.py'
    output_conc_file = output_path('outC_Tracer_CN_Fixed.txt')

    with original_geom_file.open('r') as f:
        geom_lines = f.readlines()
    base_dt = float(geom_lines[3])

    dt_multipliers = [0.2, 0.5, 1.0, 1.2, 1.5]
    results_dt = []
    results_error = []

    shutil.copy2(original_cin_file, cin_backup_file)
    shutil.copy2(pulse_cin_file, original_cin_file)

    try:
        for multiplier in dt_multipliers:
            new_dt = base_dt * multiplier
            print(f"\nRunning model with dt = {new_dt:.2f}s")

            temp_lines = geom_lines[:]
            temp_lines[3] = f'{new_dt}\n'
            with temp_geom_file.open('w') as f:
                f.writelines(temp_lines)

            shutil.copy2(original_geom_file, geom_backup_file)
            shutil.copy2(temp_geom_file, original_geom_file)

            try:
                subprocess.run([r'C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe', model_script], capture_output=True, text=True, check=True)
                error = perform_mass_balance_calculation(original_geom_file, output_conc_file)
                results_dt.append(new_dt)
                results_error.append(error)
                print(f"Success. Calculated Mass Balance Error: {error:.4f}%")

            except subprocess.CalledProcessError as e:
                print(f"Model run failed for dt = {new_dt}. Error: {e.stderr}")
            finally:
                if geom_backup_file.exists():
                    shutil.copy2(geom_backup_file, original_geom_file)
                    geom_backup_file.unlink(missing_ok=True)

    finally:
        if cin_backup_file.exists():
            shutil.copy2(cin_backup_file, original_cin_file)
            cin_backup_file.unlink(missing_ok=True)
        if temp_geom_file.exists():
            temp_geom_file.unlink(missing_ok=True)
        print("\nAnalysis complete. Restored original input files.")

    if results_dt and results_error:
        plt.figure(figsize=(10, 6))
        plt.plot(results_dt, results_error, 'o-')
        plt.xlabel("Time Step (dt) in seconds")
        plt.ylabel("Relative Mass Balance Error (%)")
        plt.title("Model Time Step vs. Mass Conservation Error (Corrected Analysis)")
        plt.grid(True)
        plt.axhline(0, color='black', linewidth=0.5, linestyle='--')
        plot_filename = plot_path('dt_sensitivity_plot_final.png')
        plt.savefig(plot_filename)
        print(f"Plot saved as {plot_filename}")

if __name__ == '__main__':
    run_analysis()
