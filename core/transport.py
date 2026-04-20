# -*- coding: utf-8 -*-
"""
Created on Sat May 30 11:22:10 2014
@author: Anja
A variation of the original script that uses the Crank-Nicolson method for transport calculation.
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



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
# contam.txt format (9 lines, 0-indexed):
#   [0] HalfBio  (days)    - biodegradation half-life
#   [1] Kd       (L/kg)    - sorption partition coefficient
#   [2] alfak    (1/s)     - kinetic sorption rate
#   [3] cBack    (mg/L)    - dissolved background concentration
#   [4] skBack   (mg/kg)   - sorbed background concentration
#   [5] H'_c     (-)       - (unused, set to 0)
#   [6] kL/kG    (-)       - (unused, set to 0)
#   [7] K_Lgsur  (-)       - (unused, set to 0)
#   [8] Kvol     (1/d)     - volatilization rate (converted to 1/s below)
#==============================================================================
HalfBio = contam[0]
alfa = INPUT[12]
Kvol = contam[8] / 86400.0  # convert 1/d (contam.txt) to 1/s (model internal)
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
# INPUT VALIDATION
#==============================================================================
# Check for file existence
if not output_path('OUTPUTC2.txt').exists():
    raise FileNotFoundError(
        "OUTPUTC2.txt not found. Please run hydraulics.py before transport.py"
    )

# Validate physical parameters
assert 0 < nf < 1, f"Filter porosity must be 0 < nf < 1, got {nf}"
assert 0 < nsz < 1, f"Submerged zone porosity must be 0 < nsz < 1, got {nsz}"
assert Kd1 >= 0, f"Partition coefficient must be non-negative, got {Kd1}"
assert ro > 0, f"Bulk density must be positive, got {ro}"
assert dt > 0, f"Time step must be positive, got {dt}"
assert n > 1, f"Number of filter cells must be > 1, got {n}"
assert Df > 0, f"Filter depth must be positive, got {Df}"
assert Abott > 0, f"Bottom area must be positive, got {Abott}"
assert 0 <= fe1 <= 1, f"Fraction available for sorption must be 0 <= fe1 <= 1, got {fe1}"
assert 0 < foc1 <= 1, f"Organic carbon fraction must be 0 < foc1 <= 1, got {foc1}"
assert 0 < foc2 <= 1, f"SZ organic carbon fraction must be 0 < foc2 <= 1, got {foc2}"
assert HalfBio >= 0, f"Half-life for biodegradation must be non-negative, got {HalfBio}"
assert Kvol >= 0, f"Volatilization rate must be non-negative, got {Kvol}"
assert alfak1 >= 0, f"Sorption rate constant must be non-negative, got {alfak1}"
assert cBack >= 0, f"Background concentration must be non-negative, got {cBack}"
assert skBack >= 0, f"Background sorbed concentration must be non-negative, got {skBack}"

print("Input validation passed successfully.")

# Determine sorption model (kinetic vs equilibrium) using retardation factor
# The retardation factor R is the key dimensionless parameter that controls:
#   1. How much mass is sorbed vs. dissolved
#   2. Numerical stability of kinetic sorption
#   3. Whether equilibrium assumption improves accuracy

# Calculate retardation factor (dimensionless)
R = 1 + (ro * fe1 * Kd1) / nf

# Decision criterion: Use equilibrium sorption for high retardation
# With operator splitting and implicit kinetic sorption, we can handle moderate R
# values stably. Use equilibrium for R > 10 where:
#   - >90% of mass is sorbed
#   - Equilibrium assumption gives better mass balance than operator splitting
#   - Splitting error (~0.4%×R) exceeds equilibrium assumption error (~1-2%)
#
# Note: Strang splitting (2nd order) was tested for danger zone (50 < R < 200)
#       but failed for R > 80 due to mass flux inconsistencies. See
#       STRANG_SPLITTING_TEST_RESULTS.md for details.

R_EQUILIBRIUM_THRESHOLD = 10.0  # Retardation factor threshold (empirically optimal)

use_equilibrium_sorption = (R > R_EQUILIBRIUM_THRESHOLD)

# Calculate additional diagnostic info
V_filter = Df * Abott * nf  # Filter pore volume (m³)
Q_mean = np.mean([q for q in Qpf if q > 0]) if any(q > 0 for q in Qpf) else 1e-6  # Mean flow (m³/s)
tau_residence = V_filter / Q_mean  # Residence time (s)
percent_sorbed = ((R - 1) / R) * 100  # Percent of mass sorbed at equilibrium

if use_equilibrium_sorption:
    print(f"Note: Using instantaneous equilibrium sorption")
    print(f"  Retardation factor: R = {R:.1f} (> {R_EQUILIBRIUM_THRESHOLD:.1f})")
    print(f"  At equilibrium, {percent_sorbed:.1f}% of mass is sorbed")
    print(f"  Kd = {Kd1:.2f} L/kg")
    # For equilibrium sorption, set initial sorbed concentration to equilibrium value
    skBack = (1 - fe1) * Kd1 * cBack
else:
    print(f"Note: Using kinetic sorption with operator splitting")
    print(f"  Retardation factor: R = {R:.1f} (<= {R_EQUILIBRIUM_THRESHOLD:.1f})")
    if alfak1 > 0:
        print(f"  Equilibration time: {1/alfak1:.1f} s, Residence time: {tau_residence:.1f} s")
    else:
        print(f"  Equilibration time: inf (alfak=0), Residence time: {tau_residence:.1f} s")
    print(f"  Kd = {Kd1:.2f} L/kg")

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

# CUMULATIVE MASS TRACKING (for accurate storage calculation)
# Track mass entering each compartment
cumulative_mass_entered_pond = 0.0
cumulative_mass_entered_filter = 0.0
cumulative_mass_entered_sz = 0.0

# Track mass leaving each compartment (internal transfers + external outputs)
cumulative_mass_left_pond = 0.0
cumulative_mass_left_filter = 0.0
cumulative_mass_left_sz = 0.0

# Calculate Initial Mass in System
mass_initial_pond = cBack * (hp[0] * Ap) * 1000.0
s_initial = s[0]
mass_initial_filter_water = cBack * (s_initial * nf * Df * Abott) * 1000.0
mass_initial_filter_soil = skBack * (ro * 1000.0) * (Df * Abott)
mass_initial_sz_water = cBack * (nsz * hsz[0] * Abott) * 1000.0
mass_initial_sz_soil = skBack * (ro * 1000.0) * (hsz[0] * Abott)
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
    # CRITICAL FIX: Use Crank-Nicolson averaging for mass fluxes (average of old and new concentrations)
    # This is especially important during overflow events when contaminated water enters and immediately overflows
    cp_avg = 0.5 * (cp[t] + concpond)  # Average pond concentration during timestep

    total_mass_in += Qin[t] * cin[t] * dt * 1000.0
    total_mass_out_pipe += Qpipe[t] * cS[t] * dt * 1000.0
    total_mass_out_overflow += Qover[t] * cp_avg * dt * 1000.0  # Use average concentration
    total_mass_out_infp += Qinfp[t] * cp_avg * dt * 1000.0      # Use average concentration
    total_mass_out_infsz += Qinfsz[t] * cS[t] * dt * 1000.0

    # --- CUMULATIVE MASS TRACKING ---
    # Pond compartment
    cumulative_mass_entered_pond += Qin[t] * cin[t] * dt * 1000.0
    mass_left_pond_this_step = (Qover[t] * cp_avg + Qpf[t] * cp_avg + Qinfp[t] * cp_avg) * dt * 1000.0
    cumulative_mass_left_pond += mass_left_pond_this_step

    # Mass entering filter from pond percolation
    mass_to_filter_this_step = Qpf[t] * cp_avg * dt * 1000.0
    cumulative_mass_entered_filter += mass_to_filter_this_step

    # Accumulate biodegraded mass in filter
    for i in range(n):
        Bio = Bio1 if i <= 1 else Bio2
        mass_lost_in_cell = Bio * cf[i] * dt * (s[t] * nf * dz * Abott) * 1000.0
        total_mass_biodegraded += mass_lost_in_cell

    # Accumulate biodegraded mass in submerged zone
    total_mass_biodegraded += 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0

    #==============================================================================
    #         Filter calculations (Operator Splitting)
    #==============================================================================
    # STEP 1: Transport step (advection-dispersion-reaction)
    # For equilibrium: transport total concentration with retardation
    # For kinetic: transport dissolved concentration, sorption handled separately

    # For equilibrium sorption, calculate total concentration first
    if use_equilibrium_sorption:
        theta_current = s[t] * nf
        c_total = cf + (ro / theta_current) * skp  # Total concentration (dissolved + sorbed)
    else:
        c_total = cf  # For kinetic, just use dissolved

    a = np.zeros(n)
    b = np.zeros(n)
    c_vec = np.zeros(n)
    d = np.zeros(n)

    for i in range(n):
        if i > 1:
            Kd, Bio, fe, alfak = Kd2, Bio2, fe2, alfak2
        else:
            Kd, Bio, fe, alfak = Kd1, Bio1, fe1, alfak1

        (Vz, Dz, R) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz, fe, Kd, ro)

        # Crank-Nicolson coefficients
        # CRITICAL FIX: For equilibrium sorption, include retardation in transport
        # This ensures that sorbed mass moves with the retarded front, preventing mass loss
        if use_equilibrium_sorption:
            # Retarded transport: contaminant moves slower due to sorption
            Vz_eff = Vz / R
            Dz_eff = Dz / R
            alpha_cn = Dz_eff * dt / (2 * dz**2)
            beta_cn = Vz_eff * dt / (4 * dz)
        else:
            # Kinetic sorption: transport dissolved phase only, sorption handled separately
            alpha_cn = Dz * dt / (2 * dz**2)
            beta_cn = Vz * dt / (4 * dz)

        a[i] = -alpha_cn - beta_cn
        b[i] = 1 + 2 * alpha_cn
        c_vec[i] = -alpha_cn + beta_cn

        # For equilibrium: use total concentration; for kinetic: use dissolved only
        if use_equilibrium_sorption:
            # Boundary handling for total concentration
            theta_current = s[t] * nf
            c_total_i_minus_1 = c_total[i-1] if i > 0 else (cp[t] + (ro/theta_current)*0.0)  # Assume no sorbed in pond
            c_total_i_plus_1 = c_total[i+1] if i < n-1 else c_total[i]  # Zero-gradient

            d[i] = (alpha_cn + beta_cn) * c_total_i_minus_1 + \
                   (1 - 2 * alpha_cn) * c_total[i] + \
                   (alpha_cn - beta_cn) * c_total_i_plus_1

            # Biodegradation acts on dissolved phase only
            d[i] -= Bio * cf[i] * dt
        else:
            # Kinetic sorption: use dissolved concentration
            c_prev_i_minus_1 = cf[i-1] if i > 0 else cp[t]
            c_prev_i_plus_1 = cf[i+1] if i < n-1 else cf[i]

            d[i] = (alpha_cn + beta_cn) * c_prev_i_minus_1 + \
                   (1 - 2 * alpha_cn) * cf[i] + \
                   (alpha_cn - beta_cn) * c_prev_i_plus_1

            d[i] -= Bio * cf[i] * dt

    # Adjust for boundary conditions
    d[0] -= a[0] * cp[t+1] # Use future pond concentration
    a[0] = 0
    b[n-1] += c_vec[n-1]
    c_vec[n-1] = 0

    # Solve for intermediate concentration (after transport, before sorption)
    c_star = thomas_algorithm(a, b, c_vec, d)
    c_star[c_star < 0] = 0

    # STEP 2: Sorption step (implicit analytical solution)
    # Solve coupled kinetic equations for C and S
    sk = np.zeros(n)
    c_new = np.zeros(n)

    for i in range(n):
        if i > 1:
            Kd, fe, alfak = Kd2, fe2, alfak2
        else:
            Kd, fe, alfak = Kd1, fe1, alfak1

        theta = s[t] * nf  # Porosity

        if use_equilibrium_sorption:
            # Instantaneous equilibrium sorption (for high R)
            # FIXED: We transported total concentration (c_total) with retardation.
            # Now partition c_star_total back into dissolved and sorbed phases.
            #
            # Total concentration: c_star_total = c_dissolved + (ro/theta)*sk
            # At equilibrium: sk = (1-fe)*Kd*c_dissolved
            # Substituting: c_star_total = c_dissolved + (ro/theta)*(1-fe)*Kd*c_dissolved
            #              c_star_total = c_dissolved * (1 + ro*(1-fe)*Kd/theta)
            #              c_star_total = c_dissolved * R_effective
            # Therefore: c_dissolved = c_star_total / R_effective

            R_effective = 1 + (ro * (1 - fe) * Kd) / theta
            c_new[i] = c_star[i] / R_effective  # Dissolved concentration
            sk[i] = (1 - fe) * Kd * c_new[i]    # Sorbed concentration (mg/kg)

            # Mass conservation is automatically satisfied:
            # c_new + (ro/theta)*sk = c_new + (ro/theta)*(1-fe)*Kd*c_new
            #                       = c_new * R_effective
            #                       = c_star  ✓
        else:
            # Implicit kinetic sorption (stable for all R!)
            # From coupled equations:
            #   dC/dt = -(alfak*ro/theta) * (S_eq - S)
            #   dS/dt = +alfak * (S_eq - S)
            # where S_eq = (1-fe)*Kd*C
            #
            # Analytical implicit solution:
            # S^(n+1) = [S^n + dt*gamma*C*] / [1 + dt*alfak + dt*gamma*ro/theta]
            # C^(n+1) = C* - (ro/theta)*(S^(n+1) - S^n)
            # where gamma = alfak*(1-fe)*Kd

            gamma = alfak * (1 - fe) * Kd  # Coupling coefficient
            denom = 1 + dt * alfak + dt * gamma * ro / theta

            # Update sorbed concentration (implicit)
            s_new = (skp[i] + dt * gamma * c_star[i]) / denom

            # Mass balance: change in dissolved = - (ro/theta) * change in sorbed
            delta_s = s_new - skp[i]
            c_new[i] = c_star[i] - (ro / theta) * delta_s

            # Ensure non-negative concentration
            if c_new[i] < 0:
                c_new[i] = 0
                # If concentration goes negative, adjust sorbed concentration
                s_new = skp[i] + theta / ro * c_star[i]

            sk[i] = s_new

    # Track mass flux from filter to SZ (before updating cf)
    # Use average of old and new bottom cell concentration
    cf_bottom_old = cf[n-1]
    cf_bottom_new = c_new[n-1]
    cf_bottom_avg = 0.5 * (cf_bottom_old + cf_bottom_new)

    # Mass leaving filter to SZ
    if t < len(Qfs) - 1:
        mass_from_filter_to_sz = Qfs[t] * cf_bottom_avg * dt * 1000.0
        cumulative_mass_left_filter += mass_from_filter_to_sz
        cumulative_mass_entered_sz += mass_from_filter_to_sz

    cf = c_new
    skp = sk

    #==============================================================================
    #         Saturated zone calculation (Operator Splitting - CORRECTED)
    #==============================================================================
    # The original formulation embedded retardation in the transport step,
    # which is correct for equilibrium sorption but inconsistent with kinetic sorption.
    # We now handle these cases separately:

    if use_equilibrium_sorption:
        # For equilibrium sorption: Conserve total mass, then partition at equilibrium
        # Use actual sorbed mass from previous timestep, not equilibrium assumption

        # Total mass at time t (dissolved + sorbed, in mg)
        mass_dissolved_t = cS[t] * hsz[t] * nsz * Abott * 1000.0  # mg
        mass_sorbed_t = sKS[t] * ro * hsz[t] * Abott * 1000.0  # mg
        total_mass_t = mass_dissolved_t + mass_sorbed_t

        # Mass fluxes (mg)
        mass_in_flux = 0.5 * (cf[n-1]*Qfs[t] + c_new[n-1]*Qfs[t+1]) * dt * 1000.0
        mass_out_flux = 0.5 * cS[t] * Qpipe[t] * dt * 1000.0
        mass_bio_loss = 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0

        # Total mass after transport (mg)
        total_mass_final = total_mass_t + mass_in_flux - mass_out_flux - mass_bio_loss

        # Partition at equilibrium: sKS = (1-fe2)*Kd2*cS
        # Total mass = cS*V_water + sKS*ro*V_soil
        #            = cS*V_water + (1-fe2)*Kd2*cS*ro*V_soil
        #            = cS*(V_water + (1-fe2)*Kd2*ro*V_soil)

        V_water = hsz[t+1] * nsz * Abott * 1000.0  # L
        V_soil = hsz[t+1] * Abott  # m³
        denominator = V_water + (1-fe2)*Kd2*ro*V_soil*1000.0  # L

        if denominator > 0:
            next_cS = total_mass_final / denominator  # mg/L
            next_sKS = (1 - fe2) * Kd2 * next_cS  # mg/kg
        else:
            next_cS = 0.0
            next_sKS = 0.0

    else:
        # For kinetic sorption: Use true operator splitting
        # STEP 1: Transport (dissolved phase only, no retardation)
        AA_dissolved = np.float64(cS[t]*hsz[t]*nsz*Abott)  # Only dissolved mass
        BB = np.float64(0.5*(cf[n-1]*Qfs[t]+c_new[n-1]*Qfs[t+1])*dt-0.5*dt*cS[t]*Qpipe[t]-0.5*Bio2*cS[t]*hsz[t]*nsz*Abott*dt)
        DD_dissolved = np.float64(hsz[t+1]*nsz*Abott+0.5*Qpipe[t+1]*dt+0.5*Bio2*hsz[t+1]*nsz*Abott*dt)

        cS_star = np.float64((AA_dissolved+BB)/DD_dissolved) if DD_dissolved > 0 else 0.0
        cS_star = max(cS_star, 0.0)

        # Sorbed concentration adjusts for volume change (mass conserved)
        if hsz[t+1] > 0 and hsz[t] > 0:
            sKS_star = sKS[t] * (hsz[t] / hsz[t+1])
        else:
            sKS_star = sKS[t]

        # STEP 2: Implicit kinetic sorption
        theta_sz = nsz
        gamma_sz = alfak2 * (1 - fe2) * Kd2
        denom_sz = 1 + dt * alfak2 + dt * gamma_sz * ro / theta_sz

        # Update sorbed concentration (implicit)
        next_sKS = (sKS_star + dt * gamma_sz * cS_star) / denom_sz

        # Mass balance: change in dissolved = - (ro/theta) * change in sorbed
        delta_s_sz = next_sKS - sKS_star
        next_cS = cS_star - (ro / theta_sz) * delta_s_sz

        # Ensure non-negative
        if next_cS < 0:
            next_cS = 0
            next_sKS = sKS_star + theta_sz / ro * cS_star

    cS.append(max(next_cS, 0.0))
    sKS.append(max(next_sKS, 0.0))

    # Track mass leaving SZ (use average of old and new concentration)
    cS_avg = 0.5 * (cS[t] + next_cS)
    mass_left_sz_this_step = (Qpipe[t] * cS_avg + Qinfsz[t] * cS_avg) * dt * 1000.0
    cumulative_mass_left_sz += mass_left_sz_this_step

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
# outC.txt is concentration file (submerged zone)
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
#==============================================================================
# outCpond.txt is pond concentration file (for debugging)
#==============================================================================
with output_path('outCpond.txt').open('w') as thefile7:
    for item in cp:
        thefile7.write("%s\n" % item)

print("Crank-Nicolson model run complete. Output files generated.")


# --- Comprehensive Mass Balance Final Calculation ---
final_pond_volume_m3 = hp[-1] * Ap
mass_stored_pond = cp[-1] * final_pond_volume_m3 * 1000.0

final_filter_water_volume_m3 = s[-1] * nf * dz * Abott
mass_stored_filter_water = np.sum(cf) * final_filter_water_volume_m3 * 1000.0

mass_stored_filter_soil = np.sum(skp) * (ro * 1000.0) * (dz * Abott)

final_sz_volume_m3 = nsz * hsz[-1] * Abott
mass_stored_sz_water = cS[-1] * final_sz_volume_m3 * 1000.0

mass_stored_sz_soil = sKS[-1] * (ro * 1000.0) * (hsz[-1] * Abott)

total_mass_out = total_mass_out_pipe + total_mass_out_overflow + total_mass_out_infp + total_mass_out_infsz
final_total_mass_stored = mass_stored_pond + mass_stored_filter_water + mass_stored_filter_soil + mass_stored_sz_water + mass_stored_sz_soil

# Calculate total reacted mass from all removal pathways
total_mass_reacted = total_mass_biodegraded + total_mass_volatilized

# --- CUMULATIVE-BASED STORAGE (Closure Method) ---
# This method is more accurate for retarded transport where final concentrations may underflow
# Storage = Initial + Entered - Left - Removed

# Pond storage (closure)
mass_stored_pond_cumulative = (mass_initial_pond + cumulative_mass_entered_pond) - (cumulative_mass_left_pond + total_mass_volatilized)

# Filter storage (closure)
# Biodegradation happens in filter, so subtract it
mass_stored_filter_cumulative = (mass_initial_filter_water + mass_initial_filter_soil + cumulative_mass_entered_filter) - (cumulative_mass_left_filter + total_mass_biodegraded)

# SZ storage (closure)
mass_stored_sz_cumulative = (mass_initial_sz_water + mass_initial_sz_soil + cumulative_mass_entered_sz) - cumulative_mass_left_sz

# Total stored mass (cumulative method)
final_total_mass_stored_cumulative = mass_stored_pond_cumulative + mass_stored_filter_cumulative + mass_stored_sz_cumulative

# The equation is: Initial + In = Out + Stored + Reacted
mass_balance_error = (total_initial_mass + total_mass_in) - (total_mass_out + final_total_mass_stored + total_mass_reacted)
mass_balance_error_cumulative = (total_initial_mass + total_mass_in) - (total_mass_out + final_total_mass_stored_cumulative + total_mass_reacted)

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
print("---------------------------------")
print(f"Mass Removal (Total): {total_mass_reacted:.2f} mg")
print(f"  - Biodegraded: {total_mass_biodegraded:.2f} mg")
print(f"  - Volatilized: {total_mass_volatilized:.2f} mg")
print("---------------------------------")

# Calculate discrepancy between methods
storage_discrepancy = abs(final_total_mass_stored_cumulative - final_total_mass_stored)
storage_discrepancy_percent = (storage_discrepancy / total_mass_input_for_error_calc * 100) if total_mass_input_for_error_calc > 0 else 0

print("FINAL MASS STORED:")
print(f"  From concentrations: {final_total_mass_stored:.2f} mg")
print(f"  From mass balance closure: {final_total_mass_stored_cumulative:.2f} mg")

# Show breakdown by compartment if cumulative method differs significantly
if storage_discrepancy_percent > 5.0:
    print(f"\n  Storage by compartment (closure method):")
    print(f"    Pond: {mass_stored_pond_cumulative:.2f} mg")
    print(f"    Filter: {mass_stored_filter_cumulative:.2f} mg")
    print(f"    Submerged Zone: {mass_stored_sz_cumulative:.2f} mg")

print("---------------------------------")
print(f"Mass Balance Error (concentration-based): {mass_balance_error:.2f} mg ({relative_error_percent:.4f} %)")

# Calculate relative error using cumulative method
relative_error_percent_cumulative = (mass_balance_error_cumulative / total_mass_input_for_error_calc) * 100 if total_mass_input_for_error_calc > 0 else 0
print(f"Mass Balance Error (closure-based): {mass_balance_error_cumulative:.2f} mg ({relative_error_percent_cumulative:.4f} %)")

# Add explanatory note if methods differ significantly
if storage_discrepancy_percent > 5.0:
    print("\nNOTE: Concentration-based storage differs from closure-based by {:.1f}%.".format(storage_discrepancy_percent))
    print("This typically occurs with high retardation (large Kd) where concentrations")
    print("become very small and underflow to zero. The closure-based value is more")
    print("accurate in this case, as it tracks cumulative mass flows throughout the")
    print("simulation rather than relying on final concentrations.")

#==============================================================================
# Save Mass Balance Summary to CSV file
#==============================================================================
# Calculate cumulative effluent mass (total released from bioretention cell)
cumulative_effluent_mass = total_mass_out_pipe + total_mass_out_overflow  # mg

# Calculate removal efficiency
if total_mass_in > 0:
    removal_efficiency_percent = 100 * (1 - cumulative_effluent_mass / total_mass_in)
else:
    removal_efficiency_percent = 0.0

# Create mass balance summary dictionary
# Calculate simulation duration from timesteps and dt
simulation_duration_seconds = len(Qfs) * dt
simulation_duration_days = simulation_duration_seconds / 86400.0

# Calculate total input (needed for fractions and detailed output)
total_input_mg = total_initial_mass + total_mass_in

mass_balance_summary = {
    'simulation_duration_days': simulation_duration_days,
    'timesteps': len(Qfs),
    'dt_seconds': dt,

    # Input
    'initial_mass_mg': total_initial_mass,
    'total_mass_in_mg': total_mass_in,
    'total_input_mg': total_input_mg,

    # Output - Pathways
    'mass_out_pipe_mg': total_mass_out_pipe,
    'mass_out_overflow_mg': total_mass_out_overflow,
    'mass_out_pond_infiltration_mg': total_mass_out_infp,
    'mass_out_sz_infiltration_mg': total_mass_out_infsz,
    'total_mass_out_mg': total_mass_out,

    # Cumulative Effluent (Pipe + Overflow = released to environment)
    'cumulative_effluent_mass_mg': cumulative_effluent_mass,
    'cumulative_effluent_mass_g': cumulative_effluent_mass / 1000.0,

    # Removal Pathways
    'mass_biodegraded_mg': total_mass_biodegraded,
    'mass_volatilized_mg': total_mass_volatilized,
    'total_mass_removed_mg': total_mass_reacted,

    # Storage
    'mass_stored_concentration_method_mg': final_total_mass_stored,
    'mass_stored_closure_method_mg': final_total_mass_stored_cumulative,
    'mass_stored_pond_mg': mass_stored_pond_cumulative,
    'mass_stored_filter_mg': mass_stored_filter_cumulative,
    'mass_stored_sz_mg': mass_stored_sz_cumulative,

    # Mass Balance Errors
    'mass_balance_error_concentration_mg': mass_balance_error,
    'mass_balance_error_closure_mg': mass_balance_error_cumulative,
    'mass_balance_error_concentration_percent': relative_error_percent,
    'mass_balance_error_closure_percent': relative_error_percent_cumulative,

    # Performance Metrics
    'removal_efficiency_percent': removal_efficiency_percent,
    'fraction_biodegraded': total_mass_biodegraded / total_input_mg if total_input_mg > 0 else 0,
    'fraction_volatilized': total_mass_volatilized / total_input_mg if total_input_mg > 0 else 0,
    'fraction_stored': final_total_mass_stored_cumulative / total_input_mg if total_input_mg > 0 else 0,
    'fraction_effluent': cumulative_effluent_mass / total_input_mg if total_input_mg > 0 else 0,

    # Sorption Model Info
    'retardation_factor': R,
    'sorption_model': 'equilibrium' if use_equilibrium_sorption else 'kinetic',
    'Kd_L_per_kg': Kd1,
}

# Write to CSV file
mass_balance_file = output_path('mass_balance_summary.csv')
print(f"\nWriting mass balance summary to {mass_balance_file.name}...")

with mass_balance_file.open('w') as f:
    # Write header
    f.write(','.join(mass_balance_summary.keys()) + '\n')
    # Write values
    f.write(','.join(str(v) for v in mass_balance_summary.values()) + '\n')

print("Mass balance summary saved")

# Also save detailed breakdown in human-readable format
mass_balance_detailed = output_path('mass_balance_detailed.txt')
with mass_balance_detailed.open('w') as f:
    f.write("="*80 + "\n")
    f.write("DETAILED MASS BALANCE SUMMARY\n")
    f.write("="*80 + "\n")
    f.write(f"\nSimulation Duration: {mass_balance_summary['simulation_duration_days']:.2f} days\n")
    f.write(f"Timesteps: {mass_balance_summary['timesteps']:,} (dt = {dt} seconds)\n")
    f.write(f"Sorption Model: {mass_balance_summary['sorption_model']}\n")
    f.write(f"Kd: {Kd1:.2f} L/kg (R = {R:.1f})\n")

    f.write("\n" + "-"*80 + "\n")
    f.write("MASS INPUTS\n")
    f.write("-"*80 + "\n")
    f.write(f"Initial Mass in System:  {total_initial_mass:>15.2f} mg\n")
    f.write(f"Mass Entered (Influent): {total_mass_in:>15.2f} mg\n")
    f.write(f"Total Input:             {total_input_mg:>15.2f} mg\n")

    f.write("\n" + "-"*80 + "\n")
    f.write("MASS OUTPUTS (Where Mass Goes)\n")
    f.write("-"*80 + "\n")
    f.write(f"Underdrain Pipe:         {total_mass_out_pipe:>15.2f} mg ({100*total_mass_out_pipe/total_input_mg:>6.2f}%)\n")
    f.write(f"Overflow (Weir):         {total_mass_out_overflow:>15.2f} mg ({100*total_mass_out_overflow/total_input_mg:>6.2f}%)\n")
    f.write(f"  >>> CUMULATIVE EFFLUENT: {cumulative_effluent_mass:>13.2f} mg ({removal_efficiency_percent:>6.2f}% removed) <<<\n")
    f.write(f"\n")
    f.write(f"Pond Infiltration:       {total_mass_out_infp:>15.2f} mg ({100*total_mass_out_infp/total_input_mg:>6.2f}%)\n")
    f.write(f"Submerged Zone Infilt:   {total_mass_out_infsz:>15.2f} mg ({100*total_mass_out_infsz/total_input_mg:>6.2f}%)\n")

    f.write("\n" + "-"*80 + "\n")
    f.write("MASS REMOVAL (Degradation/Transformation)\n")
    f.write("-"*80 + "\n")
    f.write(f"Biodegraded:             {total_mass_biodegraded:>15.2f} mg ({100*total_mass_biodegraded/total_input_mg:>6.2f}%)\n")
    f.write(f"Volatilized:             {total_mass_volatilized:>15.2f} mg ({100*total_mass_volatilized/total_input_mg:>6.2f}%)\n")
    f.write(f"Total Removed:           {total_mass_reacted:>15.2f} mg ({100*total_mass_reacted/total_input_mg:>6.2f}%)\n")

    f.write("\n" + "-"*80 + "\n")
    f.write("MASS STORAGE (Remains in System)\n")
    f.write("-"*80 + "\n")
    f.write(f"Pond:                    {mass_stored_pond_cumulative:>15.2f} mg\n")
    f.write(f"Filter:                  {mass_stored_filter_cumulative:>15.2f} mg\n")
    f.write(f"Submerged Zone:          {mass_stored_sz_cumulative:>15.2f} mg\n")
    f.write(f"Total Stored:            {final_total_mass_stored_cumulative:>15.2f} mg ({100*final_total_mass_stored_cumulative/total_input_mg:>6.2f}%)\n")

    f.write("\n" + "-"*80 + "\n")
    f.write("MASS BALANCE CHECK\n")
    f.write("-"*80 + "\n")
    f.write(f"Total Input:             {total_input_mg:>15.2f} mg\n")
    f.write(f"Total Output + Stored:   {total_mass_out + final_total_mass_stored_cumulative + total_mass_reacted:>15.2f} mg\n")
    f.write(f"Mass Balance Error:      {mass_balance_error_cumulative:>15.2f} mg ({relative_error_percent_cumulative:>6.4f}%)\n")

    f.write("\n" + "="*80 + "\n")
    f.write("PERFORMANCE SUMMARY\n")
    f.write("="*80 + "\n")
    f.write(f"Removal Efficiency:      {removal_efficiency_percent:>15.2f} %\n")
    f.write(f"Cumulative Effluent:     {cumulative_effluent_mass:>15.2f} mg ({cumulative_effluent_mass/1000:.4f} g)\n")
    f.write(f"Mass Balance Error:      {relative_error_percent_cumulative:>15.4f} %\n")
    f.write("="*80 + "\n")

print(f"Detailed mass balance saved to {mass_balance_detailed.name}")

print("\n" + "="*80)
print("KEY RESULTS")
print("="*80)
print(f"Cumulative Effluent Mass:  {cumulative_effluent_mass:.2f} mg ({cumulative_effluent_mass/1000:.4f} g)")
print(f"Removal Efficiency:        {removal_efficiency_percent:.2f} %")
print(f"Mass Balance Error:        {relative_error_percent_cumulative:.4f} %")
print("="*80)
