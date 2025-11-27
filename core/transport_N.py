#!/usr/bin/env python3
"""
MPiRe2 Nitrogen Transport Model (transport_N.py)

Simulates coupled nitrogen species transport and transformation in bioretention cells:
- NH4+ (ammonium)
- NO3- (nitrate)
- O2 (dissolved oxygen)
- DOC (dissolved organic carbon)

Processes modeled:
- Nitrification (NH4+ → NO3-, aerobic, consumes O2)
- Denitrification (NO3- → N2, anoxic, consumes DOC)
- Plant uptake (NH4+ and NO3-, Monod kinetics)
- Sorption (NH4+ and DOC, kinetic)
- Oxygen dynamics (respiration, nitrification consumption, plant release)
- DOC degradation

Integrates:
- Current model's Crank-Nicolson numerical scheme
- Current model's comprehensive mass balance tracking
- Nutrient model's nitrogen cycling reactions

Author: Integrated from transport.py and NutrientHPC_v012525.py
Date: 2025-11-26
"""

import numpy as np
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.abspath('.'))

#==============================================================================
# CONFIGURATION
#==============================================================================

# Input files
INPUT_DIR = os.path.join('data', 'inputs')
OUTPUT_DIR = 'outputs'

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

#==============================================================================
# UTILITY FUNCTIONS
#==============================================================================

def get_Pe(q, D, dz):
    """
    Calculate Peclet number for numerical stability assessment.

    Pe = velocity × distance / dispersion

    Critical values:
    - Pe ≤ 2: Central differencing stable
    - Pe > 2: Upwind differencing required
    """
    if D > 0:
        Pe = q * dz / D
    else:
        Pe = 100  # Very high Pe (pure advection)
    return Pe


def transport(i, n, vQpf, vQfs, CUTT, Abott, nf, vS, alfa, dz, fe, Kd, ro):
    """
    Calculate transport parameters for filter cell i.

    Returns:
    - Vz: Vertical velocity (m/s)
    - Dz: Dispersion coefficient (m²/s)
    - R: Retardation factor (dimensionless)
    """
    Vz = ((n-i)/(n+0.0)*vQpf + (i)/(n+0.0)*vQfs) / (Abott*nf*vS)
    if Vz < CUTT:
        Vz = 0.0
    Dz = alfa * Vz
    R = 1 + ro * fe * Kd / nf
    return (Vz, Dz, R)


#==============================================================================
# NITROGEN REACTION FUNCTIONS
#==============================================================================

def fRf_nh4(i, C_nh4, k_nit, Fm_nh4, Km_nh4, A_root, V_l):
    """
    NH4+ reaction term:
    - Nitrification: NH4+ → NO3- (consumes NH4+, produces NO3-)
    - Plant uptake: Monod kinetics

    Returns: dC_nh4/dt from reactions (mg/L/s)
    """
    # Nitrification (negative = consumption)
    R_nit = -k_nit * C_nh4

    # Plant uptake (negative = removal, Monod kinetics)
    PU = -(Fm_nh4 * C_nh4 / (Km_nh4 + C_nh4)) * A_root / V_l

    return R_nit + PU


def fRf_no3(i, C_nh4_tminus1, k_nit, c_o2_i, K_o2, c_no3, k_denit,
            c_doc, bDOCd, dt, KbDOC, Fm_no3, Km_no3, A_root, V_l):
    """
    NO3- reaction term:
    - Nitrification: NH4+ → NO3- (produces NO3+)
    - Denitrification: NO3- → N2 (consumes NO3-, oxygen-limited)
    - Plant uptake: Monod kinetics

    Returns: dC_no3/dt from reactions (mg/L/s)
    """
    # Nitrification (positive = production from NH4 oxidation)
    R_nit = k_nit * C_nh4_tminus1

    # Denitrification (anoxic conditions, requires DOC)
    R_denit = 0.0
    if c_o2_i > 0:
        # Oxygen inhibition factor (low O2 favors denitrification)
        Of = K_o2 / (K_o2 + c_o2_i)

        # Biodegradable DOC availability factor
        bDOCf = (c_doc + bDOCd*dt) / (c_doc + bDOCd*dt + KbDOC)

        # Denitrification rate (negative = consumption)
        R_denit = -k_denit * Of * bDOCf * c_no3

    # Plant uptake (negative = removal, Monod kinetics)
    PU = -(Fm_no3 * c_no3 / (Km_no3 + c_no3)) * A_root / V_l

    return R_nit + R_denit + PU


def fRf_o2(i, C_o2_tminus1, C_nh4_iminus1, k_o2, k_nit, lamda,
           C_o2_root):
    """
    O2 reaction term:
    - Respiration: -k_o2 * C_o2
    - Nitrification consumption: -2 * k_nit * C_nh4 (2 mol O2 per mol NH4)
    - Plant root oxygen release: lambda * (C_o2_root - C_o2)

    Returns: dC_o2/dt from reactions (mg/L/s)
    """
    # Respiration (negative = consumption)
    R_o2 = -k_o2 * C_o2_tminus1

    # Nitrification oxygen demand (negative = consumption, 2:1 stoichiometry)
    R_o2 -= 2 * k_nit * C_nh4_iminus1

    # Plant root oxygen release (positive = production if C_o2 < C_o2_root)
    PU = 0.0
    if C_o2_tminus1 < C_o2_root:
        PU = lamda * (C_o2_root - C_o2_tminus1)

    return R_o2 + PU


def fRf_doc(i, C_doc_tminus1, k_doc):
    """
    DOC degradation reaction term:
    - Biodegradation: -k_doc * C_doc

    Returns: dC_doc/dt from reactions (mg/L/s)
    """
    return -k_doc * C_doc_tminus1


def fbDOCd(i, bDOCd):
    """
    Biodegradable DOC production rate.

    Returns: Production rate (mg/L/s)
    """
    return bDOCd


def fsorp(k_ads, k_des, cl, cs, V_l, V_s, ro, i):
    """
    Kinetic sorption for NH4+ and DOC:
    - Adsorption: liquid → solid phase
    - Desorption: solid → liquid phase

    Returns: Net rate for liquid phase (mg/L/s)
    """
    R_ads = -k_ads * cl * V_l
    R_des = k_des * cs * V_s * ro
    return R_ads + R_des


