# -*- coding: utf-8 -*-
"""
Created on Sat May 30 11:22:10 2014
@author: Anja
A variation of the original script that uses the Crank-Nicolson method for transport calculation.
"""

import numpy as np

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

with input_path('Cin.txt').open('r') as thefileCin: # in terms of mg/L
    for line in thefileCin:
        cin.append(float(line))

contam = []
with input_path('contam.txt').open('r') as thefileC:
    for line in thefileC:
        contam.append(float(line))

#==============================================================================
# INPUT data are parameters
#==============================================================================
HalfBio = contam[0]
alfa = INPUT[12]
Kvol = contam[8]
Kd1 = contam[1]
ro = INPUT[0]
fe1 = INPUT[1]
alfak1 = contam[2]
cBack = contam[3]
skBack = contam[4]

#==============================================================================
# GEOM data is geometry
#==============================================================================
Abott = GEOM[0]
foc1 = INPUT[2]
foc2 = INPUT[3]
nsz = INPUT[5]
nf = INPUT[4]
Df = GEOM[1]
n = GEOM[2]
n = int(n)
dt = GEOM[3]

Kd2 = Kd1*foc2/foc1
fe2 = fe1
alfak2 = alfak1
dz=Df/n

#==============================================================================
# Transport function (retained for calculating coefficients)
#==============================================================================
def transport(i,n,vQpf,vQfs,CUTT,Abott,nf,vS,alfa,dz,fe,Kd,ro):    
    Vz = ((n-i)/(n+0.0)*vQpf+(i)/(n+0.0)*vQfs)/(Abott*nf*vS) 
    if Vz < CUTT:
        Vz = 0.0
    Dz = alfa*Vz
    R = 1+ro*fe*Kd/nf
    return (Vz, Dz, R) 

#==============================================================================
# Initializing vectors
#==============================================================================
CUTT1=max(Qfs)
CUTT=10**((np.log10(CUTT1/Abott))-3) if CUTT1 > 0 else 0

Bio1 = np.log(2)/(HalfBio*86400) if HalfBio > 0 else 0 #1/s
Bio2 = Bio1

cp = [cBack]
cf = np.full(n, cBack)
skp = np.full(n, skBack)

cS = [cBack]
sKS = [skBack]

vreme = 0.0

# --- Mass Balance Initializers ---
total_mass_in = 0.0
total_mass_out_pipe = 0.0
total_mass_out_overflow = 0.0
total_mass_out_infp = 0.0
total_mass_out_infsz = 0.0

# Track different removal pathways separately
total_mass_biodegraded = 0.0
total_mass_volatilized = 0.0
total_mass_reacted = 0.0  # Will be sum of all removal processes

# Calculate Initial Mass in System (two-site sorption)
# Note: Equilibrium sorbed mass (fe×Kd×C) is implicitly in water via retardation
# Only kinetic sorbed mass (S_k) is counted separately on soil
mass_initial_pond = cBack * (hp[0] * Ap) * 1000.0
s_initial = s[0]
mass_initial_filter_water = cBack * (s_initial * nf * Df * Abott) * 1000.0
mass_initial_filter_soil = skBack * (ro * 1000.0) * (Df * Abott)  # Only kinetic fraction
mass_initial_sz_water = cBack * (nsz * hsz[0] * Abott) * 1000.0
mass_initial_sz_soil = skBack * (ro * 1000.0) * (hsz[0] * Abott)  # Only kinetic fraction
total_initial_mass = mass_initial_pond + mass_initial_filter_water + mass_initial_filter_soil + mass_initial_sz_water + mass_initial_sz_soil

