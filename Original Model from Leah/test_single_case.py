#!/usr/bin/env python3
"""
Single Test Case for Original Model
Runs Copper test case to compare with updated model
"""
import numpy as np
import pandas as pd
from pathlib import Path
import sys

# Add original model folder to path
original_model_dir = Path(__file__).parent
sys.path.insert(0, str(original_model_dir))

import Degradation_v012725 as Deg
import Hydraulics_v042924 as Hydro

# Use project root
project_root = Path(__file__).parent.parent
data_dir = project_root / "data" / "inputs"
raw_dir = project_root / "data" / "raw"
output_dir = project_root / "outputs"

print("\n" + "="*80)
print("Original Model: Single Test Case (Copper, Base Media, 280 m²)")
print("="*80)

#=============================================================================
#               Input Parameters (280 m² cell, matching updated model)
#=============================================================================

# Geometry - 280 m² cell
Ap = 280.0          # Pond area m²
As = 315.8          # Surface area m²
Af = 280.0          # Filter area m²
Abott = Af
Df = 0.4572         # Filter depth m
Dsz = 0.3048        # Submerged zone depth m
hPipe = 0.3048      # Pipe height m
P = 0.0             # Unlined perimeter m
Ks = 7.5e-8         # Saturated permeability m/s
Cs = 3.0            # Side flow coefficient
n = 10              # Number of nodes

# Weir parameters
kWeir = 1.84
expWeir = 1.5
wWeir = 0.2
hW = 0.4572
HmaxWSUD = 0.4572

# Flags
flagLin = 1         # Lined
underdrain = 1      # Has underdrain
flagPIPE = 1        # Has pipe

# Timestep
dt = 100.0          # seconds
np_val = 280.0
pd = 0.457

# Media parameters (Base media)
nf = 0.46           # Filter porosity
Kf = 11.8/(1000*3600)  # Filter permeability m/s
sh = 0.1            # Hygroscopic point
sw = 0.15           # Wilting point
sfc = 0.3           # Field capacity
ss = 0.25           # Plant stress point
Ew = 0.0            # Evaporation at wilting point m/s
tau = 0.67          # Tortuosity
b = 13              # Saturated curve parameter
nsz = 0.4           # Submerged zone porosity
s = 0.5             # Starting filter moisture
hsz = 0.1 * hPipe   # Starting SZ water level m

# Degradation parameters
alfa = 0.01         # Dispersivity
ro = 1340.0         # Bulk density kg/m³
fe = 0.9            # Fraction equilibrium sites
foc1 = 0.03         # Organic carbon fraction
foc2 = 0.03
dz = Df / n

# Contaminant: Copper
contaminant = "Copper"
HalfBio = 1e10      # Half-life (days) - essentially no biodegradation
Kvol = 0.0          # Volatilization rate (1/s)
Kd = 200.0          # Partition coefficient (L/kg)
alfak = 0.00255     # Kinetic sorption rate (1/s)
cpBack = 0.0        # Background pond conc (mg/L)
cBack = 0.0         # Background filter conc (mg/L)
skBack = 0.0        # Background sorbed conc (mg/kg)
Bio = np.log(2)/(HalfBio*86400)  # Biodegradation rate (1/s)
Imax = 0.0          # Plant uptake (mg/m²/s)
Km = 0.0            # Michaelis constant (mg/L)
CPUmin = 0.0        # Min conc for plant uptake (mg/L)
Dm = 7.2e-10        # Molecular diffusivity (m²/s)

# Plant parameters
root_radius = 0.0002  # m
root_length_density = 12000 * 100**2  # m/m³
A_root = 2*np.pi*root_radius*root_length_density*Af*Df

# Initial conditions
cftemp = [cBack]
sktemp = [0]
setemp = [0]
for i in range(1, n+1):
    cftemp.append(cBack)
    sktemp.append(skBack)
    setemp.append(0.0)

cp = []
cS = []
sKS = []

#=============================================================================
#               Load Input Data
#=============================================================================

