# -*- coding: utf-8 -*-
import sys
"""
Conservative Tracer Transport Model - MASS BALANCE CORRECTED
Based on kvalitetCHwComm_LW_CrankNicolson.py

KEY FIX: Proper mass accounting when pond depth hp = 0
- When hp > 0: mass to filter = Qpf * cp (pond concentration)
- When hp = 0: mass to filter = Qpf * cin (influent concentration directly)

This fixes the 100% mass loss error that occurs when tracer enters with no pond present.
"""

import numpy as np
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, ensure_directories

def thomas_algorithm(a, b, c, d):
    """
    Solves a tridiagonal system of equations Ax = d.
    a, b, c are the diagonals of A.
    """
    n = len(d)
    c_prime = np.zeros(n)
    d_prime = np.zeros(n)
    x = np.zeros(n)

    # Forward elimination
    c_prime[0] = c[0] / b[0]
    d_prime[0] = d[0] / b[0]
    for i in range(1, n):
        m = 1.0 / (b[i] - a[i] * c_prime[i-1])
        c_prime[i] = c[i] * m
        d_prime[i] = (d[i] - a[i] * d_prime[i-1]) * m

    # Backward substitution
    x[n-1] = d_prime[n-1]
    for i in range(n-2, -1, -1):
        x[i] = d_prime[i] - c_prime[i] * x[i+1]

    return x

#==============================================================================
# Open txt files to read data
#==============================================================================
ensure_directories()

INPUT = []
with input_path('koef.txt').open('r') as thefile1:
    for line in thefile1:
        INPUT.append(float(line))

GEOM = []
with input_path('geom.txt').open('r') as thefile2:
    for line in thefile2:
        GEOM.append(float(line))

design = []
with input_path('design.txt').open('r') as thefile_design:
    for line in thefile_design:
        design.append(float(line))
Ap = design[0]

Qpf = []
Qfs = []
s = []
hp = []
hsz = []
cin = []
Qpipe = []
Qin = []
Qover = []
Qinfp = []
Qinfsz = []

with output_path('OUTPUTC2.txt').open('r') as thefile3:
    rows = thefile3.readlines()[1:]
for line in rows:
        data = line.split()
        Qin.append(float(data[1]))
        Qover.append(float(data[2]))
        Qpf.append(float(data[3]))
        Qinfp.append(float(data[4]))
        Qfs.append(float(data[5]))
        Qinfsz.append(float(data[8]))
        s.append(float(data[11]))
        hp.append(float(data[10]))
        hsz.append(float(data[12]))
        Qpipe.append(float(data[9]))
thefile3.close()

with input_path('Cin_pulse.txt').open('r') as thefileCin:
    for line in thefileCin:
        cin.append(float(line))

#==============================================================================
# INPUT data are parameters (conservative tracer - no reactions)
#==============================================================================
alfa = INPUT[12]  # Dispersivity
nsz = INPUT[5]    # Submerged zone porosity
nf = INPUT[4]     # Filter porosity

#==============================================================================
# GEOM data is geometry
#==============================================================================
Abott = GEOM[0]   # Bottom area
Df = GEOM[1]      # Filter depth
n = GEOM[2]       # Number of cells
n = int(n)
dt = GEOM[3]      # Time step

dz = Df/n         # Cell height

#==============================================================================
# Transport function (simplified for conservative tracer)
#==============================================================================
def transport(i, n, vQpf, vQfs, CUTT, Abott, nf, vS, alfa, dz):
    """
    Calculate velocity and dispersion for conservative tracer.
    No retardation (R = 1 always).
    """
    Vz = ((n-i)/(n+0.0)*vQpf+(i)/(n+0.0)*vQfs)/(Abott*nf*vS)
    if Vz < CUTT:
        Vz = 0.0
    Dz = alfa*Vz
    return (Vz, Dz)

#==============================================================================
# Initializing vectors
#==============================================================================
CUTT1 = max(Qfs)
CUTT = 10**((np.log10(CUTT1/Abott))-3) if CUTT1 > 0 else 0

# Initial conditions: zero concentration everywhere
cp = [0.0]        # Pond concentration
cf = np.zeros(n)  # Filter concentration profile
cS = [0.0]        # Submerged zone concentration

vreme = 0.0

# --- Mass Balance Initializers ---
total_mass_in = 0.0
total_mass_out_pipe = 0.0
total_mass_out_overflow = 0.0
total_mass_out_infp = 0.0
total_mass_out_infsz = 0.0

# Calculate Initial Mass in System (should be zero for tracer test)
mass_initial_pond = 0.0 * (hp[0] * Ap) * 1000.0
s_initial = s[0]
mass_initial_filter_water = 0.0 * (s_initial * nf * Df * Abott) * 1000.0
mass_initial_sz_water = 0.0 * (nsz * hsz[0] * Abott) * 1000.0
total_initial_mass = mass_initial_pond + mass_initial_filter_water + mass_initial_sz_water