for t in range(len(Qfs)-1):
    #==============================================================================
    #         Pond concentration calculation
    #==============================================================================
    # STABILITY FIX: Check if pond is deep enough for explicit scheme
    # When pond is too shallow, Courant number exceeds 1 causing instability
    V_pond = hp[t] * Ap
    Q_out = Qpf[t] + Qover[t]

    # Minimum pond volume for stable explicit scheme (Courant < 0.5)
    min_volume = 2.0 * Q_out * dt  # Ensures Courant = dt*Q/V = 0.5

    if hp[t] > 0 and V_pond > min_volume:
        # Pond large enough - use mixing tank equation
        concpond = np.float64((Qin[t]*cin[t]/(hp[t]*Ap)-(Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap)-cp[t]/hp[t]*(hp[t+1]-hp[t])/dt)*dt+cp[t])
    else:
        # Pond too shallow (or absent) - instantaneous passthrough
        concpond = cin[t]

    # Track volatilization mass loss from pond
    if Kvol>0.0 and hp[t] > 0:
        # Calculate mass before volatilization
        mass_pond_before_vol = concpond * hp[t] * Ap * 1000.0  # mg

        # Apply volatilization
        if cin[t]>0.0:
            vreme = vreme+dt
        else:
            vreme = 0.0
        concpond=concpond*np.exp(-Kvol*vreme)

        # Calculate mass after volatilization
        mass_pond_after_vol = concpond * hp[t] * Ap * 1000.0  # mg

        # Track the mass that volatilized
        mass_volatilized_this_step = mass_pond_before_vol - mass_pond_after_vol
        total_mass_volatilized += mass_volatilized_this_step

    if concpond <= 0.0:
        concpond = np.float64(0.0)
    cp.append(concpond)

    # --- Mass Balance Accumulation ---
    total_mass_in += Qin[t] * cin[t] * dt * 1000.0
    total_mass_out_pipe += Qpipe[t] * cS[t] * dt * 1000.0
    total_mass_out_overflow += Qover[t] * cp[t] * dt * 1000.0
    total_mass_out_infp += Qinfp[t] * cp[t] * dt * 1000.0
    total_mass_out_infsz += Qinfsz[t] * cS[t] * dt * 1000.0

    # Accumulate biodegraded mass in filter
    for i in range(n):
        Bio = Bio1 if i <= 1 else Bio2
        mass_lost_in_cell = Bio * cf[i] * dt * (s[t] * nf * dz * Abott) * 1000.0
        total_mass_biodegraded += mass_lost_in_cell

    # Accumulate biodegraded mass in submerged zone
    total_mass_biodegraded += 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0

    #==============================================================================
    #         Filter calculations (Crank-Nicolson with adaptive time stepping)
    #==============================================================================
    # Adaptive time stepping: When retardation is high, use sub-steps
    # to maintain numerical accuracy with small Courant numbers

    # Calculate maximum retardation factor in filter
    R_max = 1.0
    for i in range(n):
        if i > 1:
            Kd_i, fe_i = Kd2, fe2
        else:
            Kd_i, fe_i = Kd1, fe1
        R_i = 1 + ro * fe_i * Kd_i / nf
        R_max = max(R_max, R_i)

    # Determine number of sub-steps to keep effective retardation moderate
    # Target: Keep R_eff = R_max / n_substeps < 3.0 for good Courant numbers
    R_threshold = 3.0
    n_substeps = int(np.ceil(R_max / R_threshold))
    dt_sub = dt / n_substeps

    # Log adaptive time stepping for high retardation
    if n_substeps > 1 and t == 0:
        print(f"Adaptive time stepping: R_max={R_max:.2f}, using {n_substeps} sub-steps")

    # Sub-step loop for high retardation
    for substep in range(n_substeps):
        a = np.zeros(n)
        b = np.zeros(n)
        c_vec = np.zeros(n)
        d = np.zeros(n)
        sk = np.zeros(n)

        for i in range(n):
            if i > 1:
                Kd, Bio, fe, alfak = Kd2, Bio2, fe2, alfak2
            else:
                Kd, Bio, fe, alfak = Kd1, Bio1, fe1, alfak1

            (Vz, Dz, R) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz, fe, Kd, ro)

            # Two-site sorption model (van Genuchten & Wagenet, 1989):
            # - Equilibrium fraction (fe): Instantaneous sorption via retardation R
            # - Kinetic fraction (1-fe): Rate-limited sorption via explicit dynamics
            # Transport is retarded by equilibrium fraction: use Vz/R and Dz/R

            alpha_cn = (Dz / R) * dt_sub / (2 * dz**2)  # Retarded dispersion (use dt_sub)
            beta_cn = (Vz / R) * dt_sub / (4 * dz)      # Retarded advection (use dt_sub)

            a[i] = -alpha_cn - beta_cn
            b[i] = 1 + 2 * alpha_cn
            c_vec[i] = -alpha_cn + beta_cn

            # Boundary condition: use current pond concentration (concpond already calculated above)
            c_prev_i_minus_1 = cf[i-1] if i > 0 else concpond
            c_prev_i_plus_1 = cf[i+1] if i < n-1 else cf[i] # Zero-gradient assumption

            d[i] = (alpha_cn + beta_cn) * c_prev_i_minus_1 + \
                   (1 - 2 * alpha_cn) * cf[i] + \
                   (alpha_cn - beta_cn) * c_prev_i_plus_1

            # Two-site sorption: Kinetic fraction (1-fe) with rate-limited dynamics
            # Equilibrium target for kinetic sites
            S_k_eq = (1 - fe) * Kd * cf[i]

            # First-order mass transfer: dS_k/dt = alfak × ρ_b × (S_k,eq - S_k) / ρ_b
            Aprim_i = alfak * ro * (S_k_eq - skp[i])  # mg/m³/s
            sk[i] = skp[i] + dt_sub * Aprim_i / ro    # mg/kg (use dt_sub)

            # Remove kinetic sorption mass from dissolved phase
            # Kinetic term divided by R to account for retarded reference frame
            # In retarded frame: C represents effective mass including equilibrium sites
            A_i = Aprim_i / (s[t] * nf)  # mg/L/s
            d[i] -= (A_i / R) * dt_sub    # use dt_sub

            # Biodegradation: Only dissolved phase biodegrades
            # In retarded frame: reaction term divided by R
            d[i] -= (Bio * cf[i] / R) * dt_sub  # use dt_sub

        # Adjust for boundary conditions
        d[0] -= a[0] * concpond # Use current pond concentration
        a[0] = 0
        b[n-1] += c_vec[n-1]
        c_vec[n-1] = 0

        # Solve the tridiagonal system
        c_new = thomas_algorithm(a, b, c_vec, d)

        # Ensure non-negative concentrations
        c_new[c_new < 0] = 0

        cf = c_new
        skp = sk

    # End of sub-step loop - cf and skp now contain the final values after all sub-steps

    #==============================================================================
    #         Saturated zone calculation (two-site sorption - CONSISTENT with filter)
    #==============================================================================
    # Two-site model (consistent with filter formulation):
    # - Equilibrium fraction (fe2): IMPLICIT via retardation R_sz = 1 + ρ×fe2×Kd2/nsz
    # - Kinetic fraction (1-fe2): EXPLICIT via rate equation

    # Calculate retardation factor for submerged zone
    R_sz = 1 + ro * fe2 * Kd2 / nsz

    # Mass balance with retardation (equilibrium sorption implicit in R_sz)
    AA = np.float64(cS[t]*(hsz[t]*nsz*R_sz*Abott))  # Retarded water volume
    BB = np.float64(0.5*(cf[n-1]*Qfs[t]+c_new[n-1]*Qfs[t+1])*dt-0.5*dt*cS[t]*Qpipe[t]-0.5*Bio*cS[t]*hsz[t]*nsz*R_sz*Abott*dt)

    # Kinetic fraction: target is (1-fe2)×Kd2×C
    S_k_eq_sz = (1 - fe2) * Kd2 * cS[t]
    # Kinetic sorption: Semi-implicit formulation (different from filter's Crank-Nicolson)
    # Do NOT divide by R_sz here - the mass balance structure is different
    CC = np.float64(ro*Abott*0.5*(hsz[t]+hsz[t+1])*alfak*(S_k_eq_sz - sKS[t])*dt)

    DD = np.float64(hsz[t+1]*nsz*R_sz*Abott+0.5*Qpipe[t+1]*dt+0.5*Bio*hsz[t+1]*nsz*R_sz*Abott*dt)

    next_cS = np.float64((AA+BB-CC)/DD) if DD > 0 else 0.0
    cS.append(max(next_cS, 0.0))

    # Update kinetic sorbed concentration: dS_k/dt = alfak × ((1-fe2)×Kd2×C - S_k)
    next_sKS = np.float64(sKS[t] + dt * alfak * (S_k_eq_sz - sKS[t]))
    sKS.append(max(next_sKS, 0.0))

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
# outC.txt is concentration file
#==============================================================================
with output_path('outC.txt').open('w') as thefile5:
    for item in RESULT:
        thefile5.write("%s\n" % item)