print("\nLoading input files...")

# Load hydrograph (using Copper test case files)
hydrograph_file = data_dir / "hydrograph_resampled_Copper_medium.txt"
cin_file = data_dir / "Cin_Copper_medium.txt"
pet_file = data_dir / "PET_Copper_medium.txt"

# Read hydrograph
flow_data = []
with open(hydrograph_file, 'r') as f:
    for line in f:
        flow_data.append(float(line.strip()))
flow = np.array(flow_data)

# Read concentration
cin_data = []
with open(cin_file, 'r') as f:
    for line in f:
        cin_data.append(float(line.strip()))
cin = np.array(cin_data)
max_cin = max(cin)

# Read PET
pet_data = []
with open(pet_file, 'r') as f:
    for line in f:
        pet_data.append(float(line.strip()))
vPET = np.array(pet_data)

# Precipitation (zero for this test)
rain = np.zeros(len(flow))

print(f"  Timesteps: {len(flow)}")
print(f"  Duration: {len(flow)*dt/86400:.1f} days")
print(f"  Max influent concentration: {max_cin:.4f} mg/L")

#=============================================================================
#               Run Hydraulics
#=============================================================================

print("\nRunning hydraulics model...")

# Initial conditions
QinP = 0.0
QoverP = 0.0
hp = 0.0
hszP = hsz

vecQin, vecQinfl, vecQover, vecQpf, vecQinfp, vecQfs, vecQhc, vecQet, vecQinfsz, vecQpipe, vecHp, vecs, vecHsz = Hydro.run(
    hp, Ap, flow, rain, QinP, P, QoverP, Cs, kWeir, expWeir, wWeir, hW, Kf, Af, Df, nf, s, hPipe, hsz, hszP, Dsz, nsz, dt, underdrain, ss, sfc, Ks, sh, sw, b, vPET, Ew, flagPIPE, flagLin, pd, np_val, str(output_dir) + "/"
)

print(f"  ✓ Hydraulics complete")

#=============================================================================
#               Run Degradation
#=============================================================================

print("\nRunning degradation model...")

cp, cS, sKS, seS, sekS, sekList, skList, seList, cfList, qList, BioDeg, Vol, PlantUptake = Deg.run(
    contaminant, np_val, n, dt, dz, Abott, hPipe, Kd, Bio, fe, alfak, Kvol, Imax, Km, CPUmin, nf, s, alfa, ro, nsz, Dsz, cp, cftemp, sktemp, setemp, cS, sKS, cin, max_cin, Ap, A_root, cpBack, cBack, skBack, tau, Dm, str(output_dir) + "/"
)

print(f"  ✓ Degradation complete")

#=============================================================================
#               Calculate Mass Balance
#=============================================================================

print("\n" + "="*80)
print("MASS BALANCE RESULTS")
print("="*80)

# Calculate masses
inC = []
inW = []
outC = []
outW = []

for t in range(len(flow)):
    inC.append(cin[t]*flow[t]*dt*1000)  # mg
    inW.append(flow[t]*dt*1000 + rain[t]*dt*1000)  # L
    outC.append((cS[t]*vecQpipe[t] + cS[t]*vecQinfsz[t] + cp[t]*vecQover[t] + cp[t]*vecQinfp[t])*1000*dt)  # mg
    outW.append((vecQpipe[t] + vecQinfsz[t] + vecQover[t] + vecQinfp[t] + vecQet[t])*1000*dt)  # L

WaterIn = np.sum(inW)
ContIn = np.sum(inC)
WaterOut = np.sum(outW)
ContOut = np.sum(outC)

WaterStart = (vecHp[0]*Ap + vecs[0]*Af*nf*Df + vecHsz[0]*Af*nsz)*1000  # L
WaterEnd = (vecHp[-1]*Ap + vecs[-1]*Af*nf*Df + vecHsz[-1]*Af*nsz)*1000  # L