print("Starting Conservative Tracer Simulation (MASS BALANCE FIXED)")
print(f"Filter cells: {n}, Time step: {dt} s")
print(f"Total time steps: {len(Qfs)-1}")
print(f"Dispersivity: {alfa} m")
print(f"Initial mass: {total_initial_mass:.6f} mg (should be zero)")
print(f"FIX: Proper mass accounting when hp=0 (no pond)")

for t in range(len(Qfs)-1):
    #==============================================================================
    #         Pond concentration calculation (conservative tracer)
    #==============================================================================
    # Check stability: explicit scheme requires dt * (Qout/V) < 1
    # If pond is too shallow (residence time < dt), bypass pond calculation
    V_pond = hp[t] * Ap
    Q_out = Qpf[t] + Qover[t]

    # Minimum pond volume for stable explicit scheme (based on Courant < 0.5)
    min_volume = 2.0 * Q_out * dt  # Ensures Courant = dt*Q/V = 0.5

    if hp[t] > 0 and V_pond > min_volume:
        # Pond large enough - use mixing tank equation
        concpond = np.float64((Qin[t]*cin[t]/(hp[t]*Ap) -
                               (Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap) -
                               cp[t]/hp[t]*(hp[t+1]-hp[t])/dt)*dt + cp[t])
    else:
        # Pond too shallow (or absent) - instantaneous passthrough
        # Use influent concentration directly
        concpond = cin[t]

    # No volatilization for tracer
    if concpond <= 0.0:
        concpond = np.float64(0.0)
    cp.append(concpond)

    #==============================================================================
    #         Filter calculations (Crank-Nicolson for conservative tracer)
    #==============================================================================
    a = np.zeros(n)
    b = np.zeros(n)
    c_vec = np.zeros(n)
    d = np.zeros(n)

    # Determine top boundary condition: pond concentration or direct influent
    # If no pond (hp=0), use influent concentration directly
    c_top_current = cp[t] if hp[t] > 0 else cin[t]
    c_top_future = cp[t+1] if hp[t+1] > 0 else cin[t+1] if t+1 < len(cin) else cin[t]

    for i in range(n):
        # Get velocity and dispersion (no retardation for tracer, R=1)
        (Vz, Dz) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz)

        # Crank-Nicolson coefficients
        alpha_cn = Dz * dt / (2 * dz**2)  # Diffusion number
        beta_cn = Vz * dt / (4 * dz)      # Courant number (divided by 4 for CN)

        # Tridiagonal matrix coefficients
        a[i] = -alpha_cn - beta_cn
        b[i] = 1 + 2 * alpha_cn
        c_vec[i] = -alpha_cn + beta_cn

        # Right-hand side (explicit part)
        c_prev_i_minus_1 = cf[i-1] if i > 0 else c_top_current
        c_prev_i_plus_1 = cf[i+1] if i < n-1 else cf[i]  # Zero-gradient at bottom

        d[i] = (alpha_cn + beta_cn) * c_prev_i_minus_1 + \
               (1 - 2 * alpha_cn) * cf[i] + \
               (alpha_cn - beta_cn) * c_prev_i_plus_1

        # No reactions or sorption for conservative tracer!

    # Adjust for boundary conditions
    d[0] -= a[0] * c_top_future  # Use appropriate top boundary (pond or influent)
    a[0] = 0
    b[n-1] += c_vec[n-1]    # Zero-gradient at bottom (lower BC)
    c_vec[n-1] = 0

    # Solve the tridiagonal system
    c_new = thomas_algorithm(a, b, c_vec, d)

    # Ensure non-negative concentrations
    c_new[c_new < 0] = 0

    cf = c_new

    #==============================================================================
    #         Saturated zone calculation (conservative tracer - simplified)
    #==============================================================================
    # No sorption, no reactions - just mixing
    AA = np.float64(cS[t] * (hsz[t] * nsz * Abott))
    BB = np.float64(0.5 * (cf[n-1] * Qfs[t] + c_new[n-1] * Qfs[t+1]) * dt -
                    0.5 * dt * cS[t] * Qpipe[t])
    DD = np.float64(hsz[t+1] * nsz * Abott + 0.5 * Qpipe[t+1] * dt)

    next_cS = np.float64((AA + BB) / DD) if DD > 0 else 0.0
    cS.append(max(next_cS, 0.0))

    # --- Mass Balance Accumulation (CORRECTED!) ---
    # Mass IN: influent load
    total_mass_in += Qin[t] * cin[t] * dt * 1000.0

    # Mass OUT: use Crank-Nicolson averaging
    avg_cS_pipe = 0.5 * (cS[t] + cS[t+1])
    avg_Qpipe = 0.5 * (Qpipe[t] + Qpipe[t+1])
    total_mass_out_pipe += avg_Qpipe * avg_cS_pipe * dt * 1000.0

    # Overflow: CORRECTED - when hp=0, overflow carries cin not 0
    # (Though in practice overflow doesn't happen when hp=0)
    if hp[t] > 0:
        c_overflow_current = cp[t]
    else:
        c_overflow_current = cin[t]

    if hp[t+1] > 0:
        c_overflow_future = cp[t+1]
    else:
        c_overflow_future = cin[t+1] if t+1 < len(cin) else cin[t]

    avg_c_overflow = 0.5 * (c_overflow_current + c_overflow_future)
    avg_Qover = 0.5 * (Qover[t] + Qover[t+1])
    total_mass_out_overflow += avg_Qover * avg_c_overflow * dt * 1000.0

    # Pond infiltration: CORRECTED - when hp=0, use cin not 0
    if hp[t] > 0:
        c_infp_current = cp[t]
    else:
        c_infp_current = cin[t]

    if hp[t+1] > 0:
        c_infp_future = cp[t+1]
    else:
        c_infp_future = cin[t+1] if t+1 < len(cin) else cin[t]

    avg_c_infp = 0.5 * (c_infp_current + c_infp_future)
    total_mass_out_infp += Qinfp[t] * avg_c_infp * dt * 1000.0

    # SZ infiltration: use cS (submerged zone concentration)
    avg_cS_infsz = 0.5 * (cS[t] + cS[t+1])
    total_mass_out_infsz += Qinfsz[t] * avg_cS_infsz * dt * 1000.0