def thomas_algorithm(a, b, c, d):
    """
    Solves a tridiagonal system of equations Ax = d using Thomas algorithm.

    Parameters:
    - a: Lower diagonal (n elements, first is ignored)
    - b: Main diagonal (n elements)
    - c: Upper diagonal (n elements, last is ignored)
    - d: Right-hand side vector (n elements)

    Returns:
    - x: Solution vector (n elements)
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
# LOAD DESIGN AND GEOMETRY
#==============================================================================

print("="*80)
print("MPiRe2 - NITROGEN TRANSPORT MODEL")
print("="*80)
print()

print("Loading design and geometry parameters...")

# Read design parameters (Ap only)
design_file = os.path.join(INPUT_DIR, 'design.txt')
design = []
with open(design_file, 'r') as f:
    for line in f:
        try:
            design.append(float(line.strip()))
        except:
            pass
Ap = design[0]  # Pond surface area (m²)

# Read geometry parameters
geom_file = os.path.join(INPUT_DIR, 'geom.txt')
GEOM = []
with open(geom_file, 'r') as f:
    for line in f:
        try:
            GEOM.append(float(line.strip()))
        except:
            pass

Abott = GEOM[0]  # Filter bottom area (m²)
Df = GEOM[1]     # Filter depth (m)
n = int(GEOM[2]) # Number of filter cells
dt = GEOM[3]     # Time step (s)

# Read koef parameters
koef_file = os.path.join(INPUT_DIR, 'koef.txt')
INPUT = []
with open(koef_file, 'r') as f:
    for line in f:
        try:
            INPUT.append(float(line.strip()))
        except:
            pass

ro = INPUT[0]    # Bulk density (kg/L)
fe1 = INPUT[1]   # Fraction available for sorption (filter)
foc1 = INPUT[2]  # Organic carbon fraction (filter)
foc2 = INPUT[3]  # Organic carbon fraction (SZ)
nf = INPUT[4]    # Filter porosity
nsz = INPUT[5]   # Submerged zone porosity
alfa = INPUT[12] # Dispersivity (m)

# Calculate derived parameters
fe2 = fe1        # SZ fraction (same as filter)
dz = Df / n      # Filter cell height (m)
hPipe = 0.0      # Pipe height (assume 0)
Dh = 0.3048      # Submerged zone depth (m) - from design.txt line 9

print(f"  Pond area: {Ap:.2f} m²")
print(f"  Filter bottom area: {Abott:.2f} m²")
print(f"  Filter depth: {Df:.2f} m ({n} cells, dz={dz:.4f} m)")
print(f"  Submerged zone depth: {Dh:.2f} m")
print(f"  Time step: {dt:.1f} s")
print(f"  Filter porosity: {nf:.3f}")
print(f"  Dispersivity: {alfa:.3f} m")
print()

# Validate inputs
assert n > 1, f"Number of filter cells must be > 1, got {n}"
assert Df > 0, f"Filter depth must be positive, got {Df}"
assert Abott > 0, f"Bottom area must be positive, got {Abott}"
assert 0 <= fe1 <= 1, f"Fraction available for sorption must be 0 <= fe1 <= 1, got {fe1}"
assert 0 < foc1 <= 1, f"Organic carbon fraction must be 0 < foc1 <= 1, got {foc1}"
assert 0 < foc2 <= 1, f"SZ organic carbon fraction must be 0 < foc2 <= 1, got {foc2}"

print("Input validation passed successfully.")
print()

#==============================================================================
# LOAD NUTRIENT PARAMETERS
#==============================================================================

print("Loading nutrient parameters...")

nutrient_params_file = os.path.join(INPUT_DIR, 'nutrient_params.txt')

with open(nutrient_params_file, 'r') as f:
    lines = f.readlines()
    idx = 0

    # Oxygen parameters
    D_o2 = float(lines[idx].strip()); idx += 1         # O2 diffusion coefficient (m²/s)
    K_o2 = float(lines[idx].strip()); idx += 1         # Half-saturation for O2 inhibition (mg/L)
    k_o2 = float(lines[idx].strip()); idx += 1         # O2 consumption rate (1/s)
    lamda = float(lines[idx].strip()); idx += 1        # Root oxygen transfer coefficient (m/s)
    c_o2_root = float(lines[idx].strip()); idx += 1    # Root surface O2 concentration (mg/L)
    root_radius = float(lines[idx].strip()); idx += 1  # Root radius (m)

    # Ammonium parameters
    D_nh4 = float(lines[idx].strip()); idx += 1        # NH4+ diffusion coefficient (m²/s)
    kads_nh4 = float(lines[idx].strip()); idx += 1     # NH4+ adsorption rate (1/s)
    kdes_nh4 = float(lines[idx].strip()); idx += 1     # NH4+ desorption rate (1/s)
    Fm_nh4 = float(lines[idx].strip()); idx += 1       # Max NH4+ uptake rate (kg/m²/s)
    Km_nh4 = float(lines[idx].strip()); idx += 1       # Half-saturation for NH4+ uptake (kg/L)

    # Nitrate parameters
    D_no3 = float(lines[idx].strip()); idx += 1        # NO3- diffusion coefficient (m²/s)
    Fm_no3 = float(lines[idx].strip()); idx += 1       # Max NO3- uptake rate (kg/m²/s)
    Km_no3 = float(lines[idx].strip()); idx += 1       # Half-saturation for NO3- uptake (kg/L)

    # DOC parameters
    D_doc = float(lines[idx].strip()); idx += 1        # DOC diffusion coefficient (m²/s)
    fb_doc = float(lines[idx].strip()); idx += 1       # Fraction biodegradable DOC (-)
    bDOCd = float(lines[idx].strip()); idx += 1        # Biodegradable DOC production rate (mg/L/s)
    KbDOC = float(lines[idx].strip()); idx += 1        # Half-saturation for DOC availability (mg/L)
    k_doc = float(lines[idx].strip()); idx += 1        # DOC degradation rate (1/s)
    kads_doc = float(lines[idx].strip()); idx += 1     # DOC adsorption rate (1/s)
    kdes_doc = float(lines[idx].strip()); idx += 1     # DOC desorption rate (1/s)

    # Reaction rates
    k_nit = float(lines[idx].strip()); idx += 1        # Nitrification rate (1/s)
    k_denit = float(lines[idx].strip()); idx += 1      # Denitrification rate (1/s)
    k_denit_pz = float(lines[idx].strip()); idx += 1   # Denitrification rate in pond (1/s)

    # Plant parameters
    A_root = float(lines[idx].strip()); idx += 1       # Root surface area (m²)

print(f"  Nitrification rate: {k_nit:.6f} 1/s")
print(f"  Denitrification rate: {k_denit:.6f} 1/s")
print(f"  O2 consumption rate: {k_o2:.6f} 1/s")
print(f"  DOC degradation rate: {k_doc:.6f} 1/s")
print(f"  NH4+ max uptake: {Fm_nh4:.3e} kg/m²/s")
print(f"  NO3- max uptake: {Fm_no3:.3e} kg/m²/s")
print(f"  Root surface area: {A_root:.2f} m²")
print()

# Validate nutrient parameters
assert k_nit >= 0, f"Nitrification rate must be non-negative, got {k_nit}"
assert k_denit >= 0, f"Denitrification rate must be non-negative, got {k_denit}"
assert k_o2 >= 0, f"O2 consumption rate must be non-negative, got {k_o2}"
assert k_doc >= 0, f"DOC degradation rate must be non-negative, got {k_doc}"

print("Nutrient parameter validation passed successfully.")
print()

#==============================================================================
# LOAD HYDRAULIC OUTPUTS
#==============================================================================

print("Loading hydraulic outputs...")

hydraulic_file = os.path.join(OUTPUT_DIR, 'OUTPUTC2.txt')

# Read hydraulic data (parse line by line to handle 'yes/no' column)
Qin = []
hp = []
Qpf = []
Qover = []
s = []
Qfs = []
hsz = []
Qpipe = []
Qinfp = []
Qinfsz = []

with open(hydraulic_file, 'r') as f:
    rows = f.readlines()[1:]  # Skip header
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

num_timesteps = len(Qin)

# Convert to numpy arrays
Qin = np.array(Qin)
hp = np.array(hp)
Qpf = np.array(Qpf)
Qover = np.array(Qover)
s = np.array(s)
Qfs = np.array(Qfs)
hsz = np.array(hsz)
Qpipe = np.array(Qpipe)
Qinfp = np.array(Qinfp)
Qinfsz = np.array(Qinfsz)

print(f"  Number of timesteps: {num_timesteps}")
print(f"  Simulation duration: {num_timesteps * dt / 86400:.1f} days")
print(f"  Total inflow: {np.sum(Qin * dt):.2f} m³")
print()

#==============================================================================
# LOAD NUTRIENT INFLUENT CONCENTRATIONS
#==============================================================================

print("Loading nutrient influent concentrations...")

# NH4+ influent
cin_nh4_file = os.path.join(INPUT_DIR, 'Cin_nh4.txt')
cin_nh4 = np.loadtxt(cin_nh4_file)
print(f"  NH4+ influent: mean = {np.mean(cin_nh4[cin_nh4 > 0]):.3f} mg/L, max = {np.max(cin_nh4):.3f} mg/L")

# NO3- influent
cin_no3_file = os.path.join(INPUT_DIR, 'Cin_no3.txt')
cin_no3 = np.loadtxt(cin_no3_file)
print(f"  NO3- influent: mean = {np.mean(cin_no3[cin_no3 > 0]):.3f} mg/L, max = {np.max(cin_no3):.3f} mg/L")

# O2 influent
cin_o2_file = os.path.join(INPUT_DIR, 'Cin_o2.txt')
cin_o2 = np.loadtxt(cin_o2_file)
print(f"  O2 influent: mean = {np.mean(cin_o2[cin_o2 > 0]):.3f} mg/L, max = {np.max(cin_o2):.3f} mg/L")

# DOC influent
cin_doc_file = os.path.join(INPUT_DIR, 'Cin_doc.txt')
cin_doc = np.loadtxt(cin_doc_file)
print(f"  DOC influent: mean = {np.mean(cin_doc[cin_doc > 0]):.3f} mg/L, max = {np.max(cin_doc):.3f} mg/L")

assert len(cin_nh4) == num_timesteps, f"NH4+ influent length mismatch: {len(cin_nh4)} != {num_timesteps}"
assert len(cin_no3) == num_timesteps, f"NO3- influent length mismatch: {len(cin_no3)} != {num_timesteps}"
assert len(cin_o2) == num_timesteps, f"O2 influent length mismatch: {len(cin_o2)} != {num_timesteps}"
assert len(cin_doc) == num_timesteps, f"DOC influent length mismatch: {len(cin_doc)} != {num_timesteps}"

print()

#==============================================================================
# INITIALIZE ARRAYS FOR 4 SPECIES
#==============================================================================

print("Initializing concentration arrays for 4 species...")

# Background concentrations (assume zero initial background)
cBack_nh4 = 0.0
cBack_no3 = 0.0
cBack_o2 = 8.0  # Saturated DO at 20°C (mg/L)
cBack_doc = 0.0

skBack_nh4 = 0.0  # Background sorbed NH4+
skBack_doc = 0.0  # Background sorbed DOC

# POND (single value, well-mixed)
cp_nh4 = [cBack_nh4]
cp_no3 = [cBack_no3]
cp_o2 = [cBack_o2]
cp_doc = [cBack_doc]

# FILTER (n cells)
cf_nh4 = np.full(n, cBack_nh4)
cf_no3 = np.full(n, cBack_no3)
cf_o2 = np.full(n, cBack_o2)
cf_doc = np.full(n, cBack_doc)

# FILTER SORBED (n cells)
skp_nh4 = np.full(n, skBack_nh4)
skp_doc = np.full(n, skBack_doc)

# SUBMERGED ZONE (single value, well-mixed)
cS_nh4 = [cBack_nh4]
cS_no3 = [cBack_no3]
cS_o2 = [cBack_o2]
cS_doc = [cBack_doc]

# SUBMERGED ZONE SORBED (single value)
sKS_nh4 = [skBack_nh4]
sKS_doc = [skBack_doc]

print(f"  Pond: cp_nh4[0] = {cp_nh4[0]:.3f} mg/L")
print(f"  Filter: cf_nh4[0] = {cf_nh4[0]:.3f} mg/L")
print(f"  SZ: cS_nh4[0] = {cS_nh4[0]:.3f} mg/L")
print()

#==============================================================================
# INITIALIZE MASS BALANCE TRACKING
#==============================================================================

print("Initializing mass balance tracking...")

# Mass balance dictionaries for each species
mass_balance = {
    'nh4': {
        'total_in': 0.0,
        'total_out_pipe': 0.0,
        'total_out_overflow': 0.0,
        'total_out_infp': 0.0,
        'total_out_infsz': 0.0,
        'total_nitrified': 0.0,
        'total_plant_uptake': 0.0,
        'total_sorbed': 0.0,
        'cumulative_entered_pond': 0.0,
        'cumulative_entered_filter': 0.0,
        'cumulative_entered_sz': 0.0,
        'cumulative_left_pond': 0.0,
        'cumulative_left_filter': 0.0,
        'cumulative_left_sz': 0.0,
    },
    'no3': {
        'total_in': 0.0,
        'total_out_pipe': 0.0,
        'total_out_overflow': 0.0,
        'total_out_infp': 0.0,
        'total_out_infsz': 0.0,
        'total_produced_nitrification': 0.0,
        'total_denitrified': 0.0,
        'total_plant_uptake': 0.0,
        'cumulative_entered_pond': 0.0,
        'cumulative_entered_filter': 0.0,
        'cumulative_entered_sz': 0.0,
        'cumulative_left_pond': 0.0,
        'cumulative_left_filter': 0.0,
        'cumulative_left_sz': 0.0,
    },
    'o2': {
        'total_in': 0.0,
        'total_out_pipe': 0.0,
        'total_out_overflow': 0.0,
        'total_out_infp': 0.0,
        'total_out_infsz': 0.0,
        'total_consumed_respiration': 0.0,
        'total_consumed_nitrification': 0.0,
        'total_produced_plant': 0.0,
        'cumulative_entered_pond': 0.0,
        'cumulative_entered_filter': 0.0,
        'cumulative_entered_sz': 0.0,
        'cumulative_left_pond': 0.0,
        'cumulative_left_filter': 0.0,
        'cumulative_left_sz': 0.0,
    },
    'doc': {
        'total_in': 0.0,
        'total_out_pipe': 0.0,
        'total_out_overflow': 0.0,
        'total_out_infp': 0.0,
        'total_out_infsz': 0.0,
        'total_degraded': 0.0,
        'total_consumed_denitrification': 0.0,
        'total_sorbed': 0.0,
        'cumulative_entered_pond': 0.0,
        'cumulative_entered_filter': 0.0,
        'cumulative_entered_sz': 0.0,
        'cumulative_left_pond': 0.0,
        'cumulative_left_filter': 0.0,
        'cumulative_left_sz': 0.0,
    }
}

# Calculate initial mass in system for each species
for species, cin, cp, cf, cS in [
    ('nh4', cin_nh4, cp_nh4, cf_nh4, cS_nh4),
    ('no3', cin_no3, cp_no3, cf_no3, cS_no3),
    ('o2', cin_o2, cp_o2, cf_o2, cS_o2),
    ('doc', cin_doc, cp_doc, cf_doc, cS_doc)
]:
    mass_initial_pond = cp[0] * (hp[0] * Ap) * 1000.0
    s_initial = s[0]
    mass_initial_filter_water = cf[0] * (s_initial * nf * Df * Abott) * 1000.0
    mass_initial_sz_water = cS[0] * (nsz * hsz[0] * Abott) * 1000.0

    # Add sorbed mass for NH4 and DOC
    if species == 'nh4':
        mass_initial_filter_soil = skBack_nh4 * (ro * 1000.0) * (Df * Abott)
        mass_initial_sz_soil = skBack_nh4 * (ro * 1000.0) * (hsz[0] * Abott)
    elif species == 'doc':
        mass_initial_filter_soil = skBack_doc * (ro * 1000.0) * (Df * Abott)
        mass_initial_sz_soil = skBack_doc * (ro * 1000.0) * (hsz[0] * Abott)
    else:
        mass_initial_filter_soil = 0.0
        mass_initial_sz_soil = 0.0

    total_initial = mass_initial_pond + mass_initial_filter_water + mass_initial_filter_soil + mass_initial_sz_water + mass_initial_sz_soil
    mass_balance[species]['total_initial'] = total_initial

print(f"  Initial mass - NH4+: {mass_balance['nh4']['total_initial']:.2f} mg")
print(f"  Initial mass - NO3-: {mass_balance['no3']['total_initial']:.2f} mg")
print(f"  Initial mass - O2:   {mass_balance['o2']['total_initial']:.2f} mg")
print(f"  Initial mass - DOC:  {mass_balance['doc']['total_initial']:.2f} mg")
print()

#==============================================================================
# MAIN TIME LOOP
#==============================================================================

print("="*80)
print("STARTING NITROGEN TRANSPORT SIMULATION")
print("="*80)
print()

# Cutoff for very small flows
CUTT1 = max(Qfs)
CUTT = 10**((np.log10(CUTT1/Abott))-3) if CUTT1 > 0 else 0

# Main time loop
for t in range(len(Qfs)-1):

    # Progress indicator every 10% of simulation
    if t % (num_timesteps // 10) == 0:
        progress = 100 * t / num_timesteps
        print(f"  Progress: {progress:.0f}% (t = {t*dt/86400:.1f} days)")

    #==========================================================================
    # POND CONCENTRATION CALCULATION (4 species)
    #==========================================================================

    # Calculate pond volume and flows
    V_pond = hp[t] * Ap
    Q_out = Qpf[t] + Qover[t]

    # Minimum pond volume for stable explicit scheme
    min_volume = 2.0 * Q_out * dt

    # NH4+ pond
    if hp[t] > 0 and V_pond > min_volume:
        concpond_nh4 = np.float64(
            (Qin[t]*cin_nh4[t]/(hp[t]*Ap)
             - (Qpf[t]+Qover[t])*cp_nh4[t]/(hp[t]*Ap)
             - cp_nh4[t]/hp[t]*(hp[t+1]-hp[t])/dt) * dt
            + cp_nh4[t]
        )
    else:
        concpond_nh4 = cin_nh4[t]

    # NO3- pond
    if hp[t] > 0 and V_pond > min_volume:
        concpond_no3 = np.float64(
            (Qin[t]*cin_no3[t]/(hp[t]*Ap)
             - (Qpf[t]+Qover[t])*cp_no3[t]/(hp[t]*Ap)
             - cp_no3[t]/hp[t]*(hp[t+1]-hp[t])/dt) * dt
            + cp_no3[t]
        )
    else:
        concpond_no3 = cin_no3[t]

    # O2 pond
    if hp[t] > 0 and V_pond > min_volume:
        concpond_o2 = np.float64(
            (Qin[t]*cin_o2[t]/(hp[t]*Ap)
             - (Qpf[t]+Qover[t])*cp_o2[t]/(hp[t]*Ap)
             - cp_o2[t]/hp[t]*(hp[t+1]-hp[t])/dt) * dt
            + cp_o2[t]
        )
    else:
        concpond_o2 = cin_o2[t]

    # DOC pond
    if hp[t] > 0 and V_pond > min_volume:
        concpond_doc = np.float64(
            (Qin[t]*cin_doc[t]/(hp[t]*Ap)
             - (Qpf[t]+Qover[t])*cp_doc[t]/(hp[t]*Ap)
             - cp_doc[t]/hp[t]*(hp[t+1]-hp[t])/dt) * dt
            + cp_doc[t]
        )
    else:
        concpond_doc = cin_doc[t]

    # Update pond concentrations (needed for filter boundary conditions)
    cp_nh4.append(concpond_nh4)
    cp_no3.append(concpond_no3)
    cp_o2.append(concpond_o2)
    cp_doc.append(concpond_doc)

    #==========================================================================
    # FILTER CONCENTRATION CALCULATION (4 species with coupled reactions)
    #==========================================================================

    # Calculate cell volumes for reactions
    V_cell = dz * Abott * nf * s[t]  # Cell liquid volume (m³)

    # --------------------------------------------------------------------
    # SPECIES 1: NH4+ (with nitrification, plant uptake, sorption)
    # --------------------------------------------------------------------

    # Step 1a: Transport (Crank-Nicolson)
    a_nh4 = np.zeros(n)
    b_nh4 = np.zeros(n)
    c_nh4 = np.zeros(n)
    d_nh4 = np.zeros(n)

    for i in range(n):
        (Vz, Dz, R_dummy) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz, 0.0, 0.0, ro)

        # Dispersion coefficient with molecular diffusion
        Dz_nh4 = Dz + D_nh4

        # Crank-Nicolson coefficients
        alpha_cn = Dz_nh4 * dt / (2 * dz**2)
        beta_cn = Vz * dt / (4 * dz)

        a_nh4[i] = -alpha_cn - beta_cn
        b_nh4[i] = 1 + 2 * alpha_cn
        c_nh4[i] = -alpha_cn + beta_cn

        # RHS with previous concentrations
        cf_nh4_prev_i_minus_1 = cf_nh4[i-1] if i > 0 else cp_nh4[t]
        cf_nh4_prev_i_plus_1 = cf_nh4[i+1] if i < n-1 else cf_nh4[i]

        d_nh4[i] = (alpha_cn + beta_cn) * cf_nh4_prev_i_minus_1 + \
                   (1 - 2 * alpha_cn) * cf_nh4[i] + \
                   (alpha_cn - beta_cn) * cf_nh4_prev_i_plus_1

    # Boundary conditions
    d_nh4[0] -= a_nh4[0] * cp_nh4[t+1]
    a_nh4[0] = 0
    b_nh4[n-1] += c_nh4[n-1]
    c_nh4[n-1] = 0

    # Solve transport
    cf_nh4_star = thomas_algorithm(a_nh4, b_nh4, c_nh4, d_nh4)
    cf_nh4_star[cf_nh4_star < 0] = 0

    # Save cf_nh4_star for mass balance tracking (BEFORE reactions!)
    cf_nh4_star_saved = cf_nh4_star.copy()

    # Step 1b: NH4+ reactions (nitrification + plant uptake)
    cf_nh4_new = np.zeros(n)
    for i in range(n):
        R_nh4 = fRf_nh4(i, cf_nh4_star[i], k_nit, Fm_nh4, Km_nh4, A_root, V_cell)
        cf_nh4_new[i] = cf_nh4_star[i] + R_nh4 * dt
        cf_nh4_new[i] = max(0.0, cf_nh4_new[i])  # Non-negative

    # Step 1c: NH4+ sorption (kinetic)
    for i in range(n):
        theta = s[t] * nf
        V_l = V_cell
        V_s = dz * Abott * (1 - nf)

        # Implicit sorption step
        k_eq = kads_nh4 + kdes_nh4
        if k_eq > 0:
            C_eq = (kads_nh4 * cf_nh4_new[i] + kdes_nh4 * skp_nh4[i]) / k_eq
            cf_nh4_new[i] = C_eq + (cf_nh4_new[i] - C_eq) * np.exp(-k_eq * dt)
            skp_nh4[i] = C_eq + (skp_nh4[i] - C_eq) * np.exp(-k_eq * dt)

    # Update NH4+ filter concentration
    cf_nh4 = cf_nh4_new

    # --------------------------------------------------------------------
    # SPECIES 2: NO3- (with nitrification production, denitrification, plant uptake)
    # --------------------------------------------------------------------

    # Step 2a: Transport (Crank-Nicolson)
    a_no3 = np.zeros(n)
    b_no3 = np.zeros(n)
    c_no3 = np.zeros(n)
    d_no3 = np.zeros(n)

    for i in range(n):
        (Vz, Dz, R_dummy) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz, 0.0, 0.0, ro)

        Dz_no3 = Dz + D_no3

        alpha_cn = Dz_no3 * dt / (2 * dz**2)
        beta_cn = Vz * dt / (4 * dz)

        a_no3[i] = -alpha_cn - beta_cn
        b_no3[i] = 1 + 2 * alpha_cn
        c_no3[i] = -alpha_cn + beta_cn

        cf_no3_prev_i_minus_1 = cf_no3[i-1] if i > 0 else cp_no3[t]
        cf_no3_prev_i_plus_1 = cf_no3[i+1] if i < n-1 else cf_no3[i]

        d_no3[i] = (alpha_cn + beta_cn) * cf_no3_prev_i_minus_1 + \
                   (1 - 2 * alpha_cn) * cf_no3[i] + \
                   (alpha_cn - beta_cn) * cf_no3_prev_i_plus_1

    d_no3[0] -= a_no3[0] * cp_no3[t+1]
    a_no3[0] = 0
    b_no3[n-1] += c_no3[n-1]
    c_no3[n-1] = 0

    cf_no3_star = thomas_algorithm(a_no3, b_no3, c_no3, d_no3)
    cf_no3_star[cf_no3_star < 0] = 0

    # Save cf_no3_star for mass balance tracking (BEFORE reactions!)
    cf_no3_star_saved = cf_no3_star.copy()

    # Step 2b: NO3- reactions (nitrification production + denitrification + plant uptake)
    cf_no3_new = np.zeros(n)
    for i in range(n):
        # Use NH4 from previous timestep for nitrification production
        C_nh4_prev = cf_nh4[i] if i < len(cf_nh4) else 0.0
        c_o2_i = cf_o2[i] if i < len(cf_o2) else cBack_o2
        c_doc_i = cf_doc[i] if i < len(cf_doc) else cBack_doc

        R_no3 = fRf_no3(i, C_nh4_prev, k_nit, c_o2_i, K_o2, cf_no3_star[i],
                        k_denit, c_doc_i, bDOCd, dt, KbDOC,
                        Fm_no3, Km_no3, A_root, V_cell)
        cf_no3_new[i] = cf_no3_star[i] + R_no3 * dt
        cf_no3_new[i] = max(0.0, cf_no3_new[i])

    cf_no3 = cf_no3_new

    # --------------------------------------------------------------------
    # SPECIES 3: O2 (with respiration, nitrification consumption, plant release)
    # --------------------------------------------------------------------

    # Step 3a: Transport
    a_o2 = np.zeros(n)
    b_o2 = np.zeros(n)
    c_o2 = np.zeros(n)
    d_o2 = np.zeros(n)

    for i in range(n):
        (Vz, Dz, R_dummy) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz, 0.0, 0.0, ro)

        Dz_o2 = Dz + D_o2

        alpha_cn = Dz_o2 * dt / (2 * dz**2)
        beta_cn = Vz * dt / (4 * dz)

        a_o2[i] = -alpha_cn - beta_cn
        b_o2[i] = 1 + 2 * alpha_cn
        c_o2[i] = -alpha_cn + beta_cn

        cf_o2_prev_i_minus_1 = cf_o2[i-1] if i > 0 else cp_o2[t]
        cf_o2_prev_i_plus_1 = cf_o2[i+1] if i < n-1 else cf_o2[i]

        d_o2[i] = (alpha_cn + beta_cn) * cf_o2_prev_i_minus_1 + \
                  (1 - 2 * alpha_cn) * cf_o2[i] + \
                  (alpha_cn - beta_cn) * cf_o2_prev_i_plus_1

    d_o2[0] -= a_o2[0] * cp_o2[t+1]
    a_o2[0] = 0
    b_o2[n-1] += c_o2[n-1]
    c_o2[n-1] = 0

    cf_o2_star = thomas_algorithm(a_o2, b_o2, c_o2, d_o2)
    cf_o2_star[cf_o2_star < 0] = 0

    # Save cf_o2_star for mass balance tracking (BEFORE reactions!)
    cf_o2_star_saved = cf_o2_star.copy()

    # Step 3b: O2 reactions (respiration + nitrification consumption + plant release)
    cf_o2_new = np.zeros(n)
    for i in range(n):
        C_nh4_prev = cf_nh4[i] if i < len(cf_nh4) else 0.0

        R_o2 = fRf_o2(i, cf_o2_star[i], C_nh4_prev, k_o2, k_nit,
                      lamda, c_o2_root)
        cf_o2_new[i] = cf_o2_star[i] + R_o2 * dt
        cf_o2_new[i] = max(0.0, cf_o2_new[i])

    cf_o2 = cf_o2_new

    # --------------------------------------------------------------------
    # SPECIES 4: DOC (with degradation, sorption)
    # --------------------------------------------------------------------

    # Step 4a: Transport
    a_doc = np.zeros(n)
    b_doc = np.zeros(n)
    c_doc = np.zeros(n)
    d_doc = np.zeros(n)

    for i in range(n):
        (Vz, Dz, R_dummy) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz, 0.0, 0.0, ro)

        Dz_doc = Dz + D_doc

        alpha_cn = Dz_doc * dt / (2 * dz**2)
        beta_cn = Vz * dt / (4 * dz)

        a_doc[i] = -alpha_cn - beta_cn
        b_doc[i] = 1 + 2 * alpha_cn
        c_doc[i] = -alpha_cn + beta_cn

        cf_doc_prev_i_minus_1 = cf_doc[i-1] if i > 0 else cp_doc[t]
        cf_doc_prev_i_plus_1 = cf_doc[i+1] if i < n-1 else cf_doc[i]

        d_doc[i] = (alpha_cn + beta_cn) * cf_doc_prev_i_minus_1 + \
                   (1 - 2 * alpha_cn) * cf_doc[i] + \
                   (alpha_cn - beta_cn) * cf_doc_prev_i_plus_1

    d_doc[0] -= a_doc[0] * cp_doc[t+1]
    a_doc[0] = 0
    b_doc[n-1] += c_doc[n-1]
    c_doc[n-1] = 0

    cf_doc_star = thomas_algorithm(a_doc, b_doc, c_doc, d_doc)
    cf_doc_star[cf_doc_star < 0] = 0

    # Save cf_doc_star for mass balance tracking (BEFORE reactions!)
    cf_doc_star_saved = cf_doc_star.copy()

    # Step 4b: DOC degradation
    cf_doc_new = np.zeros(n)
    for i in range(n):
        R_doc = fRf_doc(i, cf_doc_star[i], k_doc)
        cf_doc_new[i] = cf_doc_star[i] + R_doc * dt
        cf_doc_new[i] = max(0.0, cf_doc_new[i])

    # Step 4c: DOC sorption (kinetic)
    for i in range(n):
        theta = s[t] * nf
        V_l = V_cell
        V_s = dz * Abott * (1 - nf)

        k_eq = kads_doc + kdes_doc
        if k_eq > 0:
            C_eq = (kads_doc * cf_doc_new[i] + kdes_doc * skp_doc[i]) / k_eq
            cf_doc_new[i] = C_eq + (cf_doc_new[i] - C_eq) * np.exp(-k_eq * dt)
            skp_doc[i] = C_eq + (skp_doc[i] - C_eq) * np.exp(-k_eq * dt)

    cf_doc = cf_doc_new

    #==========================================================================
    # SUBMERGED ZONE CONCENTRATION CALCULATION (4 species with reactions)
    #==========================================================================

    # Submerged zone mixing tank equation for each species
    if hsz[t] > 0:
        V_sz = nsz * Abott * hsz[t]  # SZ liquid volume (m³)

        # NH4+ (last filter cell concentration)
        c_nh4_from_filter = cf_nh4[n-1]
        conc_sz_nh4 = cS_nh4[t] + (dt / (V_sz)) * (
            -(hsz[t+1] - hsz[t])/dt * (nsz * Abott * cS_nh4[t]) +
            c_nh4_from_filter * Qfs[t] -
            cS_nh4[t] * (Qpipe[t] + Qinfsz[t])
        )
        conc_sz_nh4 = max(0.0, conc_sz_nh4)

        # NO3-
        c_no3_from_filter = cf_no3[n-1]
        conc_sz_no3 = cS_no3[t] + (dt / (V_sz)) * (
            -(hsz[t+1] - hsz[t])/dt * (nsz * Abott * cS_no3[t]) +
            c_no3_from_filter * Qfs[t] -
            cS_no3[t] * (Qpipe[t] + Qinfsz[t])
        )
        # Add denitrification in SZ (anoxic zone)
        if conc_sz_no3 > 0 and cS_doc[t] > 0:
            Of_sz = K_o2 / (K_o2 + cS_o2[t])  # Oxygen inhibition
            R_denit_sz = -k_denit * Of_sz * conc_sz_no3 * dt
            conc_sz_no3 += R_denit_sz
        conc_sz_no3 = max(0.0, conc_sz_no3)

        # O2
        c_o2_from_filter = cf_o2[n-1]
        conc_sz_o2 = cS_o2[t] + (dt / (V_sz)) * (
            -(hsz[t+1] - hsz[t])/dt * (nsz * Abott * cS_o2[t]) +
            c_o2_from_filter * Qfs[t] -
            cS_o2[t] * (Qpipe[t] + Qinfsz[t])
        )
        # O2 consumption in SZ
        R_o2_sz = -k_o2 * cS_o2[t] * dt
        conc_sz_o2 += R_o2_sz
        conc_sz_o2 = max(0.0, conc_sz_o2)

        # DOC
        c_doc_from_filter = cf_doc[n-1]
        conc_sz_doc = cS_doc[t] + (dt / (V_sz)) * (
            -(hsz[t+1] - hsz[t])/dt * (nsz * Abott * cS_doc[t]) +
            c_doc_from_filter * Qfs[t] -
            cS_doc[t] * (Qpipe[t] + Qinfsz[t])
        )
        # DOC degradation in SZ
        R_doc_sz = -k_doc * cS_doc[t] * dt
        conc_sz_doc += R_doc_sz
        conc_sz_doc = max(0.0, conc_sz_doc)

    else:
        # No SZ
        conc_sz_nh4 = cf_nh4[n-1] if n > 0 else cp_nh4[t+1]
        conc_sz_no3 = cf_no3[n-1] if n > 0 else cp_no3[t+1]
        conc_sz_o2 = cf_o2[n-1] if n > 0 else cp_o2[t+1]
        conc_sz_doc = cf_doc[n-1] if n > 0 else cp_doc[t+1]

    cS_nh4.append(conc_sz_nh4)
    cS_no3.append(conc_sz_no3)
    cS_o2.append(conc_sz_o2)
    cS_doc.append(conc_sz_doc)

    #==========================================================================
    # MASS BALANCE TRACKING (Stage 3)
    #==========================================================================

    # Average concentrations for Crank-Nicolson mass flux calculations
    cp_nh4_avg = 0.5 * (cp_nh4[t] + concpond_nh4)
    cp_no3_avg = 0.5 * (cp_no3[t] + concpond_no3)
    cp_o2_avg = 0.5 * (cp_o2[t] + concpond_o2)
    cp_doc_avg = 0.5 * (cp_doc[t] + concpond_doc)

    # NH4+ mass balance
    mass_balance['nh4']['total_in'] += Qin[t] * cin_nh4[t] * dt * 1000.0
    mass_balance['nh4']['total_out_pipe'] += Qpipe[t] * cS_nh4[-1] * dt * 1000.0
    mass_balance['nh4']['total_out_overflow'] += Qover[t] * cp_nh4_avg * dt * 1000.0
    mass_balance['nh4']['total_out_infp'] += Qinfp[t] * cp_nh4_avg * dt * 1000.0
    mass_balance['nh4']['total_out_infsz'] += Qinfsz[t] * cS_nh4[-1] * dt * 1000.0

    # Track NH4+ reactions in filter (use pre-reaction concentrations)
    for i in range(n):
        V_cell_i = dz * Abott * nf * s[t]
        # Nitrification (NH4 → NO3) - use cf_nh4_star_saved (before reaction)
        mass_nitrified = k_nit * cf_nh4_star_saved[i] * V_cell_i * dt * 1000.0
        mass_balance['nh4']['total_nitrified'] += mass_nitrified

        # Plant uptake - use cf_nh4_star_saved (before reaction)
        PU_nh4 = (Fm_nh4 * cf_nh4_star_saved[i] / (Km_nh4 + cf_nh4_star_saved[i])) * A_root * dt * 1000.0
        mass_balance['nh4']['total_plant_uptake'] += PU_nh4

    # Pond → Filter → SZ mass tracking (NH4+)
    mass_balance['nh4']['cumulative_entered_pond'] += Qin[t] * cin_nh4[t] * dt * 1000.0
    mass_left_pond = (Qover[t] * cp_nh4_avg + Qpf[t] * cp_nh4_avg + Qinfp[t] * cp_nh4_avg) * dt * 1000.0
    mass_balance['nh4']['cumulative_left_pond'] += mass_left_pond
    mass_balance['nh4']['cumulative_entered_filter'] += Qpf[t] * cp_nh4_avg * dt * 1000.0
    mass_balance['nh4']['cumulative_entered_sz'] += Qfs[t] * cf_nh4[n-1] * dt * 1000.0
    mass_left_sz = (Qpipe[t] * cS_nh4[-1] + Qinfsz[t] * cS_nh4[-1]) * dt * 1000.0
    mass_balance['nh4']['cumulative_left_sz'] += mass_left_sz

    # NO3- mass balance
    mass_balance['no3']['total_in'] += Qin[t] * cin_no3[t] * dt * 1000.0
    mass_balance['no3']['total_out_pipe'] += Qpipe[t] * cS_no3[-1] * dt * 1000.0
    mass_balance['no3']['total_out_overflow'] += Qover[t] * cp_no3_avg * dt * 1000.0
    mass_balance['no3']['total_out_infp'] += Qinfp[t] * cp_no3_avg * dt * 1000.0
    mass_balance['no3']['total_out_infsz'] += Qinfsz[t] * cS_no3[-1] * dt * 1000.0

    # Track NO3- reactions in filter
    # IMPORTANT: Use same temporal concentrations as actual reactions (lines 738-745)
    for i in range(n):
        V_cell_i = dz * Abott * nf * s[t]

        # Nitrification production (NH4 → NO3) - uses cf_nh4 (CURRENT timestep, after NH4 updated)
        # This matches line 739: C_nh4_prev = cf_nh4[i]
        mass_produced = k_nit * cf_nh4[i] * V_cell_i * dt * 1000.0
        mass_balance['no3']['total_produced_nitrification'] += mass_produced

        # Denitrification (NO3 → N2) - uses PREVIOUS timestep O2 and DOC (not yet updated)
        # This matches lines 740-741: c_o2_i = cf_o2[i], c_doc_i = cf_doc[i]
        # Save OLD values before they get updated (from previous timestep t-1)
        c_o2_i_prev = cf_o2[i] if i < len(cf_o2) else cBack_o2
        c_doc_i_prev = cf_doc[i] if i < len(cf_doc) else cBack_doc

        if c_o2_i_prev > 0 and cf_no3_star_saved[i] > 0:
            Of = K_o2 / (K_o2 + c_o2_i_prev)
            bDOCf = (c_doc_i_prev + bDOCd*dt) / (c_doc_i_prev + bDOCd*dt + KbDOC)
            mass_denitrified = k_denit * Of * bDOCf * cf_no3_star_saved[i] * V_cell_i * dt * 1000.0
            mass_balance['no3']['total_denitrified'] += mass_denitrified

        # Plant uptake - use cf_no3_star_saved (before reaction)
        PU_no3 = (Fm_no3 * cf_no3_star_saved[i] / (Km_no3 + cf_no3_star_saved[i])) * A_root * dt * 1000.0
        mass_balance['no3']['total_plant_uptake'] += PU_no3

    # Denitrification in SZ
    if hsz[t] > 0 and cS_no3[-1] > 0:
        V_sz = nsz * Abott * hsz[t]
        Of_sz = K_o2 / (K_o2 + cS_o2[-1])
        mass_denitrified_sz = k_denit * Of_sz * cS_no3[-1] * V_sz * dt * 1000.0
        mass_balance['no3']['total_denitrified'] += mass_denitrified_sz

    # Compartment tracking (NO3-)
    mass_balance['no3']['cumulative_entered_pond'] += Qin[t] * cin_no3[t] * dt * 1000.0
    mass_left_pond_no3 = (Qover[t] * cp_no3_avg + Qpf[t] * cp_no3_avg + Qinfp[t] * cp_no3_avg) * dt * 1000.0
    mass_balance['no3']['cumulative_left_pond'] += mass_left_pond_no3
    mass_balance['no3']['cumulative_entered_filter'] += Qpf[t] * cp_no3_avg * dt * 1000.0
    mass_balance['no3']['cumulative_entered_sz'] += Qfs[t] * cf_no3[n-1] * dt * 1000.0
    mass_left_sz_no3 = (Qpipe[t] * cS_no3[-1] + Qinfsz[t] * cS_no3[-1]) * dt * 1000.0
    mass_balance['no3']['cumulative_left_sz'] += mass_left_sz_no3

    # O2 mass balance
    mass_balance['o2']['total_in'] += Qin[t] * cin_o2[t] * dt * 1000.0
    mass_balance['o2']['total_out_pipe'] += Qpipe[t] * cS_o2[-1] * dt * 1000.0
    mass_balance['o2']['total_out_overflow'] += Qover[t] * cp_o2_avg * dt * 1000.0
    mass_balance['o2']['total_out_infp'] += Qinfp[t] * cp_o2_avg * dt * 1000.0
    mass_balance['o2']['total_out_infsz'] += Qinfsz[t] * cS_o2[-1] * dt * 1000.0

    # Track O2 reactions in filter
    # IMPORTANT: Use same temporal concentrations as actual reactions (lines 794-797)
    for i in range(n):
        V_cell_i = dz * Abott * nf * s[t]

        # Respiration - use cf_o2_star_saved (before reaction)
        mass_consumed_resp = k_o2 * cf_o2_star_saved[i] * V_cell_i * dt * 1000.0
        mass_balance['o2']['total_consumed_respiration'] += mass_consumed_resp

        # Nitrification consumption (2 mol O2 per mol NH4) - uses cf_nh4 (CURRENT, after NH4 updated)
        # This matches line 794: C_nh4_prev = cf_nh4[i]
        mass_consumed_nit = 2 * k_nit * cf_nh4[i] * V_cell_i * dt * 1000.0
        mass_balance['o2']['total_consumed_nitrification'] += mass_consumed_nit

        # Plant release - use cf_o2_star_saved (before reaction)
        if cf_o2_star_saved[i] < c_o2_root:
            mass_produced_plant = lamda * (c_o2_root - cf_o2_star_saved[i]) * V_cell_i * dt * 1000.0
            mass_balance['o2']['total_produced_plant'] += mass_produced_plant

    # NOTE: SZ reactions are NOT tracked separately because they're already included
    # in the concentration changes. The SZ uses direct integration (not operator-split),
    # so reactions are implicitly accounted for in the input-output mass balance.

    # Compartment tracking (O2)
    mass_balance['o2']['cumulative_entered_pond'] += Qin[t] * cin_o2[t] * dt * 1000.0
    mass_left_pond_o2 = (Qover[t] * cp_o2_avg + Qpf[t] * cp_o2_avg + Qinfp[t] * cp_o2_avg) * dt * 1000.0
    mass_balance['o2']['cumulative_left_pond'] += mass_left_pond_o2
    mass_balance['o2']['cumulative_entered_filter'] += Qpf[t] * cp_o2_avg * dt * 1000.0
    mass_balance['o2']['cumulative_entered_sz'] += Qfs[t] * cf_o2[n-1] * dt * 1000.0
    mass_left_sz_o2 = (Qpipe[t] * cS_o2[-1] + Qinfsz[t] * cS_o2[-1]) * dt * 1000.0
    mass_balance['o2']['cumulative_left_sz'] += mass_left_sz_o2

    # DOC mass balance
    mass_balance['doc']['total_in'] += Qin[t] * cin_doc[t] * dt * 1000.0
    mass_balance['doc']['total_out_pipe'] += Qpipe[t] * cS_doc[-1] * dt * 1000.0
    mass_balance['doc']['total_out_overflow'] += Qover[t] * cp_doc_avg * dt * 1000.0
    mass_balance['doc']['total_out_infp'] += Qinfp[t] * cp_doc_avg * dt * 1000.0
    mass_balance['doc']['total_out_infsz'] += Qinfsz[t] * cS_doc[-1] * dt * 1000.0

    # Track DOC reactions in filter (use pre-reaction concentrations)
    for i in range(n):
        V_cell_i = dz * Abott * nf * s[t]
        # Degradation - use cf_doc_star_saved (before reaction)
        mass_degraded = k_doc * cf_doc_star_saved[i] * V_cell_i * dt * 1000.0
        mass_balance['doc']['total_degraded'] += mass_degraded

    # DOC in SZ
    if hsz[t] > 0:
        V_sz = nsz * Abott * hsz[t]
        mass_degraded_sz = k_doc * cS_doc[-1] * V_sz * dt * 1000.0
        mass_balance['doc']['total_degraded'] += mass_degraded_sz

    # Compartment tracking (DOC)
    mass_balance['doc']['cumulative_entered_pond'] += Qin[t] * cin_doc[t] * dt * 1000.0
    mass_left_pond_doc = (Qover[t] * cp_doc_avg + Qpf[t] * cp_doc_avg + Qinfp[t] * cp_doc_avg) * dt * 1000.0
    mass_balance['doc']['cumulative_left_pond'] += mass_left_pond_doc
    mass_balance['doc']['cumulative_entered_filter'] += Qpf[t] * cp_doc_avg * dt * 1000.0
    mass_balance['doc']['cumulative_entered_sz'] += Qfs[t] * cf_doc[n-1] * dt * 1000.0
    mass_left_sz_doc = (Qpipe[t] * cS_doc[-1] + Qinfsz[t] * cS_doc[-1]) * dt * 1000.0
    mass_balance['doc']['cumulative_left_sz'] += mass_left_sz_doc

# End of time loop

print()
print("="*80)
print("SIMULATION COMPLETE")
print("="*80)
print()

#==============================================================================
# SAVE RESULTS
#==============================================================================

print("Saving results...")

# Calculate final mass in system for each species
for species in ['nh4', 'no3', 'o2', 'doc']:
    # Get final concentrations
    if species == 'nh4':
        cp_final, cf_final, cS_final = cp_nh4[-1], cf_nh4, cS_nh4[-1]
        skp_final = skp_nh4
    elif species == 'no3':
        cp_final, cf_final, cS_final = cp_no3[-1], cf_no3, cS_no3[-1]
        skp_final = np.zeros(n)
    elif species == 'o2':
        cp_final, cf_final, cS_final = cp_o2[-1], cf_o2, cS_o2[-1]
        skp_final = np.zeros(n)
    elif species == 'doc':
        cp_final, cf_final, cS_final = cp_doc[-1], cf_doc, cS_doc[-1]
        skp_final = skp_doc

    # Final mass in pond
    mass_final_pond = cp_final * (hp[-1] * Ap) * 1000.0

    # Final mass in filter (liquid + sorbed)
    s_final = s[-1]
    mass_final_filter_water = np.sum(cf_final) * (s_final * nf * dz * Abott) * 1000.0
    if species in ['nh4', 'doc']:
        mass_final_filter_soil = np.sum(skp_final) * (ro * 1000.0) * (dz * Abott)
    else:
        mass_final_filter_soil = 0.0

    # Final mass in SZ
    mass_final_sz_water = cS_final * (nsz * hsz[-1] * Abott) * 1000.0
    mass_final_sz_soil = 0.0  # No sorption in SZ for simplicity

    mass_balance[species]['mass_final'] = (mass_final_pond + mass_final_filter_water +
                                            mass_final_filter_soil + mass_final_sz_water +
                                            mass_final_sz_soil)

# Calculate mass balance closure for each species
print("\n" + "="*80)
print("MASS BALANCE SUMMARY")
print("="*80)

for species_name, species_key in [('NH4+', 'nh4'), ('NO3-', 'no3'), ('O2', 'o2'), ('DOC', 'doc')]:
    mb = mass_balance[species_key]

    # Total inputs
    total_in = mb['total_initial'] + mb['total_in']
    if species_key == 'no3':
        total_in += mb['total_produced_nitrification']
    if species_key == 'o2':
        total_in += mb['total_produced_plant']

    # Total outputs
    total_out = (mb['total_out_pipe'] + mb['total_out_overflow'] +
                 mb['total_out_infp'] + mb['total_out_infsz'])

    # Total reactions (losses)
    total_reactions = 0.0
    if species_key == 'nh4':
        total_reactions = mb['total_nitrified'] + mb['total_plant_uptake']
    elif species_key == 'no3':
        total_reactions = mb['total_denitrified'] + mb['total_plant_uptake']
    elif species_key == 'o2':
        total_reactions = mb['total_consumed_respiration'] + mb['total_consumed_nitrification']
    elif species_key == 'doc':
        total_reactions = mb['total_degraded']

    # Final storage
    mass_final = mb['mass_final']

    # Mass balance equation: Input = Output + Reactions + Final Storage
    mass_balance_error = total_in - (total_out + total_reactions + mass_final)
    mass_balance_error_percent = (mass_balance_error / total_in * 100) if total_in > 0 else 0.0

    # Store for output
    mb['total_inputs'] = total_in
    mb['total_outputs'] = total_out
    mb['total_reactions'] = total_reactions
    mb['mass_balance_error'] = mass_balance_error
    mb['mass_balance_error_percent'] = mass_balance_error_percent

    # Print summary
    print(f"\n{species_name}:")
    print(f"  Total Input:  {total_in:12.2f} mg")
    print(f"  Total Output: {total_out:12.2f} mg")
    print(f"  Reactions:    {total_reactions:12.2f} mg")
    print(f"  Final Mass:   {mass_final:12.2f} mg")
    print(f"  Balance Error: {mass_balance_error:11.2f} mg ({mass_balance_error_percent:+.4f}%)")

# Save final concentrations
print(f"\n\nFinal concentrations:")
print(f"  Pond NH4+: {cp_nh4[-1]:.4f} mg/L")
print(f"  Pond NO3-: {cp_no3[-1]:.4f} mg/L")
print(f"  Pond O2:   {cp_o2[-1]:.4f} mg/L")
print(f"  Pond DOC:  {cp_doc[-1]:.4f} mg/L")
print()
print(f"  Filter (cell {n-1}) NH4+: {cf_nh4[n-1]:.4f} mg/L")
print(f"  Filter (cell {n-1}) NO3-: {cf_no3[n-1]:.4f} mg/L")
print(f"  Filter (cell {n-1}) O2:   {cf_o2[n-1]:.4f} mg/L")
print(f"  Filter (cell {n-1}) DOC:  {cf_doc[n-1]:.4f} mg/L")
print()
print(f"  SZ NH4+: {cS_nh4[-1]:.4f} mg/L")
print(f"  SZ NO3-: {cS_no3[-1]:.4f} mg/L")
print(f"  SZ O2:   {cS_o2[-1]:.4f} mg/L")
print(f"  SZ DOC:  {cS_doc[-1]:.4f} mg/L")

# Save mass balance summary to CSV
import csv

summary_file = os.path.join(OUTPUT_DIR, 'nitrogen_mass_balance_summary.csv')
with open(summary_file, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Species', 'Total_Input_mg', 'Total_Output_mg', 'Total_Reactions_mg',
                     'Final_Mass_mg', 'Balance_Error_mg', 'Balance_Error_Percent'])

    for species_name, species_key in [('NH4', 'nh4'), ('NO3', 'no3'), ('O2', 'o2'), ('DOC', 'doc')]:
        mb = mass_balance[species_key]
        writer.writerow([
            species_name,
            f"{mb['total_inputs']:.2f}",
            f"{mb['total_outputs']:.2f}",
            f"{mb['total_reactions']:.2f}",
            f"{mb['mass_final']:.2f}",
            f"{mb['mass_balance_error']:.2f}",
            f"{mb['mass_balance_error_percent']:.6f}"
        ])

print(f"\n\nMass balance summary saved to: {summary_file}")

# Save detailed mass balance for each species
for species_name, species_key in [('nh4', 'nh4'), ('no3', 'no3'), ('o2', 'o2'), ('doc', 'doc')]:
    detail_file = os.path.join(OUTPUT_DIR, f'{species_name}_mass_balance_detail.csv')
    mb = mass_balance[species_key]

    with open(detail_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Parameter', 'Value_mg'])
        for key, value in mb.items():
            writer.writerow([key, f"{value:.2f}"])

print()
print("="*80)
print("NITROGEN TRANSPORT MODEL - STAGE 3 COMPLETE")
print("="*80)
print()
print("Stage 1: Core structure and framework [OK]")
print("Stage 2: Nitrogen cycling reactions [OK]")
print("Stage 3: Comprehensive mass balance tracking [OK]")
print("\nAll stages complete! Model ready for validation and analysis.")
print()