#==============================================================================
# outM.txt is flux file                
#==============================================================================
with output_path('outM.txt').open('w') as thefile6:
    for item in RESULT2:
        thefile6.write("%s\n" % item)

print("Crank-Nicolson model run complete. Output files generated.")


# --- Comprehensive Mass Balance Final Calculation ---
final_pond_volume_m3 = hp[-1] * Ap
mass_stored_pond = cp[-1] * final_pond_volume_m3 * 1000.0

final_filter_water_volume_m3 = s[-1] * nf * dz * Abott
mass_stored_filter_water = np.sum(cf) * final_filter_water_volume_m3 * 1000.0

# Two-site sorption mass balance:
# - Equilibrium fraction (fe): Implicitly in water via retardation, NOT counted separately
# - Kinetic fraction (1-fe): Explicitly tracked as sorbed mass on soil

# Filter soil storage: Only kinetic sorbed mass
# (Equilibrium sorbed mass is implicitly in water concentration via retardation)
mass_stored_filter_soil = np.sum(skp) * (ro * 1000.0) * (dz * Abott)

final_sz_volume_m3 = nsz * hsz[-1] * Abott
mass_stored_sz_water = cS[-1] * final_sz_volume_m3 * 1000.0

# Submerged zone soil storage: Only kinetic sorbed mass
mass_stored_sz_soil = sKS[-1] * (ro * 1000.0) * (hsz[-1] * Abott)