#==============================================================================
# Getting the wanted data out
#==============================================================================
timesMeas = list(range(len(Qfs)+1))
TIMES = []
for line in timesMeas:
    TIMES.append((int(line)-1))

RESULT = []
RESULT2 = []

for tt in range(len(TIMES)):
    time = TIMES[tt]
    if time < len(cS) and time < len(Qpipe):
        RESULT.append(cS[time])
        RESULT2.append(cS[time]*Qpipe[time]*1000.0)

#==============================================================================
# outC_tracer_fixed.txt is concentration file
#==============================================================================
with output_path('outC_tracer_fixed.txt').open('w') as thefile5:
    for item in RESULT:
        thefile5.write("%s\n" % item)

#==============================================================================
# outM_tracer_fixed.txt is flux file
#==============================================================================
with output_path('outM_tracer_fixed.txt').open('w') as thefile6:
    for item in RESULT2:
        thefile6.write("%s\n" % item)

print("FIXED tracer model run complete. Output files generated.")

# --- Comprehensive Mass Balance Final Calculation ---
final_pond_volume_m3 = hp[-1] * Ap
mass_stored_pond = cp[-1] * final_pond_volume_m3 * 1000.0

final_filter_water_volume_m3 = s[-1] * nf * dz * Abott
mass_stored_filter_water = np.sum(cf) * final_filter_water_volume_m3 * 1000.0

final_sz_volume_m3 = nsz * hsz[-1] * Abott
mass_stored_sz_water = cS[-1] * final_sz_volume_m3 * 1000.0

total_mass_out = total_mass_out_pipe + total_mass_out_overflow + total_mass_out_infp + total_mass_out_infsz
final_total_mass_stored = mass_stored_pond + mass_stored_filter_water + mass_stored_sz_water

# For conservative tracer: Initial + In = Out + Stored (no reactions!)
mass_balance_error = (total_initial_mass + total_mass_in) - (total_mass_out + final_total_mass_stored)

total_mass_input_for_error_calc = total_initial_mass + total_mass_in
relative_error_percent = (mass_balance_error / total_mass_input_for_error_calc) * 100 if total_mass_input_for_error_calc > 0 else 0

print("\n" + "="*70)
print("CONSERVATIVE TRACER MASS BALANCE (MASS ACCOUNTING FIXED)")
print("="*70)
print(f"Initial Mass:              {total_initial_mass:15.6f} mg")
print(f"Total Mass In:             {total_mass_in:15.6f} mg")
print("-" * 70)
print(f"Mass Out (Pipe):           {total_mass_out_pipe:15.6f} mg")
print(f"Mass Out (Overflow):       {total_mass_out_overflow:15.6f} mg")
print(f"Mass Out (Pond Inf):       {total_mass_out_infp:15.6f} mg")
print(f"Mass Out (SZ Inf):         {total_mass_out_infsz:15.6f} mg")
print(f"Total Mass Out:            {total_mass_out:15.6f} mg")
print("-" * 70)
print(f"Mass Stored (Pond):        {mass_stored_pond:15.6f} mg")
print(f"Mass Stored (Filter):      {mass_stored_filter_water:15.6f} mg")
print(f"Mass Stored (SZ):          {mass_stored_sz_water:15.6f} mg")
print(f"Final Mass Stored:         {final_total_mass_stored:15.6f} mg")
print("-" * 70)
print(f"Mass Balance Error:        {mass_balance_error:15.6f} mg")
print(f"Relative Error:            {relative_error_percent:15.6f} %")
print("="*70)

# Additional diagnostics
if total_mass_in > 0:
    recovery_percent = (total_mass_out / total_mass_in) * 100
    storage_percent = (final_total_mass_stored / total_mass_in) * 100
    print(f"\nMass Recovery:             {recovery_percent:15.6f} %")
    print(f"Mass Still Stored:         {storage_percent:15.6f} %")
    print(f"Sum (should be ~100%):     {recovery_percent + storage_percent:15.6f} %")

print("\n" + "="*70)
print("Expected: Mass balance error should now be < 1% (vs ~21% before fix)")
print("="*70)