ContStart = (vecHp[0]*cpBack*Ap + vecs[0]*Af*nf*dz*sum(cftemp) + ro*Af*dz*(sum(sktemp)+sum(setemp)) + vecHsz[0]*Af*nsz*cBack + ro*Af*Dsz*skBack + fe*Kd*cBack*ro*Af*Dsz)*1000  # mg

ContEnd = (vecHp[-1]*cp[-1]*Ap + vecs[-1]*Af*nf*dz*sum(cfList[-1][1:11]) + ro*Af*dz*sum(skList[-1][1:11]) + ro*Af*dz*sum(seList[-1][1:11]) + vecHsz[-1]*Af*nsz*cS[-1] + ro*Af*Dsz*sKS[-1] + ro*Af*Dsz*seS[-1])*1000  # mg

ContReact = np.sum(Vol) + np.sum(BioDeg) + np.sum(PlantUptake)

Sorption = (ro*Af*dz*sum(skList[-1][1:11]) + ro*Af*dz*sum(seList[-1][1:11]) + ro*Af*Dsz*sKS[-1] + ro*Af*Dsz*seS[-1])*1000 - (ro*Af*dz*sum(sktemp) + ro*Af*Dsz*skBack + ro*Af*dz*sum(setemp) + fe*Kd*cBack*ro*Af*Dsz)*1000

WaterRecovery = (WaterOut+WaterEnd)/(WaterIn+WaterStart)*100
ContRecovery = (ContOut+ContEnd+ContReact)/(ContIn+ContStart)*100
MassLoss = np.abs((ContIn+ContStart)-(ContOut+ContEnd+ContReact))
RemovalEfficiency = ((ContIn - ContOut) / ContIn) * 100

print(f"\nContaminant: {contaminant} (Kd = {Kd} L/kg)")
print(f"Cell Size: {Af} m²")
print(f"Duration: {len(flow)*dt/86400:.1f} days")
print()
print(f"Water In:           {WaterIn:>15.2f} L")
print(f"Water Out:          {WaterOut:>15.2f} L")
print(f"Water Recovery:     {WaterRecovery:>15.2f} %")
print()
print(f"Contaminant In:     {ContIn:>15.2f} mg")
print(f"Contaminant Out:    {ContOut:>15.2f} mg")
print(f"Removal Efficiency: {RemovalEfficiency:>15.2f} %")
print()
print(f"Mass Balance:")
print(f"  Mass In + Start:  {ContIn+ContStart:>15.2f} mg")
print(f"  Mass Out + End:   {ContOut+ContEnd:>15.2f} mg")
print(f"  Mass Reacted:     {ContReact:>15.2f} mg")
print(f"  Mass Sorbed:      {Sorption:>15.2f} mg")
print(f"  Mass Loss:        {MassLoss:>15.2f} mg")
print(f"  Recovery:         {ContRecovery:>15.4f} %")
print(f"  Error:            {100-ContRecovery:>15.4f} %")
print()

# Breakdown
overflow_pct = (np.sum([cp[t]*vecQover[t]*1000*dt for t in range(len(flow))]) / ContIn) * 100
pipe_pct = (np.sum([cS[t]*vecQpipe[t]*1000*dt for t in range(len(flow))]) / ContIn) * 100
infiltration_pct = (np.sum([(cS[t]*vecQinfsz[t] + cp[t]*vecQinfp[t])*1000*dt for t in range(len(flow))]) / ContIn) * 100

print(f"Fate Breakdown:")
print(f"  Overflow:         {overflow_pct:>15.2f} %")
print(f"  Pipe:             {pipe_pct:>15.2f} %")
print(f"  Infiltration:     {infiltration_pct:>15.2f} %")
print(f"  Biodegradation:   {np.sum(BioDeg):>15.2f} mg")
print(f"  Volatilization:   {np.sum(Vol):>15.2f} mg")
print(f"  Plant Uptake:     {np.sum(PlantUptake):>15.2f} mg")

print("\n" + "="*80)
print("Original Model Test Complete")
print("="*80)