total_mass_out = total_mass_out_pipe + total_mass_out_overflow + total_mass_out_infp + total_mass_out_infsz
final_total_mass_stored = mass_stored_pond + mass_stored_filter_water + mass_stored_filter_soil + mass_stored_sz_water + mass_stored_sz_soil

# Calculate total reacted mass from all removal pathways
total_mass_reacted = total_mass_biodegraded + total_mass_volatilized

# The equation is: Initial + In = Out + Stored + Reacted
mass_balance_error = (total_initial_mass + total_mass_in) - (total_mass_out + final_total_mass_stored + total_mass_reacted)

# Avoid division by zero if there is no mass input
total_mass_input_for_error_calc = total_initial_mass + total_mass_in
relative_error_percent = (mass_balance_error / total_mass_input_for_error_calc) * 100 if total_mass_input_for_error_calc > 0 else 0

print("\n--- Comprehensive Mass Balance Check (Crank-Nicolson Model) ---")
print(f"Initial Mass: {total_initial_mass:.2f} mg")
print(f"Total Mass In: {total_mass_in:.2f} mg")
print("---------------------------------")
print(f"Mass Out (Pipe): {total_mass_out_pipe:.2f} mg")
print(f"Mass Out (Overflow): {total_mass_out_overflow:.2f} mg")
print(f"Mass Out (Pond Infiltration): {total_mass_out_infp:.2f} mg")
print(f"Mass Out (SZ Infiltration): {total_mass_out_infsz:.2f} mg")
print(f"Total Mass Out: {total_mass_out:.2f} mg")
print(f"Final Mass Stored: {final_total_mass_stored:.2f} mg")
print("---------------------------------")
print(f"Mass Removal (Total): {total_mass_reacted:.2f} mg")
print(f"  - Biodegraded: {total_mass_biodegraded:.2f} mg")
print(f"  - Volatilized: {total_mass_volatilized:.2f} mg")
print("---------------------------------")
print(f"Mass Balance Error: {mass_balance_error:.2f} mg")
print(f"Relative Error: {relative_error_percent:.4f} %")
